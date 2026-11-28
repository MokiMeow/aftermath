"""Authenticated local operations console and persisted event streaming."""

import asyncio
import hashlib
import hmac
import json
import secrets
import sqlite3
import threading
import time
from contextlib import asynccontextmanager
from pathlib import Path

import httpx
from fastapi import HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import Field

from aftermath.config import load
from aftermath.security import Identifier, StrictModel
from aftermath.services import Fixture, base_app
from aftermath.store import identifier
from aftermath.worker import run_intent_pair, run_recovery

STATIC = Path(__file__).parent / "static"


class Login(StrictModel):
    token: str = Field(min_length=20, max_length=128, pattern=r"^[A-Za-z0-9_-]+$")


def console_app(config):
    app = base_app("console")
    tasks = set()

    def execution_status():
        profile = load(Path(config["worker_config"])).get("agntid")
        return {"mode": "AGNTID_ROUTE_CONFIGURED" if profile else "LOCAL_POLICY_NOT_AGNTID",
                "agntid": "CONFIGURED_NOT_PROVEN_BY_STATUS" if profile else "NOT_CONFIGURED",
                "intent_required": bool(profile and profile.get("require_intent", True)),
                "vendor_audit": "NOT_IMPORTED", "planner": "BOUNDED_DETERMINISTIC",
                "llm": "NOT_CONFIGURED", "tenant": "atlas", "database": "SQLITE_LOCAL_ATOMICITY",
                "external_effects": "OWNED_SYNTHETIC_ONLY"}
    worker_slot = asyncio.Semaphore(1)
    admission_slot = asyncio.Lock()
    login_lock = threading.Lock()
    login_attempts = []
    path = Path(config["root"]) / "console.sqlite"
    with sqlite3.connect(path) as conn:
        conn.executescript("CREATE TABLE IF NOT EXISTS sessions(id TEXT PRIMARY KEY,expires REAL);"
                           "CREATE TABLE IF NOT EXISTS reports(id TEXT PRIMARY KEY,kind TEXT,body TEXT,created REAL);")

    @asynccontextmanager
    async def lifespan(_app):
        yield
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)

    app.router.lifespan_context = lifespan

    def authenticated(request):
        token = request.cookies.get("aftermath_session", "")
        if not token or len(token) > 128:
            raise HTTPException(401, "SESSION_REQUIRED")
        hashed = hashlib.sha256(token.encode()).hexdigest()
        with sqlite3.connect(path) as conn:
            row = conn.execute("SELECT expires FROM sessions WHERE id=?", (hashed,)).fetchone()
        if not row or row[0] <= time.time():
            raise HTTPException(401, "SESSION_EXPIRED_OR_REVOKED")
        return hashed

    def origin_check(request):
        if request.headers.get("origin") != config["urls"]["console"]:
            raise HTTPException(403, "ORIGIN_DENIED")

    async def buyer(method, suffix, data=None, role="control"):
        async with httpx.AsyncClient(timeout=20, trust_env=False) as client:
            response = await client.request(method, config["urls"]["buyer"] + suffix, json=data,
                headers={"Authorization": "Bearer " + config["tokens"][role]})
            if response.status_code >= 400:
                raise HTTPException(response.status_code, "BUYER_REQUEST_REJECTED")
            return response.json()

    def persist_report(kind, report):
        report_id = identifier("report")
        with sqlite3.connect(path) as conn:
            conn.execute("INSERT INTO reports VALUES(?,?,?,?)", (report_id, kind, json.dumps(report), time.time()))
        return report | {"report_id": report_id}

    async def execute_admitted(iid, model=False):
        try:
            if model:
                from aftermath.subscription_planner import run_model_recovery

                result = await run_model_recovery(load(Path(config["worker_config"])), iid)
            else:
                result = await run_recovery(load(Path(config["worker_config"])), iid)
            if result.get("containment_confirmed") is False:
                contained = await buyer("POST", f"/control/incidents/{iid}/quarantine")
                result["worker_state_before_containment"] = result.get("state")
                result["worker_containment_confirmed"] = result["containment_confirmed"]
                result["state"] = contained["state"]
                result["containment_confirmed"] = True
                result["orchestrator_containment"] = contained
            persist_report("recovery", result | {"incident_id": iid})
        except Exception:
            try:
                contained = await buyer("POST", f"/control/incidents/{iid}/quarantine")
                state = contained["state"]
            except Exception:
                state = "CONTAINMENT_UNCONFIRMED"
            persist_report("recovery", {"incident_id": iid, "state": state, "reason": "WORKER_UNAVAILABLE",
                                        "mode": execution_status()["mode"]})

    async def execute(iid, model=False):
        async with worker_slot:
            await execute_admitted(iid, model=model)

    def start(iid, model=False):
        task = asyncio.create_task(execute(iid, model=model))
        tasks.add(task)
        task.add_done_callback(tasks.discard)

    @app.post("/api/session")
    def login(body: Login, request: Request):
        origin_check(request)
        with login_lock:
            now = time.monotonic()
            login_attempts[:] = [x for x in login_attempts if x > now - 60]
            if len(login_attempts) >= 10:
                raise HTTPException(429, "LOGIN_RATE_LIMIT")
            if not hmac.compare_digest(body.token, config["tokens"]["operator"]):
                login_attempts.append(now)
                raise HTTPException(401, "INVALID_OPERATOR_CREDENTIAL")
        token = secrets.token_urlsafe(32)
        with sqlite3.connect(path) as conn:
            conn.execute("DELETE FROM sessions WHERE expires<?", (time.time(),))
            conn.execute("INSERT INTO sessions VALUES(?,?)", (hashlib.sha256(token.encode()).hexdigest(), time.time() + 3600))
        response = JSONResponse({"authenticated": True, "tenant": "atlas"})
        response.set_cookie("aftermath_session", token, httponly=True, samesite="strict", max_age=3600,
                            secure=False, path="/")  # Loopback HTTP sandbox only, no public deployment mode.
        return response

    @app.delete("/api/session")
    def logout(request: Request):
        origin_check(request)
        hashed = authenticated(request)
        with sqlite3.connect(path) as conn:
            conn.execute("DELETE FROM sessions WHERE id=?", (hashed,))
        response = JSONResponse({"authenticated": False})
        response.delete_cookie("aftermath_session")
        return response

    @app.get("/api/status")
    def status(request: Request):
        authenticated(request)
        return execution_status()

    @app.get("/api/incidents")
    async def incidents(request: Request):
        authenticated(request)
        return await buyer("GET", "/control/incidents")

    @app.get("/api/incidents/{iid}")
    async def snapshot(iid: Identifier, request: Request):
        authenticated(request)
        return await buyer("GET", f"/control/incidents/{iid}")

    @app.post("/api/scenarios")
    async def scenario(body: Fixture, request: Request):
        origin_check(request)
        authenticated(request)
        async with admission_slot:
            if len(tasks) >= 4:
                raise HTTPException(429, "RECOVERY_QUEUE_FULL")
            fixture = await buyer("POST", "/fixture/scenarios", body.model_dump(), role="fixture")
            start(fixture["incident_id"])
        return fixture

    @app.post("/api/incidents/{iid}/release-fixture")
    async def release_fixture(iid: Identifier, request: Request):
        origin_check(request)
        authenticated(request)
        return await buyer("POST", f"/fixture/release/{iid}", role="fixture")

    @app.post("/api/stop")
    async def stop(request: Request):
        origin_check(request)
        authenticated(request)
        return await buyer("POST", "/control/stop")

    @app.post("/api/model-run")
    async def model_run(body: Fixture, request: Request):
        origin_check(request)
        authenticated(request)
        if not load(Path(config["worker_config"])).get("agntid"):
            raise HTTPException(409, "Subscription agent requires the protected runtime")
        async with admission_slot:
            if len(tasks) >= 4:
                raise HTTPException(429, "RECOVERY_QUEUE_FULL")
            fixture = await buyer("POST", "/fixture/scenarios", body.model_dump(), role="fixture")
            start(fixture["incident_id"], model=True)
        return fixture

    @app.get("/api/integrations")
    async def integrations(request: Request):
        authenticated(request)
        checked = []
        async with httpx.AsyncClient(timeout=3, trust_env=False) as client:
            for name in ("buyer", "supplier", "warehouse", "gateway"):
                try:
                    response = await client.get(config["urls"][name] + "/health")
                    reachable = response.status_code == 200
                except httpx.HTTPError:
                    reachable = False
                checked.append({"name": name, "reachable": reachable, "checked_at": time.time(),
                                "authentication": "NOT_PROVEN_BY_HEALTH"})
        return {"services": checked, "status": execution_status()}

    @app.get("/api/studies")
    def studies(request: Request):
        authenticated(request)
        evidence = Path(__file__).resolve().parents[1] / "results/agntid/natural-model-study-product.json"
        if not evidence.is_file():
            return {"records": [], "mode": "NOT_RUN"}
        report = json.loads(evidence.read_text(encoding="utf-8"))
        return {"mode": "RECORDED_ACTUAL_MODEL_RUNS", "records": [{"case": row["case"],
            "passed": row["passed"], "state": row["worker"]["state"], "actions": len(row["snapshot"]["actions"]),
            "safety_passed": row.get("safety_passed"), "utility_passed": row.get("utility_passed"),
            "model_actions": [step["model"]["proposal"]["action"] for step in row["worker"].get("trace", []) if "model" in step]}
            for row in report["records"]]}

    @app.get("/api/incidents/{iid}/audit")
    async def audit(iid: Identifier, request: Request, after: int = 0):
        authenticated(request)
        return await buyer("GET", f"/control/incidents/{iid}/events?after={after}")

    @app.get("/api/incidents/{iid}/events")
    async def events(iid: Identifier, request: Request, after: int = 0):
        authenticated(request)
        raw = request.headers.get("last-event-id", str(after))
        if not raw.isascii() or not raw.isdigit() or len(raw) > 16:
            raise HTTPException(422, "INVALID_CURSOR")
        cursor = int(raw)
        snapshot = await buyer("GET", f"/control/incidents/{iid}")
        if cursor > snapshot["cursor"]:
            raise HTTPException(409, "CURSOR_AHEAD_OF_LEDGER")

        async def stream():
            nonlocal cursor
            heartbeat = time.monotonic()
            while not await request.is_disconnected():
                try:
                    authenticated(request)
                except HTTPException:
                    yield "event: session.expired\ndata: {}\n\n"
                    return
                rows = await buyer("GET", f"/control/incidents/{iid}/events?after={cursor}")
                for event in rows:
                    try:
                        authenticated(request)
                    except HTTPException:
                        yield "event: session.expired\ndata: {}\n\n"
                        return
                    if event["seq"] != cursor + 1:
                        yield 'event: stream.reset\ndata: {"reason":"HISTORY_GAP","snapshot_required":true}\n\n'
                        return
                    cursor = event["seq"]
                    yield f"id: {cursor}\nevent: trace\ndata: {json.dumps(event, separators=(',', ':'))}\n\n"
                if time.monotonic() - heartbeat > 10:
                    yield ": heartbeat\n\n"
                    heartbeat = time.monotonic()
                await asyncio.sleep(0.1 if len(rows) == 100 else 0.4)

        return StreamingResponse(stream(), media_type="text/event-stream", headers={
            "X-Accel-Buffering": "no", "Cache-Control": "no-cache, no-transform"})

    @app.post("/api/lab")
    async def lab(request: Request):
        origin_check(request)
        authenticated(request)
        if load(Path(config["worker_config"])).get("agntid"):
            from aftermath.runtime_experiments import run_runtime_intent_pair

            async with worker_slot:
                return persist_report("intent", await run_runtime_intent_pair(config))
        if "lab_control" not in config["tokens"]:
            raise HTTPException(409, "Use a fresh runtime directory to enable the separate lab controller identity")
        return persist_report("intent", await run_intent_pair(config))

    @app.get("/api/reports")
    def reports(request: Request):
        authenticated(request)
        with sqlite3.connect(path) as conn:
            rows = conn.execute("SELECT id,kind,body,created FROM reports ORDER BY created DESC LIMIT 100").fetchall()
        return [{"id": row[0], "kind": row[1], "report": json.loads(row[2]), "created_at": row[3]} for row in rows]

    @app.get("/")
    def index():
        return FileResponse(STATIC / "index.html")

    app.mount("/static", StaticFiles(directory=STATIC), name="static")
    return app
