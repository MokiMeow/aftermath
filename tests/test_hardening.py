import asyncio
import concurrent.futures
import json
import sqlite3
import threading

import httpx
import pytest

from aftermath.buyer import Denied
from aftermath.config import initialize, load
from aftermath.console import console_app
from aftermath.store import Store


def test_distinct_permits_for_one_operation_still_commit_once(permitted):
    p = permitted
    second = "permit-distinct-second"
    with p["store"].tx() as conn:
        conn.execute("INSERT INTO permits SELECT ?,incident_id,evidence_id,evidence_hash,order_version,epoch,"
                     "fence,revision,expires_at,NULL,NULL FROM permits WHERE id=?", (second, p["permit"]))
    barrier = threading.Barrier(2)

    def attempt(permit):
        barrier.wait(timeout=5)
        try:
            return p["buyer"].repair(p["iid"], p["owner"], p["fence"], permit)
        except Denied:
            return None

    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
        result = list(pool.map(attempt, [p["permit"], second]))
    assert sum(x is not None for x in result) == 1
    assert len(p["store"].read("SELECT * FROM actions")) == 1
    assert p["store"].read("SELECT COUNT(*) n FROM permits WHERE consumed_at IS NOT NULL")[0]["n"] == 1


def test_trusted_containment_holds_retry_even_if_agent_never_held_it(prepared):
    p = prepared
    with p["store"].tx() as conn:
        conn.execute("UPDATE orders SET retry_held=0")
        conn.execute("UPDATE mandates SET revoked=1")
    assert p["buyer"].quarantine(p["iid"], "TRUSTED_OPERATOR_CONTAINMENT")["state"] == "QUARANTINED"
    assert p["buyer"].retry_admit(p["iid"])["outcome"] == "BLOCKED"
    assert p["store"].read("SELECT * FROM actions") == []


def test_migration_preserves_v1_data_and_backfills_remote_uncertainty(tmp_path):
    path = tmp_path / "legacy.sqlite"
    from aftermath.store import MIGRATIONS

    with sqlite3.connect(path) as conn:
        conn.executescript(MIGRATIONS[0].read_text(encoding="utf-8"))
        conn.execute("INSERT INTO controls VALUES('atlas',0,1)")
        conn.execute("INSERT INTO orders(id,tenant,operation_id,sku,quantity,currency) VALUES('PO-OLD','atlas','OP-OLD','SKU',500,'INR')")
        conn.execute("INSERT INTO incidents(id,tenant,order_id,operation_id,state,created_at,mandate_id) "
                     "VALUES('inc-old','atlas','PO-OLD','OP-OLD','DETECTED',1.0,'mandate-old')")
        conn.execute("PRAGMA user_version=1")
    migrated = Store(path)
    assert migrated.read("PRAGMA user_version")[0]["user_version"] == 2
    assert migrated.read("SELECT quantity,acceptance FROM orders")[0] == {"quantity": 500, "acceptance": "UNKNOWN"}
    assert migrated.read("SELECT outcome FROM remote_dispatches")[0]["outcome"] == "UNKNOWN_REMOTE_OUTCOME"
    assert Store(path).read("SELECT COUNT(*) n FROM remote_dispatches")[0]["n"] == 1


def test_newer_database_is_not_silently_downgraded(tmp_path):
    path = tmp_path / "future.sqlite"
    with sqlite3.connect(path) as conn:
        conn.execute("PRAGMA user_version=999")
    with pytest.raises(RuntimeError, match="NEWER_THAN_APPLICATION"):
        Store(path)
    with sqlite3.connect(path) as conn:
        assert conn.execute("PRAGMA user_version").fetchone()[0] == 999


async def test_parallel_login_throttling_and_chunked_body_limit(tmp_path):
    initialize(tmp_path, 23410)
    cfg = load(tmp_path / "console.json")
    base = cfg["urls"]["console"]
    app = console_app(cfg)
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url=base) as client:
        responses = await asyncio.gather(*(client.post("/api/session", headers={"Origin": base},
            json={"token": "invalid-owned-fixture-credential"}) for _ in range(11)))
        assert sorted(x.status_code for x in responses) == [401] * 10 + [429]

        async def chunks():
            yield b"x" * 32000
            yield b"x" * 34000

        assert (await client.post("/api/session", content=chunks())).status_code == 413
        invalid_unicode = await client.post("/api/session", json={"token": "\u03bb" * 30}, headers={"Origin": base})
        assert invalid_unicode.status_code == 422
        assert "\u03bb" not in invalid_unicode.text


async def test_old_lab_profile_does_not_reuse_execution_identity_as_controller(tmp_path):
    initialize(tmp_path, 24410)
    cfg = load(tmp_path / "console.json")
    del cfg["tokens"]["lab_control"]
    base = cfg["urls"]["console"]
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=console_app(cfg)), base_url=base) as client:
        signed_in = await client.post("/api/session", json={"token": cfg["tokens"]["operator"]}, headers={"Origin": base})
        assert signed_in.status_code == 200
        result = await client.post("/api/lab", headers={"Origin": base})
        assert result.status_code == 409
        assert "fresh runtime" in result.json()["detail"]


@pytest.mark.parametrize("field,value", [("token", ""), ("token", "short"),
    ("url", "https://outside.example"), ("url", "http://127.0.0.1:8414/redirect"),
    ("url", "http://user@127.0.0.1:8414")])
def test_insecure_sandbox_configuration_is_rejected(tmp_path, field, value):
    initialize(tmp_path)
    cfg_path = tmp_path / "worker.json"
    cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
    cfg[field] = value
    cfg_path.write_text(json.dumps(cfg), encoding="utf-8", newline="")
    with pytest.raises(ValueError):
        load(cfg_path)
