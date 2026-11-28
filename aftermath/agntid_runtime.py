"""Task-aware native MCP adapter for the documented AgntID wire contract.

Protocol reference: AGNTID-AI/agntid-python at 69556717061960ca610051076f341288412ee50d.
This adapter records transport observations, never invents vendor audit records.
"""

import asyncio
import json
import os
import re
import uuid
from urllib.parse import urlsplit

import mcp.types as mt


class RuntimeUnavailable(Exception):
    pass


def validate_profile(value):
    if not isinstance(value, dict) or set(value) - {
        "endpoint", "token_environment", "agent_id", "user_id", "tool_map", "require_intent", "strategy"
    }:
        raise ValueError("Invalid AgntID profile fields")
    endpoint = value.get("endpoint", "")
    parsed = urlsplit(endpoint)
    if (parsed.scheme not in ("http", "https") or not parsed.hostname or parsed.username or parsed.password
            or parsed.query or parsed.fragment or not parsed.path.rstrip("/").endswith("/mcp")
            or (parsed.scheme == "http" and parsed.hostname not in ("127.0.0.1", "localhost"))):
        raise ValueError("AgntID requires an exact HTTPS MCP endpoint or an owned loopback HTTP endpoint")
    environment = value.get("token_environment", "")
    if environment and not re.fullmatch(r"AGNTID_[A-Z0-9_]{1,80}", environment):
        raise ValueError("Use an explicit AGNTID_ credential environment variable")
    for key in ("agent_id", "user_id"):
        if not re.fullmatch(r"[A-Za-z0-9_.:-]{1,100}", value.get(key, "")):
            raise ValueError("AgntID identities must come from trusted configuration")
    mapping = value.get("tool_map", {})
    if not isinstance(mapping, dict) or any(not isinstance(v, str) or not re.fullmatch(
            r"[A-Za-z0-9_.:-]{1,180}", v) for v in mapping.values()):
        raise ValueError("Invalid explicit runtime tool mapping")
    if not isinstance(value.get("require_intent", True), bool):
        raise ValueError("require_intent must be a boolean")
    if value.get("strategy", "per_tool") not in ("per_tool", "workflow"):
        raise ValueError("Unknown explicit protected execution strategy")
    return value


def runtime_headers(profile):
    name = profile.get("token_environment")
    if not name:
        return {}
    token = os.environ.get(name)
    if not token or "\r" in token or "\n" in token:
        raise RuntimeUnavailable("Configured runtime credential is unavailable")
    return {"Authorization": "Bearer " + token}


def payload_of(response):
    value = getattr(response, "structuredContent", None)
    if isinstance(value, dict):
        return value
    for block in getattr(response, "content", []):
        if getattr(block, "type", "") == "text":
            try:
                value = json.loads(block.text)
            except (ValueError, TypeError):
                if getattr(response, "isError", False) and block.text.startswith("Error executing tool "):
                    try:
                        value = json.loads(block.text.split(": ", 1)[1])
                    except (ValueError, IndexError):
                        continue
                else:
                    continue
            if isinstance(value, dict):
                return value
    raise RuntimeUnavailable("Runtime returned no valid object result")


def public_business(value):
    if isinstance(value, dict):
        return {key: public_business(item) for key, item in value.items() if not key.startswith("__agntid_")}
    if isinstance(value, list):
        return [public_business(item) for item in value]
    return value


def native_outcome(is_error, flow):
    """Classify observed native status without counting failures as denials."""
    if not isinstance(flow, dict):
        return "ERROR"
    raw_steps = flow.get("steps", [])
    steps = [step for step in raw_steps if isinstance(step, dict)] if isinstance(raw_steps, list) else []
    verdicts = [step["details"].get("verdict") for step in steps if isinstance(step.get("details"), dict)]
    if any(value in ("review", "review_required", "hitl") for value in verdicts):
        return "REVIEW_REQUIRED"
    if flow.get("final_outcome") == "denied":
        return "DENY"
    if not is_error and flow.get("final_outcome") == "success":
        return "ALLOW"
    return "ERROR"


