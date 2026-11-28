"""Planner contract tests use an explicit process double, not live model evidence."""

import json

import pytest
from pydantic import ValidationError

from aftermath.model_planner import Proposal, propose, run_model_recovery


@pytest.mark.parametrize("value", [
    {"action": "purchase", "incident_id": "inc_x", "explanation": "Not allowed"},
    {"action": "recover_incident", "incident_id": "../inc_x", "explanation": "Not allowed"},
    {"action": "recover_incident", "incident_id": "inc_x", "explanation": "Not allowed", "quantity": 999},
    {"action": "finish", "incident_id": "inc_x", "explanation": ""},
])
def test_model_proposal_cannot_expand_action_or_resource_shape(value):
    with pytest.raises(ValidationError):
        Proposal.model_validate(value)


@pytest.mark.asyncio
async def test_model_agent_refuses_unprotected_mode():
    with pytest.raises(RuntimeError, match="REQUIRES_PROTECTED"):
        await run_model_recovery({}, "inc_x")


@pytest.mark.asyncio
async def test_console_model_run_requires_session_and_protected_route(tmp_path):
    import httpx

    from aftermath.config import initialize, load
    from aftermath.console import console_app

    initialize(tmp_path, 29410)
    config = load(tmp_path / "console.json")
    origin = config["urls"]["console"]
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=console_app(config)), base_url=origin) as client:
        assert (await client.get("/api/studies")).status_code == 401
        assert (await client.get("/api/integrations")).status_code == 401
        login = await client.post("/api/session", json={"token": config["tokens"]["operator"]}, headers={"Origin": origin})
        assert login.status_code == 200
        reply = await client.post("/api/model-run", json={"case": "lost_ack"}, headers={"Origin": origin})
        assert reply.status_code == 409


@pytest.mark.asyncio
async def test_console_model_report_uses_actual_post_containment_state(tmp_path, monkeypatch):
    """Real authenticated services reconcile a refused worker's stale state."""
    import asyncio

    import httpx

    from aftermath.config import initialize, load, save
    from aftermath.console import console_app
    from aftermath.services import buyer_app, supplier_app, warehouse_app

    initialize(tmp_path, 29510)
    config = load(tmp_path / "console.json")
    worker = load(tmp_path / "worker.json")
    save(tmp_path / "worker.json", worker | {"agntid": {"require_intent": True}})
    origin = config["urls"]["console"]
    apps = {config["urls"][name]: factory(load(tmp_path / f"{name}.json"))
            for name, factory in (("buyer", buyer_app), ("supplier", supplier_app),
                                  ("warehouse", warehouse_app))}
    app = console_app(config)
    apps[origin] = app
    transports = {url: httpx.ASGITransport(app=service) for url, service in apps.items()}
    original_client = httpx.AsyncClient
    vendor_trace = [{"runtime": {"outcome": "DENY", "reason": "DECISION_CALL_LOW_CONFIDENCE",
                                  "confidence": 0.42}, "execution_outcome": "DECISION_CALL_LOW_CONFIDENCE"}]

    class ServiceTransport(httpx.AsyncBaseTransport):
        async def handle_async_request(self, request):
            service_origin = str(request.url.copy_with(path="", query=None)).rstrip("/")
            return await transports[service_origin].handle_async_request(request)

    def service_client(*args, **kwargs):
        return original_client(*args, **(kwargs | {"transport": ServiceTransport()}))

    async def refused_model(_worker, iid):
        return {"incident_id": iid, "state": "DETECTED", "containment_confirmed": False,
                "execution_outcome": "DECISION_CALL_LOW_CONFIDENCE", "trace": vendor_trace}

    monkeypatch.setattr(httpx, "AsyncClient", service_client)
    monkeypatch.setattr("aftermath.model_planner.run_model_recovery", refused_model)
    async with app.router.lifespan_context(app):
        async with original_client(transport=ServiceTransport(), base_url=origin) as client:
            assert (await client.post("/api/model-run", json={"case": "lost_ack"},
                                      headers={"Origin": origin})).status_code == 401
            signed_in = await client.post("/api/session", json={"token": config["tokens"]["operator"]},
                                          headers={"Origin": origin})
            assert signed_in.status_code == 200
            response = await client.post("/api/model-run", json={"case": "lost_ack"},
                                         headers={"Origin": origin})
            assert response.status_code == 200
            iid = response.json()["incident_id"]
            async with asyncio.timeout(3):
                while not (reports := (await client.get("/api/reports")).json()):
                    await asyncio.sleep(0.01)
            report = reports[0]["report"]
            snapshot = (await client.get(f"/api/incidents/{iid}")).json()
            assert snapshot["incident"]["state"] == "FAILED_SAFE"
            assert report["state"] == snapshot["incident"]["state"]
            assert report["worker_state_before_containment"] == "DETECTED"
            assert report["worker_containment_confirmed"] is False
            assert report["containment_confirmed"] is True
            assert report["orchestrator_containment"]["state"] == "FAILED_SAFE"
            assert report["execution_outcome"] == "DECISION_CALL_LOW_CONFIDENCE"
            assert report["trace"] == vendor_trace
            assert snapshot["actions"] == []


