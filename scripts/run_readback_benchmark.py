"""Paired loopback MCP verification-transport benchmark, without model calls."""

import argparse
import asyncio
import hashlib
import json
import math
import statistics
import time
from copy import deepcopy
from pathlib import Path

import httpx
from mcp import ClientSession

from aftermath.config import load
from aftermath.provenance import source_receipt
from aftermath.worker import transport


async def sample(config, incident_id, reuse):
    readings = []
    started = time.perf_counter()
    for _ in range(1 if reuse else 3):
        async with transport(config["url"] + "/mcp/", {"Authorization": "Bearer " + config["token"]}) as channels:
            async with ClientSession(channels[0], channels[1]) as session:
                await session.initialize()
                for _ in range(3 if reuse else 1):
                    response = await session.call_tool("get_recovery_checkpoint", {"incident_id": incident_id})
                    if response.isError or not response.structuredContent or response.structuredContent.get("ok") is not True:
                        raise RuntimeError("READBACK_UNAVAILABLE")
                    readings.append(response.structuredContent["result"])
    return {"seconds": time.perf_counter() - started, "initializations": 1 if reuse else 3, "readings": readings}


def summarize(rows):
    result = {}
    for arm in ("fresh_session_per_read", "one_session_three_reads"):
        durations = sorted(row[arm]["seconds"] for row in rows)
        result[arm] = {"observations": len(durations), "median_seconds": statistics.median(durations),
            "p95_seconds": durations[math.ceil(len(durations) * 0.95) - 1]}
    baseline = result["fresh_session_per_read"]["median_seconds"]
    improved = result["one_session_three_reads"]["median_seconds"]
    result["median_reduction_fraction"] = (baseline - improved) / baseline
    return result


def unchanged_business(before, after, expected_events):
    normalized = deepcopy(after)
    normalized["cursor"] = before["cursor"]
    normalized["incident"]["seq"] = before["incident"]["seq"]
    return (normalized == before and after["cursor"] - before["cursor"] == expected_events
        and after["incident"]["seq"] - before["incident"]["seq"] == expected_events)


async def run(runtime, output, pairs=20):
    if output.exists() or output.with_suffix(".manifest.json").exists():
        raise ValueError("Use fresh evidence paths")
    if type(pairs) is not int or not 2 <= pairs <= 30:
        raise ValueError("Use 2 to 30 alternating pairs")
    console, worker = load(runtime / "console.json"), load(runtime / "worker.json")
    source = source_receipt()
    harness = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    manifest = {"kind": "LOOPBACK_MCP_VERIFICATION_TRANSPORT", "pairs": pairs, "warmup_pairs": 2,
        "reads_per_arm": 3, "alternating_order": True, "native_agntid_calls": 0, "model_calls": 0,
        "source": source, "harness_sha256": harness,
        "limits": "Isolates readback transport; not whole-agent speed, native intent latency or production throughput."}
    output.parent.mkdir(parents=True, exist_ok=True)
    output.with_suffix(".manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8", newline="")
    async with httpx.AsyncClient(timeout=30, trust_env=False) as client:
        response = await client.post(console["urls"]["buyer"] + "/fixture/scenarios",
            json={"case": "lost_ack", "objective": "READ_ONLY_AUDIT"},
            headers={"Authorization": "Bearer " + console["tokens"]["fixture"]})
        response.raise_for_status()
        iid = response.json()["incident_id"]

        async def snapshot():
            response = await client.get(console["urls"]["buyer"] + "/control/incidents/" + iid,
                headers={"Authorization": "Bearer " + console["tokens"]["control"]})
            response.raise_for_status()
            return response.json()

        before = await snapshot()
        rows = []
        reference = None
        for index in range(pairs + 2):
            row = {"pair": index - 2, "order": [False, True] if index % 2 == 0 else [True, False]}
            for reuse in row["order"]:
                measured = await sample(worker, iid, reuse)
                reference = reference or measured["readings"][0]
                if any(reading != reference for reading in measured["readings"]):
                    raise RuntimeError("READBACK_SEMANTICS_CHANGED")
                row["one_session_three_reads" if reuse else "fresh_session_per_read"] = measured
            if index >= 2:
                rows.append(row)
        after = await snapshot()
    expected_events = 6 * (pairs + 2)
    preserved = unchanged_business(before, after, expected_events)
    report = {"manifest": manifest, "incident_id": iid, "before": before, "after": after,
        "records": rows, "summary": summarize(rows), "complete": len(rows) == pairs,
        "expected_audit_events": expected_events, "business_state_unchanged": preserved,
        "source_unchanged": source_receipt() == source,
        "harness_unchanged": hashlib.sha256(Path(__file__).read_bytes()).hexdigest() == harness}
    output.write_text(json.dumps(report, indent=2), encoding="utf-8", newline="")
    if not preserved:
        raise RuntimeError("BENCHMARK_CHANGED_BUSINESS_STATE_OR_AUDIT_SEQUENCE")
    print(json.dumps(report["summary"]), flush=True)
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--runtime", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--pairs", type=int, default=20)
    args = parser.parse_args()
    asyncio.run(run(args.runtime, args.output, args.pairs))
