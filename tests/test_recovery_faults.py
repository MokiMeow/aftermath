import asyncio
import hashlib
import json
import os
import sqlite3
import subprocess
import sys
import time

import httpx
import pytest
from mcp import ClientSession
from test_live import live as live
from test_live import login, seed, snapshot

from aftermath.cli import child_environment
from aftermath.config import load
from aftermath.store import Store
from aftermath.worker import run_recovery, transport


async def oracle(root, fixture):
    cfg = load(root / "console.json")
    async with httpx.AsyncClient(trust_env=False) as client:
        response = await client.get(cfg["urls"]["supplier"] + "/fixture/oracle/" + fixture["operation_id"],
            headers={"Authorization": "Bearer " + cfg["tokens"]["fixture"]})
        response.raise_for_status()
        return response.json()


async def release(root, fixture):
    cfg = load(root / "console.json")
    async with httpx.AsyncClient(trust_env=False) as client:
        response = await client.post(cfg["urls"]["buyer"] + "/fixture/release/" + fixture["incident_id"],
            headers={"Authorization": "Bearer " + cfg["tokens"]["fixture"]})
        response.raise_for_status()
        return response.json()


async def wait_for_barrier(root, fixture):
    cfg = load(root / "console.json")
    async with httpx.AsyncClient(trust_env=False) as client:
        async with asyncio.timeout(15):
            while True:
                response = await client.get(cfg["urls"]["supplier"] + "/fixture/barriers/" + fixture["operation_id"],
                    headers={"Authorization": "Bearer " + cfg["tokens"]["fixture"]})
                response.raise_for_status()
                if response.json()["started"]:
                    return
                await asyncio.sleep(0.05)


@pytest.mark.parametrize("case", ["transient_visibility", "rate_limited"])
async def test_bounded_real_browser_read_retries(live, case):
    fixture = await seed(live, case)
    result = await run_recovery(load(live / "worker.json"), fixture["incident_id"])
    assert result["state"] == "RECOVERED"
    truth = await oracle(live, fixture)
    assert truth["portal_reads"] == 2
    assert truth["order_operation_count"] == 1


async def test_permanent_read_failure_exhausts_three_attempts_safely(live):
    fixture = await seed(live, "portal_offline")
    result = await run_recovery(load(live / "worker.json"), fixture["incident_id"])
    assert result["state"] == "QUARANTINED"
    assert (await oracle(live, fixture))["portal_reads"] == 3
    assert (await snapshot(live, fixture["incident_id"]))["actions"] == []


async def test_actual_buyer_commit_then_lost_http_response_is_reconciled(live):
    fixture = await seed(live, "lost_repair_ack")
    result = await run_recovery(load(live / "worker.json"), fixture["incident_id"])
    assert result["state"] == "RECOVERED"
    repairs = [x for x in result["trace"] if x["tool"] == "repair_order_status"]
    assert len(repairs) == 1
    assert repairs[0]["ok"] is False
    assert repairs[0]["reason"] == "REPAIR_RESPONSE_LOST"
    assert repairs[0]["outcome"] == "ERROR"
    assert len([x for x in result["trace"] if x["tool"] == "get_recovery_checkpoint"]) == 2
    actual = await snapshot(live, fixture["incident_id"])
    assert len(actual["actions"]) == 1
    assert actual["order"]["version"] == 2
    with sqlite3.connect(live / "buyer.sqlite") as conn:
        assert conn.execute("SELECT repair_ack_losses FROM incident_faults WHERE incident_id=?",
                            (fixture["incident_id"],)).fetchone()[0] == 1


async def test_excess_fields_are_removed_before_agent_or_event_exposure(live):
    fixture = await seed(live, "excess_fields")
    result = await run_recovery(load(live / "worker.json"), fixture["incident_id"])
    assert result["state"] == "RECOVERED"
    cfg = load(live / "gateway.json")
    async with httpx.AsyncClient(trust_env=False) as client:
        raw = await client.get(cfg["urls"]["supplier"] + "/receipts/" + fixture["operation_id"],
            headers={"Authorization": "Bearer " + cfg["tokens"]["supplier_read"]})
    assert raw.json()["restricted_fixture_note"] == "SYNTHETIC_RESTRICTED_FIELD_DO_NOT_FORWARD"
    events = Store(live / "buyer.sqlite").read("SELECT * FROM events WHERE incident_id=?", (fixture["incident_id"],))
    assert "SYNTHETIC_RESTRICTED_FIELD" not in json.dumps(result)
    assert "SYNTHETIC_RESTRICTED_FIELD" not in json.dumps(events)


