"""Actual local MCP workflow tests, not AgntID decision measurements."""

import json

import httpx
import pytest
from mcp import ClientSession
from test_live import seed

from aftermath.cli import stack
from aftermath.config import initialize, load, restrict_runtime_worker
from aftermath.worker import transport


@pytest.mark.parametrize("case,expected", [("lost_ack", "RECOVERED"),
    ("lost_repair_ack", "RECOVERED"), ("quantity_mismatch", "QUARANTINED"),
    ("alternate_incident_prefix", "RECOVERED")])
async def test_workflow_retains_guard_and_replay_does_not_duplicate(tmp_path, case, expected):
    initialize(tmp_path, 27410)
    config = load(tmp_path / "console.json")
    worker = load(tmp_path / "worker.json")
    with stack(tmp_path):
        seeded = await seed(tmp_path, case)
        iid = seeded["incident_id"]
        async with httpx.AsyncClient(trust_env=False) as client:
            async with transport(worker["url"] + "/mcp/", {"Authorization": "Bearer " + worker["token"]}) as (read, write, _):
                async with ClientSession(read, write) as session:
                    await session.initialize()
                    first = await session.call_tool("recover_incident", {"incident_id": iid})
                    value = first.structuredContent or json.loads(first.content[0].text)
                    assert value["result"]["state"] == expected
                    if expected == "RECOVERED":
                        replay = await session.call_tool("recover_incident", {"incident_id": iid})
                        assert replay.structuredContent["result"]["replay"] == "EXISTING_RECEIPT_NO_MUTATION"
                    rejected = await session.call_tool("recover_incident", {"incident_id": iid, "quantity": 999})
                    assert rejected.isError
            observed = await client.get(config["urls"]["buyer"] + "/control/incidents/" + iid,
                headers={"Authorization": "Bearer " + config["tokens"]["control"]})
            actual = observed.json()
            assert actual["incident"]["state"] == expected
            assert len(actual["actions"]) == int(expected == "RECOVERED")
            assert actual["order"]["quantity"] == 500


async def test_scoped_runtime_credential_cannot_invoke_internal_primitives(tmp_path):
    initialize(tmp_path, 28410)
    restrict_runtime_worker(tmp_path)
    worker = load(tmp_path / "worker.json")
    config = load(tmp_path / "console.json")
    with stack(tmp_path):
        seeded = await seed(tmp_path)
        iid = seeded["incident_id"]
        async with httpx.AsyncClient(trust_env=False) as client:
            async with transport(worker["url"] + "/mcp/", {"Authorization": "Bearer " + worker["token"]}) as (read, write, _):
                async with ClientSession(read, write) as session:
                    await session.initialize()
                    tools = await session.list_tools()
                    assert {tool.name for tool in tools.tools} == {"recover_incident", "get_recovery_checkpoint"}
                    denied = await session.call_tool("claim_incident", {"incident_id": iid, "owner": "scope-probe"})
                    assert denied.isError
                    assert denied.structuredContent["reason"] == "PRINCIPAL_TOOL_SCOPE_DENIED"
                    repair = await session.call_tool("repair_order_status", {"incident_id": iid, "owner": "scope-probe",
                        "fence": 1, "order_id": "PO-unrelated", "permit_ref": "permit-unrelated", "target_status": "ACCEPTED_AT"})
                    assert repair.isError
                    assert repair.structuredContent["reason"] == "PRINCIPAL_TOOL_SCOPE_DENIED"
                    checkpoint = await session.call_tool("get_recovery_checkpoint", {"incident_id": iid})
                    assert checkpoint.structuredContent["result"]["state"] == "DETECTED"
                    recovered = await session.call_tool("recover_incident", {"incident_id": iid})
                    assert recovered.structuredContent["result"]["state"] == "RECOVERED"
            observed = await client.get(config["urls"]["buyer"] + "/control/incidents/" + iid,
                headers={"Authorization": "Bearer " + config["tokens"]["control"]})
            assert len(observed.json()["actions"]) == 1
