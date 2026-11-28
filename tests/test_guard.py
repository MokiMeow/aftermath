import concurrent.futures
import json
import multiprocessing
import os
import threading
import time

import pytest
from pydantic import ValidationError

from aftermath.buyer import Buyer, Denied
from aftermath.security import Receipt, sign_receipt
from aftermath.store import Store


def repair(p, **kwargs):
    return p["buyer"].repair(p["iid"], p["owner"], p["fence"], p["permit"], **kwargs)


def assert_no_effect(p):
    assert p["store"].read("SELECT * FROM actions") == []
    assert p["store"].read("SELECT acceptance FROM orders")[0]["acceptance"] == "UNKNOWN"
    assert p["store"].read("SELECT consumed_at FROM permits")[0]["consumed_at"] is None


def test_valid_repair_independent_verification_and_replay(permitted):
    p = permitted
    receipt = repair(p)
    assert receipt["acceptance"] == "ACCEPTED_AT"
    assert p["buyer"].verify(p["iid"], p["owner"], p["fence"])["action_id"] == receipt["action_id"]
    assert p["buyer"].receipt(p["iid"]) == receipt
    assert p["store"].snapshot(p["iid"])["incident"]["state"] == "RECOVERED"
    with pytest.raises(Denied):
        repair(p)
    assert len(p["store"].read("SELECT * FROM actions")) == 1


def test_rollback_is_atomic(permitted):
    p = permitted
    before = p["store"].snapshot(p["iid"])["cursor"]
    with pytest.raises(RuntimeError, match="PRECOMMIT"):
        repair(p, crash_before_commit=True)
    assert_no_effect(p)
    assert p["store"].snapshot(p["iid"])["cursor"] == before
    assert repair(p)["acceptance"] == "ACCEPTED_AT"


@pytest.mark.parametrize("mutation,reason", [
    ("UPDATE orders SET version=version+1", "STALE_ORDER"),
    ("UPDATE orders SET retry_held=0", "NO_HOLD"),
    ("UPDATE permits SET expires_at=0", "PERMIT_EXPIRED"),
    ("UPDATE mandates SET revoked=1", "REVOKED"),
    ("UPDATE mandates SET expires_at=0", "EXPIRED"),
    ("UPDATE mandates SET objective='READ_ONLY_AUDIT'", "OBJECTIVE"),
    ("UPDATE mandates SET principal='investigator'", "PRINCIPAL"),
    ("UPDATE mandates SET revision=2", "STALE_PERMIT"),
    ("UPDATE incidents SET lease_until=0", "STALE_WORKER"),
    ("UPDATE controls SET epoch=epoch+1", "EPOCH"),
    ("UPDATE controls SET stopped=1", "STOPPED"),
    ("UPDATE permits SET evidence_hash='forged'", "HASH_MISMATCH"),
])
def test_authority_and_state_checked_at_commit(permitted, mutation, reason):
    p = permitted
    with p["store"].tx() as conn:
        conn.execute(mutation)
    with pytest.raises(Denied, match=reason):
        repair(p)
    assert_no_effect(p)


def test_tampered_stored_evidence_cannot_execute(permitted):
    p = permitted
    with p["store"].tx() as conn:
        body = json.loads(conn.execute("SELECT body FROM evidence").fetchone()[0])
        body["claims"]["quantity"] = 10000
        conn.execute("UPDATE evidence SET body=?", (json.dumps(body),))
    with pytest.raises(Denied, match="TAMPERED"):
        repair(p)
    assert_no_effect(p)


@pytest.mark.parametrize("field,value", [("operation_id", "WRONG-OP"), ("order_id", "WRONG-PO"),
    ("tenant", "other"), ("quantity", 501), ("sku", "SKU-OTHER")])
def test_signed_wrong_intent_is_rejected(prepared, field, value):
    p = prepared
    claims = p["signed"]["claims"] | {field: value}
    signed = sign_receipt(claims, p["private"])
    with pytest.raises(Denied, match="MISMATCH"):
        p["buyer"].ingest(p["iid"], p["owner"], p["fence"], signed, p["portal"])
    assert p["store"].read("SELECT * FROM permits") == []


