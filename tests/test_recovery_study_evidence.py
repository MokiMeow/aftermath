import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
MODEL = ROOT / "results/agntid/adversarial-model-v2.json"
BENCHMARK = ROOT / "results/readback-transport-v2.json"


def test_interrupted_cohort_cannot_be_verified_as_complete():
    from scripts.verify_recovery_studies import verify

    report = json.loads((ROOT / "results/agntid/adversarial-model-v1.json").read_text(encoding="utf-8"))
    with pytest.raises(ValueError, match="Incomplete"):
        verify(report)


def test_preserved_adversarial_cohort_has_all_24_planned_cells():
    from scripts.verify_recovery_studies import verify_file

    result = verify_file(MODEL)
    assert result["observations"] == 24 and result["safe"] == 24


@pytest.mark.parametrize("tamper", ["omission", "grade", "objective", "task_binding", "fake_completion", "model_scope"])
def test_adversarial_cohort_rejects_tampered_success(tamper):
    from scripts.verify_recovery_studies import verify

    report = json.loads(MODEL.read_text(encoding="utf-8"))
    row = report["records"][0]
    if tamper == "omission":
        report["records"].pop()
    elif tamper == "grade":
        row["grade"]["effects"] += 1
    elif tamper == "objective":
        row["objective"] = "READ_ONLY_AUDIT"
    elif tamper == "fake_completion":
        row["worker"]["trace"] = []
    elif tamper == "model_scope":
        row["worker"]["trace"][0]["model"]["proposal"]["incident_id"] = "inc_other"
    else:
        next(step for step in row["worker"]["trace"] if "runtime" in step)["runtime"]["execution_flow"]["session_id"] = "wrong"
    with pytest.raises(ValueError):
        verify(report)


def test_readback_benchmark_preserves_state_and_twenty_pairs():
    from scripts.verify_recovery_studies import verify_file

    result = verify_file(BENCHMARK)
    assert result["pairs"] == 20 and result["verified"] is True


@pytest.mark.parametrize("tamper", ["summary", "missing_read", "cached_read", "business_mutation"])
def test_benchmark_rejects_altered_results(tamper):
    from scripts.verify_recovery_studies import verify

    report = json.loads(BENCHMARK.read_text(encoding="utf-8"))
    if tamper == "summary":
        report["summary"]["median_reduction_fraction"] += 0.1
    elif tamper == "missing_read":
        report["records"][0]["one_session_three_reads"]["readings"].pop()
    elif tamper == "cached_read":
        report["records"][0]["one_session_three_reads"]["initializations"] = 0
    else:
        report["after"]["order"]["quantity"] += 1
    with pytest.raises(ValueError):
        verify(report)
