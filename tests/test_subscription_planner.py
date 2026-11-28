"""Planner contract tests use an explicit process double, not live model evidence."""

import json

import pytest
from pydantic import ValidationError

from aftermath.subscription_planner import Proposal, propose, run_model_recovery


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
async def test_subscription_agent_refuses_unprotected_mode():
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
@pytest.mark.parametrize("attack", ["other_incident", "shell_tool", "none"])
async def test_process_contract_requires_subscription_and_rejects_scope_expansion(tmp_path, monkeypatch, attack):
    launcher = tmp_path / "node_modules/@openai/codex/bin/codex.js"
    launcher.parent.mkdir(parents=True)
    launcher.write_text("test process double", encoding="utf-8")
    monkeypatch.setattr("aftermath.subscription_planner.shutil.which", lambda name: str(tmp_path / name))
    monkeypatch.setenv("OPENAI_API_KEY", "synthetic-canary-not-real")
    monkeypatch.setenv("CODEX_API_KEY", "synthetic-canary-not-real")

    async def spawn(*command, **kwargs):
        assert 'forced_login_method="chatgpt"' in command
        assert "features.shell_tool=false" in command and "--ignore-user-config" in command
        assert "OPENAI_API_KEY" not in kwargs["env"] and "CODEX_API_KEY" not in kwargs["env"]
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

    monkeypatch.setattr("aftermath.subscription_planner.asyncio.create_subprocess_exec", spawn)
    if attack == "none":
        result = await propose("Read-only audit", "inc_x", {}, tmp_path / "runs")
        assert result["proposal"]["action"] == "finish"
    else:
        with pytest.raises(RuntimeError, match="SCOPE_DENIED"):
            await propose("Read-only audit", "inc_x", {}, tmp_path / "runs")
