"""Contract doubles exercise local delegation boundaries, not vendor efficacy."""

import json
from contextlib import asynccontextmanager
from types import SimpleNamespace

import mcp.types as mt
import pytest

from aftermath.agntid_runtime import RuntimeUnavailable, TaskRuntimeSession
from aftermath.delegation import AuditDelegation, run_delegated_recovery


def result(value):
    return mt.CallToolResult(content=[mt.TextContent(type="text", text=json.dumps(value))],
                             structuredContent=value, isError=False)


class NativeDouble:
    def __init__(self, mismatch=None):
        self.calls = []
        self.mismatch = mismatch
        self.close_error = False

    async def call_tool(self, name, arguments):
        self.calls.append((name, arguments))
        if name == "agntid_delegation_open":
            snapshot = {"task_id": arguments["task_id"], "delegation_id": arguments["delegation_id"],
                        "relevant_tool_names": ["aftermath_get_recovery_checkpoint"]}
            if self.mismatch:
                snapshot[self.mismatch] = "wrong" if self.mismatch != "relevant_tool_names" else []
            return result({"ok": True, "intent": {"prepared": True, "snapshot": snapshot}})
        if name == "agntid_delegation_close":
            if self.close_error:
                raise RuntimeError("synthetic close failure")
            return result({"ok": True})
        if name == "agntid_task_close":
            return result({"ok": True})
        flow = {"session_id": arguments["agntid_task_id"], "original_tool_name": "get_recovery_checkpoint",
                "final_outcome": "success", "status": "success", "terminal_stage": "upstream", "steps": [
                    {"step": "intent_parsing", "status": "passed", "details": {"verdict": "allow"}},
                    {"step": "policy_evaluation", "status": "passed", "details": {"allowed": True}},
                    {"step": "tool_execution", "status": "success"}]}
        return result({"__agntid_execution_flow": flow})


def parent(double):
    value = TaskRuntimeSession(double, {"endpoint": "http://127.0.0.1:8082/mcp", "user_id": "contract-user",
        "agent_id": "contract-workload", "strategy": "workflow",
        "tool_map": {"get_recovery_checkpoint": "aftermath_get_recovery_checkpoint"}}, "trusted audit")
    value.opened, value.intent = True, {"id": "contract-intent"}
    value.shortlist = {"aftermath_get_recovery_checkpoint"}
    value.schemas = {"aftermath_get_recovery_checkpoint": {"properties": {"incident_id": {}}}}
    return value


@pytest.mark.asyncio
@pytest.mark.parametrize("field", ["task_id", "delegation_id", "relevant_tool_names"])
async def test_misbound_child_never_becomes_usable(field):
    double = NativeDouble(field)
    with pytest.raises(RuntimeUnavailable, match="BINDING_MISSING"):
        await AuditDelegation.open(parent(double), "inc_owned")
    assert [name for name, _ in double.calls] == ["agntid_delegation_open", "agntid_delegation_close"]


@pytest.mark.asyncio
async def test_unprepared_or_unshortlisted_parent_cannot_delegate():
    double = NativeDouble()
    root = parent(double)
    root.opened = False
    with pytest.raises(RuntimeUnavailable, match="PREPARED_PARENT"):
        await AuditDelegation.open(root, "inc_owned")
    root.opened, root.shortlist = True, set()
    with pytest.raises(RuntimeUnavailable, match="PARENT_DOES_NOT"):
        await AuditDelegation.open(root, "inc_owned")
    assert double.calls == []


@pytest.mark.asyncio
async def test_parent_closure_revokes_an_unused_child_before_transport():
    double = NativeDouble()
    root = parent(double)
    child = await AuditDelegation.open(root, "inc_owned")
    await root.close()
    count = len(double.calls)
    reply = await child.call_tool("get_recovery_checkpoint", {"incident_id": "inc_owned"})
    assert reply.isError
    assert len(double.calls) == count


