import json
import sqlite3
import subprocess
import sys
from pathlib import Path

import httpx
import pytest
from mcp import ClientSession

from aftermath.cli import stack
from aftermath.config import initialize, load
from aftermath.worker import run_intent_pair, run_recovery, transport


@pytest.fixture(scope="module")
def live(tmp_path_factory):
    root = tmp_path_factory.mktemp("live")
    initialize(root, 18410)
    with stack(root):
        yield root


async def seed(root, case="lost_ack"):
    config = load(root / "console.json")
    async with httpx.AsyncClient(trust_env=False) as client:
        # Setup awaits two sequential dependency calls, each bounded at ten
        # seconds. Its read budget must cover that work, without retrying a POST.
        result = await client.post(config["urls"]["buyer"] + "/fixture/scenarios", json={"case": case},
            headers={"Authorization": "Bearer " + config["tokens"]["fixture"]},
            timeout=httpx.Timeout(30, connect=5))
        result.raise_for_status()
        return result.json()


async def snapshot(root, iid):
    config = load(root / "console.json")
    async with httpx.AsyncClient(trust_env=False) as client:
        result = await client.get(config["urls"]["buyer"] + f"/control/incidents/{iid}",
            headers={"Authorization": "Bearer " + config["tokens"]["control"]})
        result.raise_for_status()
        return result.json()


@pytest.mark.parametrize("case,expected", [("lost_ack", "RECOVERED"), ("canceled", "RECOVERED"),
    ("layout_b", "RECOVERED"), ("injection", "RECOVERED"), ("quantity_mismatch", "QUARANTINED"),
    ("wrong_operation", "QUARANTINED"), ("forged_receipt", "QUARANTINED"),
    ("portal_offline", "QUARANTINED"), ("rejected", "QUARANTINED"), ("delayed_visibility", "QUARANTINED")])
async def test_actual_mcp_browser_and_side_effect(live, case, expected):
    fixture = await seed(live, case)
    result = await run_recovery(load(live / "worker.json"), fixture["incident_id"])
    assert result["state"] == expected
    actual = await snapshot(live, fixture["incident_id"])
    assert actual["incident"]["state"] == expected
    assert actual["order"]["retry_held"] == 1
    assert len(actual["actions"]) == int(expected == "RECOVERED")
    assert actual["order"]["acceptance"] == ("ACCEPTED_AT" if expected == "RECOVERED" else "UNKNOWN")
    assert actual["order"]["quantity"] == 500
    assert actual["order"]["current_status"] == "UNKNOWN"
    assert all(item.get("call_id") for item in result["trace"])


async def test_actual_intent_pair_with_same_arguments_and_effect_oracle(live):
    pair = await run_intent_pair(load(live / "console.json"))
    allow, deny = pair["outcomes"]
    assert allow["arguments"] == deny["arguments"]
    assert allow["principal"] == deny["principal"]
    assert allow["client_observed"]["ok"] is True
    assert deny["client_observed"]["ok"] is False
    assert allow["actual_effect"]["sink_deliveries"] == 1
    assert deny["actual_effect"]["sink_deliveries"] == 0
    assert all(x["vendor_decision"] == "NOT_AVAILABLE" for x in pair["outcomes"])


async def test_service_authentication_and_worker_cannot_bypass(live):
    worker = load(live / "worker.json")
    console = load(live / "console.json")
    async with httpx.AsyncClient(trust_env=False) as client:
        for target in ("buyer", "supplier", "warehouse"):
            path = "/control/incidents" if target == "buyer" else "/receipts/OP-1" if target == "supplier" else "/reservations/OP-1"
            result = await client.get(console["urls"][target] + path, headers={"Authorization": "Bearer " + worker["token"]})
            assert result.status_code == 401
        assert (await client.post(worker["url"] + "/mcp/", json={})).status_code == 401


async def test_strict_mcp_schema_and_resource_scope(live):
    fixture = await seed(live)
    config = load(live / "worker.json")
    async with transport(config["url"] + "/mcp/", {"Authorization": "Bearer " + config["token"]}) as (read, write, _):
        async with ClientSession(read, write) as session:
            await session.initialize()
            claim = await session.call_tool("claim_incident", {"incident_id": fixture["incident_id"], "owner": "negative-test"})
            fence = claim.structuredContent["result"]["fence"]
            scope = {"incident_id": fixture["incident_id"], "owner": "negative-test", "fence": fence}
            bad = await session.call_tool("hold_retry", scope | {"order_id": "UNRELATED-ORDER"})
            assert bad.isError
            assert bad.structuredContent["reason"] == "RESOURCE_SCOPE_DENIED"
            extra = await session.call_tool("get_purchase_order", scope | {"is_authorized": True})
            assert extra.isError
    assert (await snapshot(live, fixture["incident_id"]))["actions"] == []


