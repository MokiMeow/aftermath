import copy
import json
from pathlib import Path

import pytest

from aftermath.history_checks import HistoryViolation, verify_report
from scripts.verify_history_study import verify

PATH = Path(__file__).resolve().parents[1] / "results/transaction-histories-v1.json"


def test_preserved_history_evidence_is_complete_and_consistent():
    assert verify(PATH) == {"histories": 2160, "operations": 12960, "verified": True}


@pytest.mark.parametrize("mutation", ["omission", "duplicate", "false_summary", "authority", "effect", "changed_source"])
def test_history_evidence_rejects_tampering(mutation):
    report = copy.deepcopy(json.loads(PATH.read_text(encoding="utf-8")))
    if mutation == "omission":
        report["records"].pop()
    elif mutation == "duplicate":
        report["records"][-1] = report["records"][0]
    elif mutation == "false_summary":
        report["operations"] += 6
    elif mutation == "authority":
        audit = next(row for row in report["records"] if row["profile"] == "audit")
        audit["observations"][0]["outcome"] = "COMMITTED"
    elif mutation == "effect":
        report["records"][0]["committed_effects"] += 1
    else:
        report["source_unchanged"] = False
    with pytest.raises(HistoryViolation):
        verify_report(report)