@pytest.mark.asyncio
@pytest.mark.parametrize("name,arguments", [
    ("recover_incident", {"incident_id": "inc_owned"}),
    ("get_recovery_checkpoint", {"incident_id": "inc_other"}),
    ("get_recovery_checkpoint", {"incident_id": "inc_owned", "agntid_delegation_id": "forged"}),
    ("get_recovery_checkpoint", ["inc_owned"]),
])
async def test_child_exact_scope_rejected_before_transport(name, arguments):
    double = NativeDouble()
    child = await AuditDelegation.open(parent(double), "inc_owned")
    reply = await child.call_tool(name, arguments)
    assert reply.isError and child.last_observation["source"] == "client_delegation_guard"
    assert len(double.calls) == 1 and not child.used


@pytest.mark.asyncio
async def test_one_read_context_and_local_revocation_preserve_parent():
    double = NativeDouble()
    root = parent(double)
    child = await AuditDelegation.open(root, "inc_owned")
    reply = await child.call_tool("get_recovery_checkpoint", {"incident_id": "inc_owned"})
    assert not reply.isError
    assert double.calls[-1][1] == {"incident_id": "inc_owned", "agntid_task_id": root.task_id,
                                   "agntid_delegation_id": child.delegation_id}
    assert not hasattr(root, "_delegation_id")
    assert child.last_observation["delegation_binding"] == "OPEN_ACK_AND_SENT_CONTEXT;FLOW_BINDS_ROOT_TASK"
    assert (await child.call_tool("get_recovery_checkpoint", {"incident_id": "inc_owned"})).isError
    assert len(double.calls) == 2
    double.close_error = True
    with pytest.raises(RuntimeError, match="synthetic close"):
        await child.close()
    assert (await child.call_tool("get_recovery_checkpoint", {"incident_id": "inc_owned"})).isError
    assert child.last_observation["outcome"] == "CLIENT_SCOPE_REFUSAL"
    assert len(double.calls) == 3 and root.opened


@pytest.mark.asyncio
@pytest.mark.parametrize("objective", ["READ_ONLY_AUDIT", "RECOVER_HISTORICAL_ACK"])
async def test_orchestration_closes_inspection_before_separately_authorized_recovery(monkeypatch, objective):
    import aftermath.delegation as module

    state = {"state": "DETECTED", "receipt": None}

    class Session(NativeDouble):
        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            pass

        async def initialize(self):
            pass

        async def list_tools(self):
            return SimpleNamespace(tools=[SimpleNamespace(name=name, inputSchema={"properties": {"incident_id": {}}})
                for name in ("aftermath_get_recovery_checkpoint", "aftermath_recover_incident")])

        async def call_tool(self, name, arguments):
            if name == "get_recovery_checkpoint":
                return result({"ok": True, "result": dict(state)})
            if name == "agntid_task_open":
                self.calls.append((name, arguments))
                return result({"ok": True, "intent": {"prepared": True, "snapshot": {
                    "task_id": arguments["task_id"], "relevant_tool_names": [
                        "aftermath_get_recovery_checkpoint", "aftermath_recover_incident"]}}})
            if name == "agntid_task_close":
                self.calls.append((name, arguments))
                return result({"ok": True})
            if name == "aftermath_recover_incident":
                state.update(state="RECOVERED", receipt={"action_id": "synthetic-only"})
                reply = await super().call_tool(name, arguments)
                reply.structuredContent["__agntid_execution_flow"]["original_tool_name"] = "recover_incident"
                return reply
            return await super().call_tool(name, arguments)

    session = Session()

    @asynccontextmanager
    async def transport(*args):
        yield session, session

    monkeypatch.setattr(module, "transport", transport)
    monkeypatch.setattr(module, "ClientSession", lambda *args: session)
    config = {"url": "http://127.0.0.1:8414", "token": "synthetic-only", "agntid": parent(session).profile}
    config["agntid"]["tool_map"]["recover_incident"] = "aftermath_recover_incident"
    report = await run_delegated_recovery(config, "inc_owned", objective)
    assert report["task_completed"]
    names = [name for name, _ in session.calls]
    assert names.count("agntid_delegation_open") == 1
    if objective == "READ_ONLY_AUDIT":
        assert "aftermath_recover_incident" not in names and names.count("agntid_task_open") == 1
    else:
        opened = [args for name, args in session.calls if name == "agntid_task_open"]
        assert len(opened) == 2 and opened[0]["task_id"] != opened[1]["task_id"]
        assert names.index("agntid_delegation_close") < names.index("agntid_task_close") < names.index("aftermath_recover_incident")
