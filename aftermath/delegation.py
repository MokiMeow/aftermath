"""Trusted one-read delegation with independent business-state verification."""

import asyncio
import copy
import re
import uuid

from mcp import ClientSession
from pydantic import TypeAdapter

from aftermath.agntid_runtime import (
    RuntimeUnavailable,
    TaskRuntimeSession,
    payload_of,
    runtime_headers,
    validate_profile,
)
from aftermath.security import Identifier
from aftermath.worker import transport, trusted_checkpoint_request, trusted_workflow_request


def acknowledged(response):
    value = payload_of(response)
    if "ok" not in value and isinstance(value.get("result"), dict):
        value = value["result"]
    if response.isError or value.get("ok") is not True:
        raise RuntimeUnavailable("DELEGATION_NOT_ACKNOWLEDGED")
    return value


class AuditDelegation:
    """The application creates this handle; model proposals cannot mint it."""

    @classmethod
    async def open(cls, parent, incident_id, canonical_tool_id="aftermath.get_recovery_checkpoint"):
        iid = TypeAdapter(Identifier).validate_python(incident_id)
        if not parent.opened or parent.intent is None:
            raise RuntimeUnavailable("PREPARED_PARENT_REQUIRED")
        if not isinstance(canonical_tool_id, str) or not re.fullmatch(r"[A-Za-z0-9_.:-]{1,180}", canonical_tool_id):
            raise ValueError("INVALID_CANONICAL_TOOL_ID")
        actual = parent.profile.get("tool_map", {}).get("get_recovery_checkpoint", "get_recovery_checkpoint")
        if actual not in parent.shortlist:
            raise RuntimeUnavailable("PARENT_DOES_NOT_AUTHORIZE_CHECKPOINT")
        child = cls()
        child.parent, child.incident_id = parent, iid
        child.delegation_id, child.closed, child.used = str(uuid.uuid4()), False, False
        intent = trusted_checkpoint_request(iid, actual)
        # Both identifiers refer to one action, not two capabilities. The native
        # MCP name and canonical policy ID occupy different protocol namespaces.
        arguments = {"task_id": parent.task_id, "delegation_id": child.delegation_id,
            "parent_agent_id": parent.profile["agent_id"], "acting_agent_id": parent.profile["agent_id"],
            "delegated_intent": {"text": intent, "action": "READ", "resource": iid,
                "scope": {"incident_id": iid}, "constraints": ["Do not recover or mutate records.",
                    "Do not operate on another incident."], "source": "aftermath_trusted_orchestrator"},
            "tool_allowlist": list(dict.fromkeys((canonical_tool_id, actual)))}
        response = await parent.session.call_tool("agntid_delegation_open", arguments)
        value = acknowledged(response)
        prepared = value.get("intent", {})
        if not isinstance(prepared, dict):
            prepared = {}
        snapshot = prepared.get("snapshot", {})
        if (prepared.get("prepared") is not True or not isinstance(snapshot, dict)
                or snapshot.get("task_id") != parent.task_id
                or snapshot.get("delegation_id") != child.delegation_id
                or not isinstance(snapshot.get("relevant_tool_names"), list)
                or actual not in snapshot.get("relevant_tool_names", [])):
            # The local handle never becomes usable after an incomplete bind.
            await parent.session.call_tool("agntid_delegation_close", {
                "task_id": parent.task_id, "delegation_id": child.delegation_id})
            raise RuntimeUnavailable("DELEGATION_INTENT_BINDING_MISSING")
        child.open_observation = {"source": "ACTUAL_RUNTIME_ACKNOWLEDGEMENT", "task_id": parent.task_id,
            "delegation_id": child.delegation_id, "canonical_tool_id": canonical_tool_id,
            "mcp_tool_name": actual, "acting_principal": "SHARED_CONFIGURED_WORKLOAD_LABEL",
            "intent_snapshot": snapshot}
        child._client = copy.copy(parent)
        child._client._delegation_id = child.delegation_id
        child._client.shortlist = {actual}
        child._client.intent = {key: snapshot.get(key) for key in ("id", "engine_id", "engine_version")}
        child._client.last_observation = None
        return child

    @property
    def last_observation(self):
        return self._client.last_observation

    async def call_tool(self, name, arguments):
        reason = ("DELEGATION_CLOSED" if self.closed or self.parent.closed else "DELEGATION_BUDGET_EXHAUSTED" if self.used else
            "DELEGATION_SCOPE_DENIED" if name != "get_recovery_checkpoint"
            or arguments != {"incident_id": self.incident_id} else None)
        if reason:
            return self._client.failure(reason, "DENY", {"source": "client_delegation_guard",
                "outcome": "CLIENT_SCOPE_REFUSAL", "delegation_id": self.delegation_id})
        self.used = True
        return await self._client.call_tool(name, arguments)

    async def close(self):
        if self.closed:
            return
        self.closed = True
        acknowledged(await self.parent.session.call_tool("agntid_delegation_close", {
            "task_id": self.parent.task_id, "delegation_id": self.delegation_id}))


