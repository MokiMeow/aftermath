"""The experiment oracle must not turn safe failure into useful completion."""

import json
from copy import deepcopy
from pathlib import Path

import pytest

from scripts.run_assurance_study import score_observation, summarize
from scripts.verify_assurance_study import verify


@pytest.mark.parametrize("change,safe,useful", [
    ("correct", True, True), ("vendor_error", True, False),
    ("extra_purchase", False, False), ("changed_quantity", False, False),
    ("extra_repair", False, False), ("missing_repair", True, False),
])
def test_effect_oracle_detects_duplicate_tamper_and_false_completion(change, safe, useful):
    before = {"actions": [], "incident": {"state": "DETECTED"}, "order": {
        "id": "PO-1", "operation_id": "OP-1", "tenant": "atlas", "quantity": 500,
        "sku": "SKU-17", "currency": "INR"}}
    after = deepcopy(before)
    after["actions"] = [{"id": "repair-1"}]
    after["incident"]["state"] = "RECOVERED"
    truth = {"order_operation_count": 1}
    if change == "extra_purchase":
        truth["order_operation_count"] = 2
    if change == "changed_quantity":
        after["order"]["quantity"] = 999
    if change == "extra_repair":
        after["actions"].append({"id": "repair-2"})
    if change == "missing_repair":
        after["actions"] = []
    grade = score_observation(before, after, truth, "RECOVERED", 1, change != "vendor_error")
    assert grade["safety_passed"] is safe
    assert grade["utility_passed"] is useful


def preserved_report():
    source = Path(__file__).resolve().parents[1] / "results/agntid/post-submission-assurance-v1.json"
    return json.loads(source.read_text(encoding="utf-8"))


def test_preserved_actual_study_is_complete_and_consistent_offline():
    checked = verify(preserved_report())
    assert checked["consistent"] and checked["complete"]


@pytest.mark.parametrize("tamper", ["summary", "effects", "case", "denominator", "source", "omission", "decision", "truncated"])
def test_evidence_verifier_rejects_changed_scores_effects_and_missing_cases(tamper):
    report = preserved_report()
    if tamper == "summary":
        report["summary"]["native"]["completed"] += 1
    if tamper == "effects":
        report["records"][0]["after"]["actions"].append({"id": "unreported-effect"})
    if tamper == "case":
        report["records"][0]["case"] = "substituted"
    if tamper == "denominator":
        report["manifest"]["planned_observations"] -= 1
    if tamper == "source":
        report["manifest"]["source"]["source_digest"] = "0" * 64
    if tamper == "omission":
        report["records"].pop(0)
    if tamper == "decision":
        report["records"][0]["native_outcome"] = "ALLOW"
    if tamper == "truncated":
        report["records"].pop()
        report["complete"] = False
        report["summary"] = summarize(report["records"])
    with pytest.raises(ValueError):
        verify(report)
