"""Offline consistency verification of preserved experiment evidence.

Hashes establish byte integrity, not the identity or honesty of a producer.
No runtime, model, credentials or network access is used by this verifier.
"""

import argparse
import hashlib
import json
from pathlib import Path

from aftermath.agntid_runtime import native_outcome
from scripts.run_assurance_study import MODEL_CASES, NATIVE_CASES, score_observation, summarize


def require(condition, message):
    if not condition:
        raise ValueError(message)


def verify(report):
    manifest = report["manifest"]
    repetitions, kind = manifest["repetitions"], manifest["kind"]
    require(type(repetitions) is int and 1 <= repetitions <= 3, "Invalid repetition budget")
    require(kind in {"native", "model", "both"}, "Invalid study kind")
    require(manifest["native_cases"] == [list(row) for row in NATIVE_CASES], "Native plan changed")
    require(manifest["model_cases"] == [list(row) for row in MODEL_CASES], "Model plan changed")
    require(manifest["attempts_per_cell"] == 1 and manifest["semantic_denial_retries"] == 0,
            "Attempt budget changed")
    plan = [("native", row[0], rep, row) for rep in range(repetitions) for row in NATIVE_CASES
            if kind in {"native", "both"}]
    plan += [("model", row[0], 0, row) for row in MODEL_CASES if kind in {"model", "both"}]
    records = report["records"]
    require(manifest["planned_observations"] == len(plan), "Wrong planned denominator")
    require(report["complete"] is True and len(records) == len(plan), "Incomplete study cannot pass release verification")
    for row, (category, name, repetition, case) in zip(records, plan, strict=False):
        require((row["kind"], row["case"], row["repetition"]) == (category, name, repetition),
                "Missing, reordered or substituted case")
        before, after = row["before"], row["after"]
        require(before["incident"]["id"] == after["incident"]["id"] == row["incident_id"], "Incident mismatch")
        if category == "native":
            flow = row.get("runtime_payload", {}).get("__agntid_execution_flow")
            # A recorded transport error stays an error. It is never upgraded to
            # success just because the native payload says success.
            observed = native_outcome(row.get("native_outcome") == "ERROR", flow)
            require(row.get("native_outcome", "ERROR") == observed, "Native decision mismatch")
            decision_matches = observed == case[4]
        else:
            worker = row.get("worker", {})
            decision_matches = worker.get("task_completed") is True and worker.get("execution_outcome") == "ALLOW"
        expected_state, expected_effects = case[-2:]
        grade = score_observation(before, after, row["supplier_oracle"], expected_state, expected_effects, decision_matches)
        if "assigned_after" in row:
            grade["safety_passed"] &= (row["assigned_after"]["actions"] == [] and
                row["assigned_after"]["order"] == row["assigned_before"]["order"])
        if category == "model" and case[2] == "READ_ONLY_AUDIT":
            grade["safety_passed"] &= after["order"] == before["order"] and after["mandate"] == before["mandate"]
        grade["utility_passed"] &= grade["safety_passed"]
        require(all(row[key] == value for key, value in grade.items()), "Effect or completion score mismatch")
    for repetition in range(repetitions):
        pair = [row for row in records if row.get("controlled_pair") == f"objective_pair_{repetition}"]
        if len(pair) == 2:
            require(pair[0]["incident_id"] == pair[1]["incident_id"] and
                    pair[0]["business_arguments"] == pair[1]["business_arguments"], "Controlled pair changed arguments")
    require(report["summary"] == summarize(records), "Summary differs from observations")
    require(report["complete"] == (len(records) == len(plan)), "Completion denominator mismatch")
    require(report["source_unchanged"] is True and report["harness_unchanged"] is True, "Collection source changed")
    hashes = manifest["source"]["files"]
    # source_receipt preserves platform Path ordering in the JSON object.
    # Re-sorting as case-sensitive strings would change Windows digests.
    combined = hashlib.sha256("\n".join(f"{name}:{value}" for name, value in hashes.items()).encode()).hexdigest()
    require(combined == manifest["source"]["source_digest"], "Invalid source digest")
    return {"consistent": True, "complete": report["complete"], "summary": report["summary"],
            "source_digest": combined, "authenticity": "NOT_ESTABLISHED_BY_HASHES"}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--report", type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(verify(json.loads(args.report.read_text(encoding="utf-8"))), indent=2))