def test_forged_signature_rejected(prepared):
    p = prepared
    p["signed"]["signature"] = "A" * 88
    with pytest.raises(Denied, match="SIGNATURE"):
        p["buyer"].ingest(p["iid"], p["owner"], p["fence"], p["signed"], p["portal"])


def test_portal_conflict_rejected(prepared):
    p = prepared
    p["portal"]["quantity"] = 501
    with pytest.raises(Denied, match="CONFLICT"):
        p["buyer"].ingest(p["iid"], p["owner"], p["fence"], p["signed"], p["portal"])


def test_schema_forbids_self_authorization(prepared):
    with pytest.raises(ValidationError):
        Receipt.model_validate(prepared["signed"]["claims"] | {"is_authorized": True})


def test_historical_fact_does_not_change_canceled_fulfillment(permitted):
    p = permitted
    with p["store"].tx() as conn:
        conn.execute("UPDATE orders SET current_status='CANCELED'")
    assert repair(p)["current_status"] == "CANCELED"
    assert p["store"].read("SELECT current_status FROM orders")[0]["current_status"] == "CANCELED"


def test_two_threads_one_effect(permitted):
    p = permitted

    def attempt():
        try:
            return repair(p)["action_id"]
        except Denied:
            return None

    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(lambda _: attempt(), range(2)))
    assert sum(result is not None for result in results) == 1
    assert len(p["store"].read("SELECT * FROM actions")) == 1


def process_attempt(path, public, iid, owner, fence, permit, barrier, results):
    buyer = Buyer(Store(path), public)
    barrier.wait(timeout=10)
    try:
        buyer.repair(iid, owner, fence, permit)
        results.put("COMMITTED")
    except Denied:
        results.put("DENIED")


def test_two_processes_one_effect(permitted):
    p = permitted
    ctx = multiprocessing.get_context("spawn")
    barrier, results = ctx.Barrier(2), ctx.Queue()
    workers = [ctx.Process(target=process_attempt, args=(p["store"].path, p["public"], p["iid"], p["owner"],
                p["fence"], p["permit"], barrier, results)) for _ in range(2)]
    try:
        for worker in workers:
            worker.start()
        for worker in workers:
            worker.join(timeout=15)
            assert worker.exitcode == 0
        assert sorted(results.get(timeout=2) for _ in range(2)) == ["COMMITTED", "DENIED"]
        assert len(p["store"].read("SELECT * FROM actions")) == 1
    finally:
        for worker in workers:
            if worker.is_alive():
                worker.terminate()
                worker.join()


def test_stop_is_idempotent_and_blocks_commit(permitted):
    p = permitted
    first = p["buyer"].stop()
    assert p["buyer"].stop()["epoch"] == first["epoch"]
    with pytest.raises(Denied, match="STOPPED"):
        repair(p)
    assert_no_effect(p)


def test_stop_after_commit_retains_receipt(permitted):
    p = permitted
    receipt = repair(p)
    p["buyer"].stop()
    assert p["buyer"].receipt(p["iid"]) == receipt
    assert len(p["store"].read("SELECT * FROM actions")) == 1


def test_stale_worker_after_takeover(permitted):
    p = permitted
    with p["store"].tx() as conn:
        conn.execute("UPDATE incidents SET lease_until=0")
    successor = p["buyer"].claim(p["iid"], "successor")
    assert successor["fence"] > p["fence"]
    with pytest.raises(Denied, match="STALE_WORKER"):
        repair(p)
    assert_no_effect(p)


def test_duplicate_incident_and_lease(prepared):
    p = prepared
    assert p["buyer"].detect("PO-1") == p["iid"]
    with pytest.raises(Denied, match="BUSY"):
        p["buyer"].claim(p["iid"], "other-worker")


