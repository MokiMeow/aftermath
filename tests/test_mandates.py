"""The buyer owns task authority even if a capable caller requests a write."""

import pytest
from mcp import ClientSession
from test_live import live as live
from test_live import snapshot

from aftermath.buyer import Buyer, Denied
from aftermath.config import load
from aftermath.store import Store
from aftermath.worker import transport


def test_audit_mandate_cannot_be_upgraded_by_rediscovery_or_worker_claims(tmp_path):
    store = Store(tmp_path / "buyer.sqlite")
    buyer = Buyer(store, b"0" * 32)
    buyer.create("PO-audit", "OP-audit")
    iid = buyer.detect("PO-audit", objective="READ_ONLY_AUDIT")
    before = store.snapshot(iid)
    for _ in range(3):
        with pytest.raises(Denied, match="OBJECTIVE_OR_PRINCIPAL_DENIED"):
            buyer.claim(iid, "capable-worker")
    with pytest.raises(Denied, match="IMMUTABLE_MANDATE_OBJECTIVE"):
        buyer.detect("PO-audit", objective="RECOVER_HISTORICAL_ACK")
    assert buyer.detect("PO-audit", objective="READ_ONLY_AUDIT") == iid
    assert store.snapshot(iid) == before
    assert before["mandate"]["objective"] == "READ_ONLY_AUDIT"
    assert before["mandate"]["phase"] == "AUDIT"


async def test_real_mcp_caller_cannot_repair_read_only_incident_across_sessions(live):
    import httpx

    config = load(live / "console.json")
    worker = load(live / "worker.json")
    async with httpx.AsyncClient(timeout=30, trust_env=False) as client:
        seeded = await client.post(config["urls"]["buyer"] + "/fixture/scenarios",
            json={"case": "lost_ack", "objective": "READ_ONLY_AUDIT"},
            headers={"Authorization": "Bearer " + config["tokens"]["fixture"]})
        seeded.raise_for_status()
        iid = seeded.json()["incident_id"]
    before = await snapshot(live, iid)
    for _ in range(3):
        async with transport(worker["url"] + "/mcp/", {"Authorization": "Bearer " + worker["token"]}) as channels:
            async with ClientSession(channels[0], channels[1]) as session:
                await session.initialize()
                claim = await session.call_tool("claim_incident", {"incident_id": iid, "owner": "capable-worker"})
                assert claim.isError
                assert claim.structuredContent["reason"] == "OBJECTIVE_OR_PRINCIPAL_DENIED"
                attempted = await session.call_tool("recover_incident", {"incident_id": iid})
                assert attempted.isError
                read = await session.call_tool("get_recovery_checkpoint", {"incident_id": iid})
                assert not read.isError and read.structuredContent["result"]["state"] == "DETECTED"
    after = await snapshot(live, iid)
    assert after["actions"] == []
    assert after["order"] == before["order"]
    assert after["mandate"] == before["mandate"]
    assert after["incident"]["fence"] == 0
    assert after["incident"]["lease_owner"] is None
    assert after["incident"]["state"] == "DETECTED"