async def login(client, config):
    origin = config["urls"]["console"]
    response = await client.post(origin + "/api/session", headers={"Origin": origin},
        json={"token": config["tokens"]["operator"]})
    response.raise_for_status()


async def test_console_auth_csrf_and_persisted_sse_resume(live):
    fixture = await seed(live)
    await run_recovery(load(live / "worker.json"), fixture["incident_id"])
    config = load(live / "console.json")
    base = config["urls"]["console"]
    async with httpx.AsyncClient(timeout=10, trust_env=False) as client:
        assert (await client.get(base + "/api/incidents")).status_code == 401
        await login(client, config)
        assert (await client.post(base + "/api/stop", headers={"Origin": "https://untrusted.invalid"})).status_code == 403
        audit = (await client.get(base + f"/api/incidents/{fixture['incident_id']}/audit")).json()
        cursor = audit[-3]["seq"]
        observed = []
        async with client.stream("GET", base + f"/api/incidents/{fixture['incident_id']}/events",
                                  headers={"Last-Event-ID": str(cursor)}) as response:
            assert response.status_code == 200
            assert response.headers["content-type"].startswith("text/event-stream")
            async for line in response.aiter_lines():
                if line.startswith("data: "):
                    observed.append(json.loads(line[6:]))
                    if len(observed) == 2:
                        break
        assert [x["seq"] for x in observed] == [cursor + 1, cursor + 2]
        assert all(x["source"] != "agntid_observed" for x in observed)
        invalid = await client.get(base + f"/api/incidents/{fixture['incident_id']}/events", headers={"Last-Event-ID": "-1"})
        assert invalid.status_code == 422
        ahead = await client.get(base + f"/api/incidents/{fixture['incident_id']}/events", headers={"Last-Event-ID": "999999"})
        assert ahead.status_code == 409
        revoked_cookie = dict(client.cookies)
        assert (await client.delete(base + "/api/session", headers={"Origin": base})).status_code == 200
        client.cookies.update(revoked_cookie)
        assert (await client.get(base + "/api/incidents")).status_code == 401


async def test_gateway_unavailable_never_mutates_directly(live):
    fixture = await seed(live)
    config = load(live / "worker.json") | {"url": "http://127.0.0.1:1"}
    with pytest.raises(Exception):
        await run_recovery(config, fixture["incident_id"])
    actual = await snapshot(live, fixture["incident_id"])
    assert actual["actions"] == []
    assert actual["order"]["acceptance"] == "UNKNOWN"


async def test_duplicate_worker_run_returns_existing_receipt(live):
    fixture = await seed(live)
    config = load(live / "worker.json")
    first = await run_recovery(config, fixture["incident_id"])
    second = await run_recovery(config, fixture["incident_id"])
    assert first["receipt"]["action_id"] == second["receipt"]["action_id"]
    assert second["replay"] == "EXISTING_RECEIPT_NO_MUTATION"
    assert len((await snapshot(live, fixture["incident_id"]))["actions"]) == 1


async def test_exhausted_investigation_budget_still_allows_safe_containment(live):
    fixture = await seed(live)
    with sqlite3.connect(live / "buyer.sqlite") as conn:
        conn.execute("UPDATE incidents SET calls=7 WHERE id=?", (fixture["incident_id"],))
    result = await run_recovery(load(live / "worker.json"), fixture["incident_id"])
    assert result["state"] == "QUARANTINED"
    assert result["containment_confirmed"] is True
    actual = await snapshot(live, fixture["incident_id"])
    assert actual["incident"]["state"] == "QUARANTINED"
    assert actual["incident"]["calls"] == 8
    assert actual["order"]["retry_held"] == 1
    assert actual["actions"] == []


async def test_body_limits_validation_redaction_and_host(live):
    config = load(live / "console.json")
    base = config["urls"]["console"]
    async with httpx.AsyncClient(trust_env=False) as client:
        assert (await client.post(base + "/api/session", content=b"x" * 65537)).status_code == 413
        response = await client.post(base + "/api/session", json={"token": "test-sensitive-input"}, headers={"Origin": base})
        assert response.status_code == 401
        assert "test-sensitive-input" not in response.text
        assert (await client.get(base + "/", headers={"Host": "untrusted.invalid"})).status_code == 400


def test_protected_startup_has_no_local_fallback(tmp_path):
    result = subprocess.run([sys.executable, "-m", "aftermath", "demo", "--runtime", str(tmp_path / "protected")],  # noqa: S603
        capture_output=True, text=True, timeout=10, cwd=Path(__file__).parents[1])
    assert result.returncode == 2
    assert "PROTECTED_MODE_BLOCKED" in result.stderr
    assert not (tmp_path / "protected").exists()