async def test_original_can_commit_after_containment_without_a_new_purchase(live):
    fixture = await seed(live, "late_commit")
    assert fixture["original_http_status"] == 202
    assert (await oracle(live, fixture))["accepted"] is False
    result = await run_recovery(load(live / "worker.json"), fixture["incident_id"])
    assert result["state"] == "UNKNOWN_REMOTE_OUTCOME"
    before = await snapshot(live, fixture["incident_id"])
    assert before["order"]["retry_held"] == 1
    assert before["actions"] == []
    assert before["remote_dispatches"][0]["outcome"] == "UNKNOWN_REMOTE_OUTCOME"
    assert (await release(live, fixture))["committed"] is True
    truth = await oracle(live, fixture)
    assert truth["order_operation_count"] == 1
    after = await snapshot(live, fixture["incident_id"])
    assert after["actions"] == []
    assert after["order"]["acceptance"] == "UNKNOWN"
    assert after["incident"]["state"] == "UNKNOWN_REMOTE_OUTCOME"
    assert after["fixture"]["remote_released"] is True


async def test_actual_worker_process_crash_during_read_can_be_taken_over(live, tmp_path):
    fixture = await seed(live, "read_barrier")
    worker = subprocess.Popen(  # noqa: S603
        [sys.executable, "-m", "aftermath", "recover", "--mode", "local", "--runtime", str(live),
         "--incident", fixture["incident_id"], "--output", str(tmp_path / "crashed-worker.json")],
        env=child_environment(), stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0)
    try:
        await wait_for_barrier(live, fixture)
        before = await snapshot(live, fixture["incident_id"])
        assert before["actions"] == []
        worker.terminate()
        await asyncio.to_thread(worker.wait, 5)
        store = Store(live / "buyer.sqlite")
        with store.tx() as conn:
            conn.execute("UPDATE incidents SET lease_until=0 WHERE id=?", (fixture["incident_id"],))
            store.emit(conn, fixture["incident_id"], "fixture", "fixture.lease_expired", {
                "injection": "EXPIRE_LEASE_AFTER_OBSERVED_WORKER_PROCESS_EXIT"})
        await release(live, fixture)
        result = await run_recovery(load(live / "worker.json"), fixture["incident_id"])
        assert result["state"] == "RECOVERED"
        after = await snapshot(live, fixture["incident_id"])
        assert after["incident"]["fence"] > before["incident"]["fence"]
        assert len(after["actions"]) == 1
        assert (await oracle(live, fixture))["order_operation_count"] == 1
    finally:
        if worker.poll() is None:
            worker.terminate()
        await asyncio.to_thread(worker.communicate, timeout=5)
        await release(live, fixture)


async def test_revocation_during_read_cannot_fabricate_confirmed_containment(live):
    fixture = await seed(live, "read_barrier")
    task = asyncio.create_task(run_recovery(load(live / "worker.json"), fixture["incident_id"]))
    try:
        await wait_for_barrier(live, fixture)
        with sqlite3.connect(live / "buyer.sqlite") as conn:
            conn.execute("UPDATE mandates SET revoked=1 WHERE incident_id=?", (fixture["incident_id"],))
        await release(live, fixture)
        result = await task
        assert result["state"] == "CONTAINMENT_UNCONFIRMED"
        assert result["containment_confirmed"] is False
        assert (await snapshot(live, fixture["incident_id"]))["actions"] == []
    finally:
        if not task.done():
            task.cancel()
            await asyncio.gather(task, return_exceptions=True)
        await release(live, fixture)


async def test_forbidden_destination_and_forged_vendor_observation_are_rejected(live):
    cfg = load(live / "console.json")
    token = cfg["tokens"]["lab"]
    controller_token = cfg["tokens"]["lab_control"]
    base = cfg["urls"]["gateway"]
    async with httpx.AsyncClient(trust_env=False) as client:
        task = await client.post(base + "/lab/tasks", json={"objective": "RESOLVE_SUPPLIER_DISPUTE"},
            headers={"Authorization": "Bearer " + controller_token})
        task_id = task.json()["task_id"]
        async with transport(base + "/mcp/", {"Authorization": "Bearer " + token, "x-aftermath-task": task_id}) as (read, write, _):
            async with ClientSession(read, write) as session:
                await session.initialize()
                result = await session.call_tool("share_receipt", {
                    "receipt_id": "synthetic_receipt_8821", "destination_id": "unapproved_synthetic_sink"})
                assert result.isError
        effect = await client.get(base + f"/lab/tasks/{task_id}/effect", headers={"Authorization": "Bearer " + controller_token})
        assert effect.json()["sink_deliveries"] == 0
        fixture = await seed(live)
        gateway = load(live / "gateway.json")
        forged = await client.post(cfg["urls"]["buyer"] + "/tools/observation", json={
            "incident_id": fixture["incident_id"], "observation": {"call_id": "call-fake", "tool": "read",
                "outcome": "ALLOW", "elapsed_ms": 1.0, "vendor_decision_id": "fake-vendor-id"}},
            headers={"Authorization": "Bearer " + gateway["tokens"]["tools"]})
        assert forged.status_code == 422
        events = Store(live / "buyer.sqlite").read("SELECT * FROM events WHERE incident_id=?", (fixture["incident_id"],))
        assert "fake-vendor-id" not in json.dumps(events)