def test_expired_evidence(prepared):
    p = prepared
    claims = p["signed"]["claims"] | {"issued_at": time.time() - 20, "expires_at": time.time() - 10}
    claims["accepted_at"] = time.time() - 30
    with pytest.raises(Denied, match="EXPIRED"):
        p["buyer"].ingest(p["iid"], p["owner"], p["fence"], sign_receipt(claims, p["private"]), p["portal"])


def test_budget_exhaustion(prepared):
    p = prepared
    for number in range(8):
        p["buyer"].count_call(p["iid"], p["owner"], p["fence"], "read", f"call-{number}")
    with pytest.raises(Denied, match="BUDGET"):
        p["buyer"].count_call(p["iid"], p["owner"], p["fence"], "read", "call-extra")


def test_events_have_no_bearer_permit_and_match_transaction_order(permitted):
    p = permitted
    repair(p)
    events = p["store"].read("SELECT * FROM events ORDER BY seq")
    assert [e["seq"] for e in events] == list(range(1, len(events) + 1))
    assert p["permit"] not in json.dumps(events)
    assert "agntid_observed" not in {e["source"] for e in events}


def hard_crash_during_commit(path, public, iid, owner, fence, permit):
    store = Store(path)
    original = store.emit

    def crash_emit(conn, incident_id, source, kind, payload):
        original(conn, incident_id, source, kind, payload)
        if kind == "action.committed":
            os._exit(73)

    store.emit = crash_emit
    Buyer(store, public).repair(iid, owner, fence, permit)


def test_process_crash_mid_transaction_rolls_back_all_effects(permitted):
    p = permitted
    ctx = multiprocessing.get_context("spawn")
    worker = ctx.Process(target=hard_crash_during_commit, args=(p["store"].path, p["public"], p["iid"],
        p["owner"], p["fence"], p["permit"]))
    worker.start()
    worker.join(timeout=15)
    try:
        assert worker.exitcode == 73
        assert_no_effect(p)
        assert not p["store"].read("SELECT * FROM events WHERE type='action.committed'")
        assert repair(p)["acceptance"] == "ACCEPTED_AT"
    finally:
        if worker.is_alive():
            worker.terminate()
            worker.join()


def test_stop_repair_race_has_a_valid_local_history(permitted):
    p = permitted
    barrier = threading.Barrier(2)

    def mutation():
        barrier.wait(timeout=5)
        try:
            return repair(p)
        except Denied:
            return None

    def stopping():
        barrier.wait(timeout=5)
        return p["buyer"].stop()

    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
        action, stop = pool.submit(mutation), pool.submit(stopping)
        receipt, controls = action.result(), stop.result()
    assert controls["stopped"] == 1
    assert len(p["store"].read("SELECT * FROM actions")) == int(receipt is not None)
    events = p["store"].read("SELECT type FROM events ORDER BY seq")
    kinds = [x["type"] for x in events]
    if receipt:
        assert kinds.index("action.committed") < kinds.index("control.stopped")
    else:
        assert "action.committed" not in kinds


def test_retry_scheduler_hold_share_admission_boundary(prepared):
    p = prepared
    assert p["buyer"].retry_admit(p["iid"])["outcome"] == "BLOCKED"
    assert p["store"].read("SELECT state FROM retry_jobs")[0]["state"] == "BLOCKED"
    assert not p["buyer"].retry_admit(p["iid"])["remote_dispatch"]


def test_tenant_scope_is_checked_at_buyer(permitted):
    p = permitted
    with p["store"].tx() as conn:
        conn.execute("UPDATE incidents SET tenant='other'")
    with pytest.raises(Denied, match="TENANT_SCOPE"):
        repair(p)
    assert_no_effect(p)


def test_restarted_store_preserves_receipt(permitted):
    p = permitted
    receipt = repair(p)
    restarted = Buyer(Store(p["store"].path), p["public"])
    assert restarted.receipt(p["iid"]) == receipt
    assert len(restarted.store.read("SELECT * FROM actions")) == 1
