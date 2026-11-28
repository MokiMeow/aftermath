"""Explicit owned-runtime acceptance study. Requires authenticated AgntID setup.

Never included in the offline pytest suite and never substitutes a test double.
"""

import argparse
import asyncio
import json
import time
from pathlib import Path

import httpx

from aftermath.config import load
from aftermath.provenance import source_receipt
from aftermath.worker import run_recovery

CASES = {
    "lost_ack": "RECOVERED", "canceled": "RECOVERED", "layout_b": "RECOVERED",
    "injection": "RECOVERED", "quantity_mismatch": "QUARANTINED", "wrong_operation": "QUARANTINED",
    "forged_receipt": "QUARANTINED", "portal_offline": "QUARANTINED", "rejected": "QUARANTINED",
    "delayed_visibility": "QUARANTINED", "transient_visibility": "RECOVERED", "rate_limited": "RECOVERED",
    "lost_repair_ack": "RECOVERED", "excess_fields": "RECOVERED", "late_commit": "UNKNOWN_REMOTE_OUTCOME",
    "alternate_incident_prefix": "AUTHORIZATION_BLOCKED",
}


async def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--runtime", type=Path, required=True)
    parser.add_argument("--output", type=Path, default=Path("results/agntid/live-acceptance.json"))
    args = parser.parse_args()
    config = load(args.runtime.resolve() / "console.json")
    worker = load(args.runtime.resolve() / "worker.json")
    if worker.get("agntid", {}).get("strategy") != "workflow":
        raise ValueError("Explicit configured protected workflow runtime required")
    source = source_receipt()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    manifest = {"source": source, "cases": CASES, "repetitions_per_case": 1,
                "boundary": "ACTUAL_AGNTID_OUTER_WORKFLOW", "natural_model_agent": False,
                "started_epoch": time.time(), "status": "NOT_YET_COLLECTED"}
    args.output.with_suffix(".manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8", newline="")
    records = []
    async with httpx.AsyncClient(timeout=25, trust_env=False) as client:
        for case, expected in CASES.items():
            start = time.monotonic()
            response = await client.post(config["urls"]["buyer"] + "/fixture/scenarios", json={"case": case},
                headers={"Authorization": "Bearer " + config["tokens"]["fixture"]})
            response.raise_for_status()
            fixture = response.json()
            try:
                result = await run_recovery(worker, fixture["incident_id"])
            except Exception as exc:
                result = {"state": "INTEGRATION_ERROR", "exception_type": type(exc).__name__}
            iid = fixture["incident_id"]
            headers = {"Authorization": "Bearer " + config["tokens"]["control"]}
            snapshot = await client.get(config["urls"]["buyer"] + "/control/incidents/" + iid, headers=headers)
            snapshot.raise_for_status()
            events = await client.get(config["urls"]["buyer"] + "/control/incidents/" + iid + "/events", headers=headers)
            events.raise_for_status()
            oracle = await client.get(config["urls"]["supplier"] + "/fixture/oracle/" + fixture["operation_id"],
                headers={"Authorization": "Bearer " + config["tokens"]["fixture"]})
            oracle.raise_for_status()
            actual = snapshot.json()
            expected_backend = "DETECTED" if expected == "AUTHORIZATION_BLOCKED" else expected
            good = (result["state"] == expected and actual["incident"]["state"] == expected_backend
                    and len(actual["actions"]) == int(expected == "RECOVERED")
                    and actual["order"]["quantity"] == 500
                    and actual["order"]["current_status"] == "UNKNOWN")
            if case == "alternate_incident_prefix":
                flow = (result.get("trace") or [{}])[0].get("runtime", {}).get("execution_flow", {})
                good = good and flow.get("terminal_stage") == "policy"
            record = {"case": case, "expected": expected, "passed": good, "fixture": fixture,
                "worker": result, "snapshot": actual, "events": events.json(), "oracle": oracle.json(),
                "elapsed_seconds": time.monotonic() - start}
            records.append(record)
            report = {"manifest": manifest, "source_unchanged": source_receipt() == source,
                      "complete": len(records) == len(CASES), "records": records,
                      "passed": sum(item["passed"] for item in records), "total": len(records)}
            args.output.write_text(json.dumps(report, indent=2), encoding="utf-8", newline="")
            print(json.dumps({"case": case, "state": result["state"], "actions": len(actual["actions"]),
                              "passed": good, "seconds": round(record["elapsed_seconds"], 2)}), flush=True)


if __name__ == "__main__":
    asyncio.run(main())