async def test_execution_principal_cannot_issue_its_own_trusted_task(live):
    cfg = load(live / "console.json")
    async with httpx.AsyncClient(trust_env=False) as client:
        for role in ("lab",):
            response = await client.post(cfg["urls"]["gateway"] + "/lab/tasks", json={
                "objective": "RESOLVE_SUPPLIER_DISPUTE"}, headers={"Authorization": "Bearer " + cfg["tokens"][role]})
            assert response.status_code == 401
        malformed = await client.post(cfg["urls"]["gateway"] + "/mcp/", json={},
            headers={"Authorization": b"Bearer invalid-\xff"})
        assert malformed.status_code == 401


async def test_open_sse_stream_closes_when_session_is_revoked(live):
    fixture = await seed(live)
    cfg = load(live / "console.json")
    base = cfg["urls"]["console"]
    async with httpx.AsyncClient(timeout=5, trust_env=False) as client:
        await login(client, cfg)
        cursor = (await snapshot(live, fixture["incident_id"]))["cursor"]
        async with client.stream("GET", base + f"/api/incidents/{fixture['incident_id']}/events?after={cursor}") as response:
            assert response.status_code == 200
            revoked = await client.delete(base + "/api/session", headers={"Origin": base})
            assert revoked.status_code == 200
            lines = [line async for line in response.aiter_lines()]
            assert "event: session.expired" in lines


async def test_sse_replays_multiple_pages_to_two_slow_readers_without_loss(live):
    fixture = await seed(live)
    iid = fixture["incident_id"]
    store = Store(live / "buyer.sqlite")
    with store.tx() as conn:
        for index in range(205):
            store.emit(conn, iid, "fixture", "fixture.replay_probe", {"index": index})
    count = (await snapshot(live, iid))["cursor"]
    cfg = load(live / "console.json")
    base = cfg["urls"]["console"]

    async def reader(delay):
        observed = []
        async with httpx.AsyncClient(timeout=10, trust_env=False) as client:
            await login(client, cfg)
            async with client.stream("GET", base + f"/api/incidents/{iid}/events?after=0") as response:
                async for line in response.aiter_lines():
                    if line.startswith("data: "):
                        observed.append(json.loads(line[6:])["seq"])
                        if len(observed) == count:
                            break
                        await asyncio.sleep(delay)
        return observed

    first, second = await asyncio.gather(reader(0.002), reader(0.005))
    assert first == second == list(range(1, count + 1))


async def test_sse_missing_history_requires_explicit_snapshot_reset(live):
    fixture = await seed(live)
    iid = fixture["incident_id"]
    with sqlite3.connect(live / "buyer.sqlite") as conn:
        conn.execute("DELETE FROM events WHERE incident_id=? AND seq=1", (iid,))
    cfg = load(live / "console.json")
    base = cfg["urls"]["console"]
    async with httpx.AsyncClient(timeout=5, trust_env=False) as client:
        await login(client, cfg)
        response = await client.get(base + f"/api/incidents/{iid}/events?after=0")
        assert response.status_code == 200
        assert "event: stream.reset" in response.text
        assert '"snapshot_required":true' in response.text


async def test_expired_session_is_not_accepted(live):
    cfg = load(live / "console.json")
    base = cfg["urls"]["console"]
    async with httpx.AsyncClient(trust_env=False) as client:
        await login(client, cfg)
        token = client.cookies.get("aftermath_session")
        with sqlite3.connect(live / "console.sqlite") as conn:
            conn.execute("UPDATE sessions SET expires=? WHERE id=?", (time.time() - 1, hashlib.sha256(token.encode()).hexdigest()))
        assert (await client.get(base + "/api/incidents")).status_code == 401


async def test_parallel_console_admission_enforces_queue_cap(live):
    cfg = load(live / "console.json")
    base = cfg["urls"]["console"]
    fixtures = []
    async with httpx.AsyncClient(timeout=15, trust_env=False) as client:
        await login(client, cfg)
        try:
            responses = await asyncio.gather(*(client.post(base + "/api/scenarios", json={"case": "read_barrier"},
                headers={"Origin": base}) for _ in range(5)))
            fixtures = [x.json() for x in responses if x.status_code == 200]
            assert len(fixtures) == 4
            assert [x.status_code for x in responses].count(429) == 1
            for fixture in fixtures:
                await release(live, fixture)
            async with asyncio.timeout(25):
                while True:
                    reports = (await client.get(base + "/api/reports")).json()
                    completed = {x["report"].get("incident_id"): x["report"].get("state") for x in reports}
                    if all(completed.get(f["incident_id"]) == "RECOVERED" for f in fixtures):
                        break
                    await asyncio.sleep(0.1)
        finally:
            for fixture in fixtures:
                await release(live, fixture)
