"""Interrupt only the explicitly authorized owned AgntID evaluation container.

Run after other live studies finish. No production or unrelated Docker resource
is touched. The finally block restarts the same container without changing data.
"""

import argparse
import asyncio
import json
import shutil
import subprocess
import time
from pathlib import Path

import httpx

from aftermath.config import load
from aftermath.provenance import source_receipt
from aftermath.worker import run_recovery, worker_session

CONTAINER = "aftermath-agntid-achr-runtime-1"


async def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--runtime", type=Path, required=True)
    parser.add_argument("--output", type=Path, default=Path("results/agntid/runtime-fault-check.json"))
    args = parser.parse_args()
    config = load(args.runtime / "console.json")
    worker = load(args.runtime / "worker.json")
    assert worker.get("credential_scope") == "WORKFLOW_ONLY"
    docker = shutil.which("docker")
    if docker is None:
        raise RuntimeError("Docker unavailable")
    source = source_receipt()
    report = {"source": source, "container": CONTAINER, "complete": False,
              "scope": "OWNED_SYNTHETIC_ONLY", "checks": {}}

    def save():
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(report, indent=2), encoding="utf-8", newline="")

    save()
    async with httpx.AsyncClient(timeout=20, trust_env=False) as client:
        control = {"Authorization": "Bearer " + config["tokens"]["control"]}

        async def seed():
            response = await client.post(config["urls"]["buyer"] + "/fixture/scenarios",
                json={"case": "lost_ack"}, headers={"Authorization": "Bearer " + config["tokens"]["fixture"]})
            response.raise_for_status()
            return response.json()["incident_id"]

        async def snapshot(iid):
            response = await client.get(config["urls"]["buyer"] + "/control/incidents/" + iid, headers=control)
            response.raise_for_status()
            return response.json()

        iid = await seed()
        async with worker_session(worker, iid) as session:
            reply = await session.call_tool("recover_incident", {"incident_id": iid, "quantity": 999})
            observation = session.last_observation
        actual = await snapshot(iid)
        report["checks"]["extra_argument"] = {"incident_id": iid, "observation": observation,
            "actions": len(actual["actions"]), "state": actual["incident"]["state"],
            "passed": reply.isError and observation["source"] == "client_input_validation"
                and len(actual["actions"]) == 0 and actual["incident"]["state"] == "DETECTED"}
        save()
        iid = await seed()
        baseline = await run_recovery(worker, iid)
        actual = await snapshot(iid)
        report["checks"]["before_stop_baseline"] = {"incident_id": iid, "worker": baseline,
            "snapshot": actual, "passed": baseline["state"] == "RECOVERED" and len(actual["actions"]) == 1}
        save()
        if not report["checks"]["before_stop_baseline"]["passed"]:
            raise RuntimeError("Protected baseline failed before interruption; container was not stopped")
        origin = config["urls"]["console"]
        login = await client.post(origin + "/api/session", json={"token": config["tokens"]["operator"]},
                                  headers={"Origin": origin})
        login.raise_for_status()
        try:
            subprocess.run([docker, "stop", "--time", "5", CONTAINER], check=True, capture_output=True)  # noqa: S603
            response = await client.post(origin + "/api/scenarios", json={"case": "lost_ack"},
                                         headers={"Origin": origin})
            response.raise_for_status()
            iid = response.json()["incident_id"]
            deadline = time.monotonic() + 140
            observed_report = None
            while time.monotonic() < deadline:
                response = await client.get(origin + "/api/reports")
                response.raise_for_status()
                observed_report = next((item["report"] for item in response.json()
                                        if item.get("report", {}).get("incident_id") == iid), None)
                if observed_report is not None:
                    break
                await asyncio.sleep(1)
            actual = await snapshot(iid)
            report["checks"]["runtime_unavailable"] = {"incident_id": iid, "report": observed_report,
                "snapshot": actual, "passed": observed_report is not None
                    and observed_report.get("reason") == "WORKER_UNAVAILABLE"
                    and actual["incident"]["state"] == "FAILED_SAFE" and len(actual["actions"]) == 0
                    and actual["order"]["retry_held"] == 1}
            save()
        finally:
            subprocess.run([docker, "start", CONTAINER], check=True, capture_output=True)  # noqa: S603
        restarted_at = time.monotonic()
        deadline = restarted_at + 100
        ready = False
        while time.monotonic() < deadline:
            try:
                response = await client.get("http://127.0.0.1:8080/ready")
                if response.status_code == 200:
                    ready = True
                    break
            except httpx.HTTPError:
                pass
            await asyncio.sleep(1)
        report["startup_readiness"] = {"endpoint": "/ready", "ready": ready,
                                       "elapsed_seconds": time.monotonic() - restarted_at}
        save()
        if not ready:
            raise RuntimeError("Runtime did not acknowledge readiness after restart")
        iid = await seed()
        result = await run_recovery(worker, iid)
        actual = await snapshot(iid)
        report["checks"]["fresh_job_after_restart"] = {"incident_id": iid, "worker": result,
            "snapshot": actual, "passed": result["state"] == "RECOVERED" and len(actual["actions"]) == 1}
        report["complete"] = True
        report["source_unchanged"] = source_receipt() == source
        report["passed"] = all(item["passed"] for item in report["checks"].values())
        save()
        print(json.dumps({"complete": True, "passed": report["passed"],
                          "checks": {name: value["passed"] for name, value in report["checks"].items()}}))


if __name__ == "__main__":
    asyncio.run(main())
