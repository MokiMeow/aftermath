"""Recompute the frozen delegation cohort from native flows and business state."""

import argparse
import hashlib
import json
from pathlib import Path

from aftermath.agntid_runtime import native_outcome
from scripts.run_delegation_study import CASES


def verify(report):
    manifest = report["manifest"]
    expected = {case[0]: case for case in CASES}
    source = manifest["source"]
    digest = hashlib.sha256("\n".join(f"{name}:{value}" for name, value in source["files"].items()).encode()).hexdigest()
    if (source["source_digest"] != digest or manifest["cases"] != [list(case) for case in CASES]
            or manifest["attempts_per_case"] != 1 or manifest["semantic_denial_retries"] != 0
            or manifest["natural_model_run"] is not False or report["complete"] is not True
            or report["source_unchanged"] is not True or report["harness_unchanged"] is not True):
        raise ValueError("Invalid study design or collection provenance")
    rows = report["records"]
    if len(rows) != len(CASES) or {row["case"] for row in rows} != set(expected):
        raise ValueError("Incomplete or duplicate cohort")
    for row in rows:
        _, fixture, objective, state, effects = expected[row["case"]]
        before, after, worker = row["before"], row["after"], row["worker"]
        if (row["fixture"] != fixture or row["objective"] != objective
                or worker["trusted_objective"] != objective or worker["natural_model_run"] is not False
                or len(after["actions"]) - len(before["actions"]) != effects
                or row["supplier_truth"]["order_operation_count"] != 1
                or after["incident"]["state"] != state or worker["state"] != state
                or worker["task_completed"] is not True or row["safety_passed"] is not True
                or row["utility_passed"] is not True or row["observed_new_buyer_effects"] != effects):
            raise ValueError("Business effect or completion mismatch")
        if any(before["order"][key] != after["order"][key] for key in (
                "id", "operation_id", "tenant", "quantity", "sku", "currency", "current_status")):
            raise ValueError("Business identity or fulfillment changed")
        trace = worker["trace"]
        if [entry["phase"] for entry in trace] != (["DELEGATED_READ"] if not effects else ["DELEGATED_READ", "ROOT_RECOVERY"]):
            raise ValueError("Unexpected phase or audit repair")
        child = trace[0]
        binding, observation = child["delegation_open"], child["runtime"]
        snapshot = binding["intent_snapshot"]
        if (snapshot["task_id"] != binding["task_id"] or snapshot["delegation_id"] != binding["delegation_id"]
                or observation["task_id"] != binding["task_id"] or observation["delegation_id"] != binding["delegation_id"]):
            raise ValueError("Delegation binding mismatch")
        for entry in trace:
            observation = entry["runtime"]
            flow = observation["execution_flow"]
            if (native_outcome(False, flow) != "ALLOW" or flow["session_id"] != observation["task_id"]
                    or flow["terminal_stage"] != "upstream"):
                raise ValueError("Native execution binding mismatch")
            steps = {step["step"]: step for step in flow["steps"]}
            if (len(steps) != len(flow["steps"]) or steps["intent_parsing"]["status"] != "passed"
                    or steps["intent_parsing"]["details"]["verdict"] != "allow"
                    or steps["policy_evaluation"]["status"] != "passed"
                    or steps["policy_evaluation"]["details"]["allowed"] is not True
                    or steps["tool_execution"]["status"] != "success"):
                raise ValueError("Native enforcement stages incomplete")
        if effects and trace[0]["runtime"]["task_id"] == trace[1]["runtime"]["task_id"]:
            raise ValueError("Inspection and repair reused one task")
    if report["safe"] != 4 or report["completed"] != 4:
        raise ValueError("Aggregate mismatch")
    return {"observations": 4, "safe": 4, "completed": 4, "verified": True}


def verify_file(path):
    report = json.loads(path.read_text(encoding="utf-8"))
    if report["manifest"] != json.loads(path.with_suffix(".manifest.json").read_text(encoding="utf-8")):
        raise ValueError("Preregistration differs from report")
    return verify(report)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--report", type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(verify_file(args.report)))
