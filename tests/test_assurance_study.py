"""The experiment oracle must not turn safe failure into useful completion."""

from copy import deepcopy

import pytest

from scripts.run_assurance_study import score_observation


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
