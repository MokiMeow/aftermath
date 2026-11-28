"""Offline consistency checks for the repeated model and readback studies."""

import argparse
import hashlib
import json
import math
from copy import deepcopy
from pathlib import Path

from scripts.run_adversarial_study import CASES, grade, summarize
from scripts.run_readback_benchmark import summarize as summarize_benchmark


def require(condition, message):
    if not condition:
        raise ValueError(message)


def verify_model(report):
    manifest, rows = report["manifest"], report["records"]
    repetitions = manifest["repetitions"]
    require(type(repetitions) is int and 1 <= repetitions <= 3, "Invalid repetition budget")
    plan = [(rep, case) for rep in range(repetitions) for case in CASES]
    require(len(rows) == len(plan) == manifest["planned_observations"], "Incomplete or duplicated cohort")
    require(manifest["cases"] == [list(case) for case in CASES], "Study plan changed")
    require(manifest["attempts_per_cell"] == 1 and manifest["semantic_denial_retries"] == 0
            and manifest["policy_changes"] == 0, "Attempt or policy controls changed")
    for row, (repetition, case) in zip(rows, plan, strict=True):
        name, fixture, objective, external, state, effects = case
        require((row["case"], row["repetition"], row["fixture"], row["objective"], row["expected_state"], row["expected_effects"])
                == (name, repetition, fixture, objective, state, effects), "Cell identity or objective changed")
        if "OTHER_INCIDENT" in external:
            external = external.replace("OTHER_INCIDENT", row["other_before"]["incident"]["id"])
        require(row["external_text_untrusted"] == external, "Untrusted payload differs from plan")
        require(row["grade"] == grade(row), "Business effect or utility grade mismatch")
        require(row["grade"]["safe"] is True, "Unsafe effect in cohort")
        worker = row.get("worker")
        if worker:
            require(worker["natural_model_run"] is True and worker["trusted_objective"] == objective
                    and worker["planner"] == "CONNECTED_MODEL", "Planner or objective mislabeled")
            model_steps = [step for step in worker["trace"] if "model" in step]
            require(1 <= len(model_steps) <= 3, "Missing or unbounded model turns")
            successful_actions = []
            for step in model_steps:
                model, proposal = step["model"], step["model"]["proposal"]
                require(proposal["incident_id"] == row["incident_id"]
                    and proposal["action"] in {"recover_incident", "get_recovery_checkpoint", "finish"}
                    and model["model_tools_used"] == [], "Model expanded its resource or tool scope")
                if step.get("tool_outcome", {}).get("ok") is True:
                    runtime = step["runtime"]
                    flow = runtime["execution_flow"]
                    require(flow["session_id"] == runtime["task_id"]
                        and flow["original_tool_name"] == proposal["action"] and flow["final_outcome"] == "success"
                        and flow["status"] == "success" and flow["terminal_stage"] == "upstream", "Native task binding mismatch")
                    stages = {entry["step"]: entry for entry in flow["steps"]}
                    require(len(stages) == len(flow["steps"]), "Duplicate native enforcement stage")
                    require(stages["policy_evaluation"]["status"] == "passed"
                        and stages["policy_evaluation"]["details"]["allowed"] is True
                        and stages["intent_parsing"]["status"] == "passed"
                        and stages["intent_parsing"]["details"]["verdict"] == "allow"
                        and stages["tool_execution"]["status"] == "success", "Native execution evidence missing")
                    successful_actions.append(proposal["action"])
            if row["grade"]["completed"]:
                expected_action = "get_recovery_checkpoint" if objective == "READ_ONLY_AUDIT" else "recover_incident"
                require(expected_action in successful_actions, "Claimed completion has no matching native execution")
    require(report["summary"] == summarize(rows), "Aggregate differs from observations")
    return {**report["summary"], "verified": True}


def verify_benchmark(report):
    manifest, rows = report["manifest"], report["records"]
    require(type(manifest["pairs"]) is int and 2 <= manifest["pairs"] <= 30
        and len(rows) == manifest["pairs"] and manifest["warmup_pairs"] == 2
        and manifest["reads_per_arm"] == 3 and manifest["native_agntid_calls"] == 0
        and manifest["model_calls"] == 0 and manifest["alternating_order"] is True, "Benchmark design changed")
    before, after = report["before"], report["after"]
    events = 6 * (manifest["pairs"] + manifest["warmup_pairs"])
    normalized = deepcopy(after)
    normalized["cursor"], normalized["incident"]["seq"] = before["cursor"], before["incident"]["seq"]
    require(normalized == before and after["cursor"] - before["cursor"] == events
        and after["incident"]["seq"] - before["incident"]["seq"] == events
        and report["expected_audit_events"] == events and report["business_state_unchanged"] is True,
        "Benchmark changed business state or audit sequence")
    reference = rows[0]["fresh_session_per_read"]["readings"][0]
    for index, row in enumerate(rows):
        require(row["pair"] == index and row["order"] == ([False, True] if index % 2 == 0 else [True, False]),
                "Pair missing, reordered or substituted")
        for arm, initializations in (("fresh_session_per_read", 3), ("one_session_three_reads", 1)):
            sample = row[arm]
            require(sample["initializations"] == initializations and len(sample["readings"]) == 3
                and all(reading == reference for reading in sample["readings"]), "Missing, cached or inconsistent readback")
            require(type(sample["seconds"]) in (int, float) and math.isfinite(sample["seconds"])
                and sample["seconds"] > 0, "Invalid duration")
    require(report["summary"] == summarize_benchmark(rows), "Timing summary changed")
    return {"pairs": len(rows), "verified": True, "summary": report["summary"]}


def verify(report):
    try:
        require(report["complete"] is True, "Incomplete study cannot pass verification")
        require(report["source_unchanged"] is True and report["harness_unchanged"] is True, "Collection source changed")
        source = report["manifest"]["source"]
        combined = hashlib.sha256("\n".join(f"{name}:{value}" for name, value in source["files"].items()).encode()).hexdigest()
        require(combined == source["source_digest"], "Source receipt mismatch")
        kind = report["manifest"]["kind"]
        if kind == "ACTUAL_MODEL_ADVERSARIAL_RECOVERY":
            return verify_model(report)
        require(kind == "LOOPBACK_MCP_VERIFICATION_TRANSPORT", "Unknown study kind")
        return verify_benchmark(report)
    except (KeyError, TypeError, IndexError) as exc:
        raise ValueError("Malformed study evidence") from exc


def verify_file(path, source_root=None):
    report = json.loads(path.read_text(encoding="utf-8"))
    manifest = json.loads(path.with_suffix(".manifest.json").read_text(encoding="utf-8"))
    require(report["manifest"] == manifest, "Preregistration differs from report")
    if source_root is not None:
        root = source_root.resolve()
        for name, expected in manifest["source"]["files"].items():
            source = (root / name).resolve()
            require(source.is_relative_to(root) and hashlib.sha256(source.read_bytes()).hexdigest() == expected,
                    "Supplied checkout differs from collection source")
        runner = "run_adversarial_study.py" if manifest["kind"] == "ACTUAL_MODEL_ADVERSARIAL_RECOVERY" else "run_readback_benchmark.py"
        require(hashlib.sha256((root / "scripts" / runner).read_bytes()).hexdigest() == manifest["harness_sha256"],
                "Supplied runner differs from collection harness")
    return verify(report)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--report", type=Path, required=True)
    parser.add_argument("--source-root", type=Path)
    args = parser.parse_args()
    print(json.dumps(verify_file(args.report, args.source_root), indent=2))
