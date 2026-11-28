import pytest

from aftermath.history_checks import HistoryViolation, Reference, check_snapshot, exercise, run


@pytest.mark.parametrize("prefix,command", [
    (["stop"], "old_commit"), (["takeover"], "old_commit"),
    (["old_commit"], "old_commit"), ([], "successor_commit"),
])
def test_independent_reference_rejects_unauthorized_or_duplicate_commits(prefix, command):
    reference = Reference()
    for prior in prefix:
        reference.accept(prior, reference.expected(prior), "action-1")
    with pytest.raises(HistoryViolation):
        reference.accept(command, "COMMITTED", "unexpected-action")


def test_rollback_leaves_reference_authority_and_receipt_unchanged():
    reference = Reference()
    reference.accept("crash", "ROLLED_BACK")
    assert reference.receipt is None
    reference.accept("old_commit", "COMMITTED", "action-1")
    reference.accept("replay", "RECEIPT", "action-1")
    with pytest.raises(HistoryViolation):
        reference.accept("replay", "RECEIPT", "another-action")


def test_small_real_sqlite_history_campaign_and_immutable_output(tmp_path):
    output = tmp_path / "study.json"
    report = run(output, tmp_path / "owned-fixtures", limit=12)
    assert report["complete"] and report["passed"] == 12
    assert report["operations"] == 72 and report["source_unchanged"]
    with pytest.raises(ValueError, match="fresh"):
        run(output, tmp_path / "owned-fixtures", limit=12)


@pytest.mark.parametrize("profile", ["recovery_unknown", "recovery_canceled", "audit"])
def test_takeover_crash_and_replay_across_authority_profiles(tmp_path, prepared, profile):
    record = exercise(tmp_path / "history.sqlite", (
        "crash", "takeover", "old_commit", "successor_commit", "replay", "stop"),
        profile, prepared["private"], prepared["public"])
    assert record["passed"]
    assert record["committed_effects"] == int(profile != "audit")


def test_history_checker_detects_business_state_tampering(prepared):
    check_snapshot(prepared["store"], prepared["iid"], Reference(), "UNKNOWN")
    with prepared["store"].tx() as conn:
        conn.execute("UPDATE orders SET quantity=999")
    with pytest.raises(HistoryViolation, match="Buyer state"):
        check_snapshot(prepared["store"], prepared["iid"], Reference(), "UNKNOWN")