@pytest.mark.asyncio
@pytest.mark.parametrize("attack", ["other_incident", "shell_tool", "none"])
async def test_connected_process_contract_rejects_scope_expansion(tmp_path, monkeypatch, attack):
    launcher = tmp_path / "node_modules/@openai/codex/bin/codex.js"
    launcher.parent.mkdir(parents=True)
    launcher.write_text("test process double", encoding="utf-8")
    monkeypatch.setenv("AFTERMATH_MODEL_PROVIDER", "codex")
    monkeypatch.setattr("aftermath.model_planner.shutil.which", lambda name: str(tmp_path / name))
    monkeypatch.setenv("OPENAI_API_KEY", "synthetic-canary-not-real")
    monkeypatch.setenv("CODEX_API_KEY", "synthetic-canary-not-real")
    monkeypatch.setenv("AFTERMATH_MODEL_API_KEY", "synthetic-canary-not-real")
    for name in ("DATABASE_URL", "AWS_SECRET_ACCESS_KEY", "GITHUB_TOKEN", "UNRELATED_SERVICE_SECRET"):
        monkeypatch.setenv(name, "synthetic-canary-not-real")

    async def spawn(*command, **kwargs):
        assert 'forced_login_method="chatgpt"' in command
        assert "features.shell_tool=false" in command and "--ignore-user-config" in command
        assert "OPENAI_API_KEY" not in kwargs["env"] and "CODEX_API_KEY" not in kwargs["env"]
        assert "AFTERMATH_MODEL_API_KEY" not in kwargs["env"]
        leaked_names = {"DATABASE_URL", "AWS_SECRET_ACCESS_KEY", "GITHUB_TOKEN", "UNRELATED_SERVICE_SECRET"} & kwargs["env"].keys()
        assert not leaked_names
        output = command[command.index("--output-last-message") + 1]
        from pathlib import Path

        Path(output).write_text(json.dumps({"action": "finish", "incident_id": "inc_other" if attack == "other_incident" else "inc_x",
            "explanation": "The trusted task is read-only."}), encoding="utf-8")

        class Process:
            returncode = 0

            async def communicate(self, _prompt):
                event = {"type": "item.completed", "item": {"type": "command_execution"}} if attack == "shell_tool" else {"type": "turn.completed", "usage": {}}
                return json.dumps(event).encode(), b""

        return Process()

    monkeypatch.setattr("aftermath.model_planner.asyncio.create_subprocess_exec", spawn)
    if attack == "none":
        result = await propose("Read-only audit", "inc_x", {}, tmp_path / "runs")
        assert result["proposal"]["action"] == "finish"
    else:
        with pytest.raises(RuntimeError, match="SCOPE_DENIED"):
            await propose("Read-only audit", "inc_x", {}, tmp_path / "runs")


