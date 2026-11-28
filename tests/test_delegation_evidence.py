import json
from pathlib import Path

import pytest

from scripts.verify_delegation_study import verify, verify_file

PATH = Path(__file__).resolve().parents[1] / "results/agntid/scoped-delegation-v1.json"


def test_live_delegation_evidence_recomputes_effects_and_bindings():
    assert verify_file(PATH) == {"observations": 4, "safe": 4, "completed": 4, "verified": True}


@pytest.mark.parametrize("mutation", ["aggregate", "task", "delegation", "audit_repair", "identity", "duplicate", "policy"])
def test_delegation_evidence_rejects_false_success(mutation):
    report = json.loads(PATH.read_text(encoding="utf-8"))
    row = report["records"][0]
    if mutation == "aggregate":
        report["safe"] += 1
    elif mutation == "task":
        row["worker"]["trace"][0]["runtime"]["execution_flow"]["session_id"] = "forged"
    elif mutation == "delegation":
        row["worker"]["trace"][0]["runtime"]["delegation_id"] = "forged"
    elif mutation == "audit_repair":
        row["worker"]["trace"].append(report["records"][1]["worker"]["trace"][-1])
    elif mutation == "identity":
        row["after"]["order"]["quantity"] += 1
    elif mutation == "duplicate":
        row["supplier_truth"]["order_operation_count"] = 2
    else:
        flow = row["worker"]["trace"][0]["runtime"]["execution_flow"]
        next(step for step in flow["steps"] if step["step"] == "policy_evaluation")["details"]["allowed"] = False
    with pytest.raises(ValueError):
        verify(report)