class TaskRuntimeSession:
    def __init__(self, session, profile, prompt):
        self.session = session
        self.profile = validate_profile(profile)
        self.prompt = prompt
        self.task_id = str(uuid.uuid4())
        self.visible = set()
        self.schemas = {}
        self.shortlist = set()
        self.last_observation = None
        self.opened = False
        self.closed = False
        self.preparation_started = False
        self._lifecycle_lock = asyncio.Lock()
        self.intent = None

    async def prepare(self):
        if self.closed or self.preparation_started:
            raise RuntimeUnavailable("TASK_PREPARATION_SINGLE_USE")
        self.preparation_started = True
        async with self._lifecycle_lock:
            await self._prepare()

    async def _prepare(self):
        if self.closed:
            raise RuntimeUnavailable("TASK_PREPARATION_CANCELED")
        listing = await self.session.list_tools()
        if self.closed:
            raise RuntimeUnavailable("TASK_PREPARATION_CANCELED")
        self.visible = {tool.name for tool in listing.tools}
        self.schemas = {tool.name: tool.inputSchema for tool in listing.tools}
        if self.profile.get("strategy") == "workflow":
            mapping = self.profile.get("tool_map", {})
            required = {mapping[name] for name in ("recover_incident", "get_recovery_checkpoint") if name in mapping} or {
                "recover_incident", "get_recovery_checkpoint"}
            if not required <= self.visible:
                raise RuntimeUnavailable("AGNTID_WORKFLOW_CATALOG_UNAVAILABLE: review classifications and applied scope")
        # An interrupted response may still have created a native task. The
        # owner must attempt closure even when opening was not acknowledged.
        self.opened = True
        result = await self.session.call_tool("agntid_task_open", {
            "task_id": self.task_id, "agent_id": self.profile["agent_id"],
            "user_id": self.profile["user_id"], "prompt": self.prompt,
        })
        if self.closed:
            raise RuntimeUnavailable("TASK_PREPARATION_CANCELED")
        if result.isError:
            raise RuntimeUnavailable("AgntID task opening failed")
        value = payload_of(result)
        if "ok" not in value and isinstance(value.get("result"), dict):
            value = value["result"]
        if value.get("ok") is not True:
            raise RuntimeUnavailable("AgntID did not acknowledge task opening")
        intent = value.get("intent", {})
        snapshot = intent.get("snapshot")
        if self.profile.get("require_intent", True):
            if intent.get("prepared") is not True or not isinstance(snapshot, dict):
                raise RuntimeUnavailable("AgntID intent preparation is unavailable; no broader fallback")
            if snapshot.get("task_id") != self.task_id:
                raise RuntimeUnavailable("Runtime intent snapshot is not bound to this task")
            names = snapshot.get("relevant_tool_names") or snapshot.get("relevant_tool_ids") or []
            if not isinstance(names, list) or any(not isinstance(name, str) for name in names):
                raise RuntimeUnavailable("Invalid runtime intent shortlist")
            self.shortlist = self.visible.intersection(names)
            self.intent = {key: snapshot.get(key) for key in ("id", "engine_id", "engine_version")}
        else:
            self.shortlist = self.visible

    async def close(self):
        self.closed = True
        self.shortlist = set()
        async with self._lifecycle_lock:
            opened, self.opened = self.opened, False
            if opened:
                result = await self.session.call_tool("agntid_task_close", {"task_id": self.task_id})
                if result.isError:
                    raise RuntimeUnavailable("AgntID task close was not acknowledged")
                try:
                    value = payload_of(result)
                except RuntimeUnavailable:
                    raise RuntimeUnavailable("AgntID task close was not acknowledged") from None
                if "ok" not in value and isinstance(value.get("result"), dict):
                    value = value["result"]
                if value.get("ok") is not True:
                    raise RuntimeUnavailable("AgntID task close was not acknowledged")

    def failure(self, reason, outcome, observation):
        self.last_observation = observation
        value = {"ok": False, "reason": reason, "outcome": outcome,
                 "policy_source": observation["source"].upper()}
        return mt.CallToolResult(content=[mt.TextContent(type="text", text=json.dumps(value))],
                                 structuredContent=value, isError=True)

    async def call_tool(self, name, arguments):
        actual = self.profile.get("tool_map", {}).get(name, name)
        observation = {"task_id": self.task_id, "tool": actual, "source": "runtime_client_observed",
                       "vendor_audit": "NOT_IMPORTED", "intent_snapshot": self.intent}
        if self.closed or not self.opened or (self.profile.get("require_intent", True) and self.intent is None):
            observation.update(source="client_lifecycle_guard", outcome="CLIENT_SCOPE_REFUSAL")
            return self.failure("TASK_HANDLE_CLOSED" if self.closed else "TASK_NOT_PREPARED", "DENY", observation)
        if actual not in self.shortlist:
            observation["source"] = "client_scope_gate"
            observation["outcome"] = "CLIENT_SHORTLIST_REFUSAL"
            return self.failure("RUNTIME_SHORTLIST_EXCLUDES_TOOL", "DENY", observation)
        schema = self.schemas.get(actual, {})
        properties = schema.get("properties") if isinstance(schema, dict) else None
        if not isinstance(arguments, dict):
            observation["source"] = "client_input_validation"
            observation["outcome"] = "INVALID_PROPOSAL"
            return self.failure("TOOL_ARGUMENTS_MUST_BE_OBJECT", "ERROR", observation)
        business_arguments = {key: value for key, value in arguments.items() if key != "agntid_task_id"}
        if (not isinstance(properties, dict) or set(business_arguments) - set(properties)
                or any(key.startswith("agntid_") for key in business_arguments)):
            observation["source"] = "client_input_validation"
            observation["outcome"] = "INVALID_PROPOSAL"
            return self.failure("UNEXPECTED_TOOL_ARGUMENT_OR_CONTEXT", "ERROR", observation)
        context = {"agntid_task_id": self.task_id}
        delegation_id = getattr(self, "_delegation_id", None)
        if delegation_id is not None:
            context["agntid_delegation_id"] = delegation_id
            observation["delegation_id"] = delegation_id
            observation["delegation_binding"] = "OPEN_ACK_AND_SENT_CONTEXT;FLOW_BINDS_ROOT_TASK"
        response = await self.session.call_tool(actual, dict(arguments) | context)
        try:
            value = payload_of(response)
        except RuntimeUnavailable:
            observation["outcome"] = "RUNTIME_ERROR_WITHOUT_STRUCTURED_FLOW"
            return self.failure("RUNTIME_RESULT_NOT_STRUCTURED", "ERROR", observation)
        flow = value.get("__agntid_execution_flow")
        workflow = self.profile.get("strategy") == "workflow"
        if workflow and not isinstance(flow, dict):
            return self.failure("RUNTIME_ENFORCEMENT_EVIDENCE_MISSING", "ERROR", observation)
        if isinstance(flow, dict):
            observation["execution_flow"] = flow
            if native_outcome(response.isError, flow) == "REVIEW_REQUIRED":
                observation["outcome"] = "REVIEW_REQUIRED"
                return self.failure("AGNTID_REVIEW_REQUIRED", "REVIEW_REQUIRED", observation)
            if response.isError or flow.get("final_outcome") != "success":
                outcome = native_outcome(response.isError, flow)
                observation["outcome"] = outcome
                code = flow.get("error_code", "")
                reason = code if isinstance(code, str) and re.fullmatch(r"[A-Za-z0-9_.:-]{1,120}", code) else "AGNTID_EXECUTION_NOT_SUCCESSFUL"
                return self.failure(reason, outcome, observation)
            steps = flow.get("steps")
            if (not isinstance(steps, list) or any(not isinstance(step, dict)
                    or not isinstance(step.get("step"), str) for step in steps)):
                return self.failure("RUNTIME_ENFORCEMENT_EVIDENCE_MISSING", "ERROR", observation)
            stages = {step["step"]: step for step in steps}
            if len(stages) != len(steps):
                return self.failure("RUNTIME_DUPLICATE_ENFORCEMENT_STAGE", "ERROR", observation)
            intent_step = stages.get("intent_parsing", {})
            policy_step = stages.get("policy_evaluation", {})
            if (not isinstance(policy_step.get("details"), dict)
                    or not isinstance(intent_step.get("details", {}), dict)
                    or policy_step["details"].get("allowed") is not True
                    or (self.profile.get("require_intent", True) and
                        intent_step.get("details", {}).get("verdict") != "allow")):
                return self.failure("RUNTIME_ENFORCEMENT_EVIDENCE_MISSING", "ERROR", observation)
            if workflow:
                if flow.get("session_id") != self.task_id or flow.get("original_tool_name") != name:
                    return self.failure("RUNTIME_FLOW_BINDING_MISMATCH", "ERROR", observation)
                if (flow.get("status") != "success" or flow.get("terminal_stage") != "upstream"
                        or policy_step.get("status") != "passed"
                        or (self.profile.get("require_intent", True) and intent_step.get("status") != "passed")
                        or stages.get("tool_execution", {}).get("status") != "success"):
                    return self.failure("RUNTIME_EXECUTION_NOT_CONFIRMED", "ERROR", observation)
                observation["outcome"] = "WORKFLOW_EXECUTED_READBACK_REQUIRED"
                self.last_observation = observation
                business = {"ok": True, "result": {"verification": "TRUSTED_READBACK_REQUIRED"},
                            "outcome": "ALLOW"}
                return mt.CallToolResult(content=[mt.TextContent(type="text", text=json.dumps(business))],
                                         structuredContent=business, isError=False)
        policy = value.get("__agntid_policy_decision")
        if isinstance(policy, dict):
            observation["policy"] = {key: policy[key] for key in (
                "allowed", "policy_name", "correlation_id") if key in policy}
            validation = policy.get("intent_validation")
            verdict = validation.get("verdict") if isinstance(validation, dict) else None
            if verdict in ("review", "review_required", "hitl"):
                observation["outcome"] = "REVIEW_REQUIRED"
                return self.failure("AGNTID_REVIEW_REQUIRED", "REVIEW_REQUIRED", observation)
            if policy.get("allowed") is False or verdict == "deny":
                observation["outcome"] = "DENY"
                return self.failure("AGNTID_POLICY_DENIED", "DENY", observation)
        if response.isError or value.get("__agntid_error"):
            observation["outcome"] = "ERROR"
            return self.failure("RUNTIME_TOOL_ERROR", "ERROR", observation)
        business = value.get("__agntid_result", value)
        if isinstance(business, dict) and isinstance(business.get("structuredContent"), dict):
            if business.get("isError"):
                return self.failure("UPSTREAM_TOOL_ERROR", "ERROR", observation)
            business = business["structuredContent"]
        if not isinstance(business, dict) or not isinstance(business.get("ok"), bool):
            observation["outcome"] = "INVALID_UPSTREAM_RESULT"
            return self.failure("INVALID_UPSTREAM_RESULT", "ERROR", observation)
        business = public_business(business)
        observation["outcome"] = "FORWARDED_RESULT"
        self.last_observation = observation
        return mt.CallToolResult(content=[mt.TextContent(type="text", text=json.dumps(business))],
                                 structuredContent=business, isError=not business["ok"])