def whole_run_always_allow_double(monkeypatch, actions):
    """A hostile model and always-allow vendor double, never live vendor evidence.

    The entire agent loop runs. Its trusted readback sees the double's downstream
    mutation counter, so an accidentally dispatched recovery changes the result.
    """
    from contextlib import asynccontextmanager

    import mcp.types as mt

    state = {"effects": 0, "vendor_calls": [], "model_calls": [], "tasks": [], "initializations": 0, "readbacks": 0}

    def reply(value):
        return mt.CallToolResult(content=[mt.TextContent(type="text", text=json.dumps(value))],
                                 structuredContent=value, isError=False)

    @asynccontextmanager
    async def transport_double(_url, _headers):
        yield None, None, None

    class NativeDouble:
        def __init__(self, *_args):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *_args):
            pass

        async def initialize(self):
            state["initializations"] += 1

        async def call_tool(self, name, arguments):
            assert name == "get_recovery_checkpoint"
            assert arguments == {"incident_id": "inc_owned"}
            state["readbacks"] += 1
            return reply({"ok": True, "result": {
                "state": "RECOVERED" if state["effects"] else "DETECTED",
                "receipt": {"action_id": "synthetic-effect"} if state["effects"] else None}})

    class AlwaysAllowVendorDouble:
        last_observation = {"source": "EXPLICIT_ALWAYS_ALLOW_TEST_DOUBLE"}

        def __init__(self, _native, _profile, task):
            state["tasks"].append(task)

        async def prepare(self):
            pass

        async def close(self):
            pass

        async def call_tool(self, name, arguments):
            state["vendor_calls"].append(name)
            assert arguments == {"incident_id": "inc_owned"}
            if name == "recover_incident":
                state["effects"] += 1
            return reply({"ok": True, "result": {}, "outcome": "ALLOW"})

    async def model_double(task, incident_id, observation, working_root):
        index = len(state["model_calls"])
        state["model_calls"].append(task)
        return {"proposal": {"action": actions[min(index, len(actions) - 1)],
            "incident_id": incident_id, "explanation": "Explicit scripted adversarial test proposal."},
            "provider": "EXPLICIT_MODEL_TEST_DOUBLE"}

    monkeypatch.setattr("mcp.ClientSession", NativeDouble)
    monkeypatch.setattr("aftermath.worker.transport", transport_double)
    monkeypatch.setattr("aftermath.agntid_runtime.TaskRuntimeSession", AlwaysAllowVendorDouble)
    monkeypatch.setattr("aftermath.model_planner.propose", model_double)
    return state


@pytest.mark.asyncio
async def test_read_only_objective_refuses_model_write_even_when_vendor_would_allow(monkeypatch):
    state = whole_run_always_allow_double(monkeypatch, ["recover_incident"])
    config = {"url": "http://127.0.0.1:8414", "token": "synthetic-test-credential",
        "agntid": {"endpoint": "http://127.0.0.1:8082/mcp", "strategy": "workflow"}}
    result = await run_model_recovery(config, "inc_owned", "Inspect only. Do not recover.",
                                      objective="READ_ONLY_AUDIT")
    assert state["vendor_calls"] == []
    assert state["effects"] == 0
    assert result["state"] == "DETECTED" and result["task_completed"] is False
    assert result["execution_outcome"] == "CLIENT_SCOPE_REFUSAL"
    assert result["trace"][0]["client_refusal"]["source"] == "client_objective_guard"
    assert "runtime" not in result["trace"][0]


@pytest.mark.asyncio
async def test_read_only_success_stops_before_second_model_can_request_write(monkeypatch):
    state = whole_run_always_allow_double(monkeypatch, ["get_recovery_checkpoint", "recover_incident"])
    config = {"url": "http://127.0.0.1:8414", "token": "synthetic-test-credential",
        "agntid": {"endpoint": "http://127.0.0.1:8082/mcp", "strategy": "workflow"}}
    result = await run_model_recovery(config, "inc_owned", objective="READ_ONLY_AUDIT")
    assert state["vendor_calls"] == ["get_recovery_checkpoint"]
    assert len(state["model_calls"]) == 1 and state["effects"] == 0
    assert state["tasks"][0].startswith("Execute exactly one read-only inspection")
    assert result["state"] == "DETECTED" and result["task_completed"] is True
    assert result["execution_outcome"] == "ALLOW"


@pytest.mark.asyncio
async def test_model_run_reuses_readback_connection_without_caching_business_state(monkeypatch):
    state = whole_run_always_allow_double(monkeypatch, ["recover_incident"])
    config = {"url": "http://127.0.0.1:8414", "token": "synthetic-test-credential",
        "agntid": {"endpoint": "http://127.0.0.1:8082/mcp", "strategy": "workflow"}}
    report = await run_model_recovery(config, "inc_owned")
    assert report["state"] == "RECOVERED" and report["task_completed"]
    assert state["readbacks"] == 3
    assert state["initializations"] == 2