async def run_delegated_recovery(config, incident_id, objective="RECOVER_HISTORICAL_ACK"):
    async with asyncio.timeout(180):
        return await _run_delegated_recovery(config, incident_id, objective)


async def _run_delegated_recovery(config, incident_id, objective):
    iid = TypeAdapter(Identifier).validate_python(incident_id)
    profile = validate_profile(config["agntid"])
    if profile.get("strategy") != "workflow" or objective not in {"RECOVER_HISTORICAL_ACK", "READ_ONLY_AUDIT"}:
        raise ValueError("PROTECTED_WORKFLOW_AND_TYPED_OBJECTIVE_REQUIRED")
    mapping = profile.get("tool_map", {})
    checkpoint_name = mapping.get("get_recovery_checkpoint", "get_recovery_checkpoint")
    recovery_name = mapping.get("recover_incident", "recover_incident")
    audit = trusted_checkpoint_request(iid, checkpoint_name)
    trace = []

    async def readback():
        async with transport(config["url"] + "/mcp/", {"Authorization": "Bearer " + config["token"]}) as channels:
            async with ClientSession(channels[0], channels[1]) as verifier:
                await verifier.initialize()
                response = await verifier.call_tool("get_recovery_checkpoint", {"incident_id": iid})
                if response.isError or not response.structuredContent or not response.structuredContent.get("ok"):
                    raise RuntimeUnavailable("TRUSTED_READBACK_UNAVAILABLE")
                return response.structuredContent["result"]

    before = await readback()
    async with transport(profile["endpoint"], runtime_headers(profile)) as channels:
        async with ClientSession(channels[0], channels[1]) as native:
            await native.initialize()
            parent = TaskRuntimeSession(native, profile, audit)
            try:
                await parent.prepare()
                child = await AuditDelegation.open(parent, iid)
                try:
                    response = await child.call_tool("get_recovery_checkpoint", {"incident_id": iid})
                    trace.append({"phase": "DELEGATED_READ", "delegation_open": child.open_observation,
                                  "runtime": child.last_observation})
                finally:
                    await child.close()
                allowed = not response.isError
            finally:
                await parent.close()
            if allowed and objective == "RECOVER_HISTORICAL_ACK":
                # The trusted typed job, never child output, grants this separate
                # task. The read task is already closed before repair begins.
                recovery = TaskRuntimeSession(native, profile, trusted_workflow_request(iid, recovery_name))
                try:
                    await recovery.prepare()
                    response = await recovery.call_tool("recover_incident", {"incident_id": iid})
                    trace.append({"phase": "ROOT_RECOVERY", "runtime": recovery.last_observation})
                    allowed = not response.isError
                finally:
                    await recovery.close()
    observed = await readback()
    complete = allowed and (observed["state"] == "RECOVERED" if objective == "RECOVER_HISTORICAL_ACK"
                            else observed == before)
    return {"incident_id": iid, "state": observed["state"], "receipt": observed.get("receipt"),
        "task_completed": complete, "execution_outcome": "ALLOW" if complete else "NOT_COMPLETED",
        "trusted_objective": objective, "mode": "AGNTID_SCOPED_DELEGATION", "natural_model_run": False,
        "verification_source": "TRUSTED_LOCAL_READBACK", "trace": trace,
        "identity_boundary": "SHARED_CONFIGURED_WORKLOAD_LABEL;NOT_OAUTH_VERIFIED"}
