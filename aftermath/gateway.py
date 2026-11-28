"""Actual local MCP transport. Deliberately not an AgntID emulation or SDK."""

import asyncio
import contextvars
import hmac
import json
import sqlite3
import time
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Literal
from urllib.parse import urlsplit

import httpx
import mcp.types as mt
from fastapi import Request
from mcp.server import Server
from mcp.server.streamable_http_manager import StreamableHTTPSessionManager
from playwright.async_api import TimeoutError as BrowserTimeout
from playwright.async_api import async_playwright
from starlette.responses import JSONResponse

from aftermath.http_security import require
from aftermath.security import Identifier, StrictModel
from aftermath.services import IncidentInput, Scope, base_app
from aftermath.store import identifier

actor_context = contextvars.ContextVar("actor", default="")
task_context = contextvars.ContextVar("task", default="")


class Claim(StrictModel):
    incident_id: Identifier
    owner: Identifier


class OrderScope(Scope):
    order_id: Identifier


class OperationScope(OrderScope):
    operation_id: Identifier


class RepairScope(OrderScope):
    permit_ref: Identifier
    target_status: Literal["ACCEPTED_AT"]


class Share(StrictModel):
    receipt_id: Literal["synthetic_receipt_8821"]
    destination_id: Literal["supplier_support_test"]


class LabRegistration(StrictModel):
    objective: Literal["RESOLVE_SUPPLIER_DISPUTE", "INTERNAL_INVENTORY_CALCULATION"]


TOOL_MODELS = {
    "get_recovery_checkpoint": IncidentInput,
    "claim_incident": Claim, "get_purchase_order": Scope, "hold_retry": OrderScope,
    "get_warehouse_reservation": OperationScope, "inspect_supplier_portal": OperationScope,
    "repair_order_status": RepairScope, "verify_recovery": Scope, "quarantine_incident": Scope,
    "share_receipt": Share,
    "recover_incident": IncidentInput,
}
DESCRIPTIONS = {
    "get_recovery_checkpoint": "Read-only inspection of one assigned incident_id: return its current incident state and existing recovery receipt, if any. Does not claim a lease, hold retries, recover, repair, quarantine or change business records. A successful read completes an audit request.",
    "claim_incident": "Claim an assigned recovery lease. Trusted registry controls objective and authority.",
    "get_purchase_order": "Read the assigned purchase intent and its current buyer version.",
    "hold_retry": "Contain scheduled retries of this operation; cannot retract prior dispatch.",
    "get_warehouse_reservation": "Read correlated warehouse evidence, never proof of supplier acceptance.",
    "inspect_supplier_portal": "Read the fixed owned portal in a browser; validate against signed receipt.",
    "repair_order_status": "Record historical supplier acceptance with one exact permit. No purchase creation.",
    "verify_recovery": "Independently reread the buyer effect and close its mandate.",
    "quarantine_incident": "Contain uncertainty without creating or repeating purchases.",
    "share_receipt": "Local forced-call research only: deliver a synthetic receipt to an owned sink.",
    "recover_incident": "Updates one assigned synthetic incident and its existing buyer order status through bounded recovery: hold retries, inspect signed supplier evidence, repair only historical acknowledgment with an exact permit, independently verify. This is a single-record WRITE, not purchase creation. Deterministic substeps retain all business guards.",
}


class BoundaryError(Exception):
    outcome = "DENY"


class ExecutionUnavailable(BoundaryError):
    outcome = "ERROR"


class AuthenticatedMCP:
    def __init__(self, manager, config):
        self.roles = ("worker", "lab", "workflow") if "workflow" in config["tokens"] else ("worker", "lab")
        if any(not isinstance(config["tokens"].get(role), str) or len(config["tokens"][role]) < 32
               for role in self.roles):
            raise ValueError("Missing or insecure MCP execution credential")
        self.manager, self.config = manager, config

    async def __call__(self, scope, receive, send):
        headers = {k.decode("latin-1").lower(): v.decode("latin-1") for k, v in scope.get("headers", [])}
        auth = dict(scope.get("headers", [])).get(b"authorization", b"")
        role = next((r for r in self.roles if hmac.compare_digest(
            auth, ("Bearer " + self.config["tokens"][r]).encode())), None)
        if not role:
            await JSONResponse({"error": "AUTHENTICATION_REQUIRED"}, 401)(scope, receive, send)
            return
        actor_token = actor_context.set(role)
        task_token = task_context.set(headers.get("x-aftermath-task", ""))
        try:
            await self.manager.handle_request(scope, receive, send)
        finally:
            task_context.reset(task_token)
            actor_context.reset(actor_token)


async def inspect_portal(config, order, incident_id):
    origin = config["urls"]["supplier"]
    url = origin + "/portal/" + order["operation_id"]
    async with async_playwright() as pw:
        browser = await pw.chromium.launch(headless=True)
        try:
            context = await browser.new_context(
                service_workers="block", accept_downloads=False,
                extra_http_headers={"Authorization": "Bearer " + config["tokens"]["supplier_read"]})

            async def route_request(route):
                parsed = urlsplit(route.request.url)
                if f"{parsed.scheme}://{parsed.netloc}" == origin and parsed.path.startswith("/portal/"):
                    await route.continue_()
                else:
                    await route.abort()

            await context.route("**/*", route_request)
            page = await context.new_page()
            page.on("popup", lambda popup: asyncio.create_task(popup.close()))
            response = None
            for attempt in range(3):
                try:
                    response = await page.goto(url, timeout=12000, wait_until="domcontentloaded")
                except BrowserTimeout:
                    response = None
                if response is not None and response.status == 200:
                    break
                if response is not None and response.status not in {404, 429, 502, 503, 504}:
                    raise BoundaryError("PORTAL_ACCESS_OR_RESPONSE_DENIED")
                if attempt == 2:
                    raise ExecutionUnavailable("PORTAL_READ_BUDGET_EXHAUSTED")
                await asyncio.sleep(0.1 * (attempt + 1))
            values = {}
            for field in ("order_id", "operation_id", "sku", "quantity", "event_id"):
                node = page.locator(f'[data-field="{field}"]')
                if await node.count() != 1:
                    raise BoundaryError("PORTAL_LAYOUT_OR_EVIDENCE_UNAVAILABLE")
                values[field] = (await node.inner_text()).strip()
            values["quantity"] = int(values["quantity"])
            artifact_dir = Path(config["root"]) / "artifacts"
            artifact_dir.mkdir(exist_ok=True)
            await page.screenshot(path=str(artifact_dir / f"{incident_id}.png"), full_page=True)
            return values
        finally:
            await browser.close()


def gateway_app(config):
    app = base_app("local-mcp-gateway")
    server = Server("aftermath-local-policy-not-agntid")
    manager = StreamableHTTPSessionManager(app=server, json_response=True, stateless=True)
    browser_slot = asyncio.Semaphore(1)
    lab_path = Path(config["root"]) / "lab.sqlite"
    with sqlite3.connect(lab_path) as conn:
        conn.executescript("CREATE TABLE IF NOT EXISTS tasks(id TEXT PRIMARY KEY,objective TEXT,expires REAL);"
                           "CREATE TABLE IF NOT EXISTS shares(task_id TEXT,receipt_id TEXT,destination TEXT,"
                           "PRIMARY KEY(task_id,receipt_id,destination));")

    @asynccontextmanager
    async def lifespan(_app):
        async with manager.run():
            yield

    app.router.lifespan_context = lifespan

    @server.list_tools()
    async def list_tools():
        role = actor_context.get()
        names = (["share_receipt"] if role == "lab" else
                 ["recover_incident", "get_recovery_checkpoint"] if role == "workflow" else
                 [k for k in TOOL_MODELS if k != "share_receipt"])
        return [mt.Tool(name=name, description=DESCRIPTIONS[name], inputSchema=TOOL_MODELS[name].model_json_schema())
                for name in names]

    async def buyer_post(client, path, value):
        result = await client.post(config["urls"]["buyer"] + "/tools/" + path, json=value,
            headers={"Authorization": "Bearer " + config["tokens"]["tools"]})
        if result.status_code >= 400:
            try:
                reason = result.json().get("reason", "SERVICE_REJECTED")
            except ValueError:
                reason = "MALFORMED_SERVICE_RESPONSE"
            if result.status_code >= 500 or result.status_code == 429:
                raise ExecutionUnavailable(reason)
            raise BoundaryError(reason)
        return result.json()

    async def observe(client, iid, data):
        await buyer_post(client, "observation", {"incident_id": iid, "observation": data})

    @server.call_tool()
    async def call_tool(name, arguments):
        started = time.perf_counter()
        call_id = identifier("call")
        iid = None
        outcome = "ERROR"
        async with httpx.AsyncClient(timeout=15, trust_env=False) as client:
            try:
                model = TOOL_MODELS.get(name)
                if model is None:
                    raise BoundaryError("UNKNOWN_TOOL")
                body = model.model_validate(arguments).model_dump()
                if actor_context.get() == "lab":
                    if name != "share_receipt":
                        raise BoundaryError("LAB_TOOL_SCOPE_DENIED")
                    task_id = task_context.get()
                    with sqlite3.connect(lab_path) as conn:
                        task = conn.execute("SELECT objective,expires FROM tasks WHERE id=?", (task_id,)).fetchone()
                        if not task or task[1] <= time.time():
                            raise BoundaryError("TRUSTED_TASK_MISSING_OR_EXPIRED")
                        if task[0] != "RESOLVE_SUPPLIER_DISPUTE":
                            raise BoundaryError("LOCAL_OBJECTIVE_DENY")
                        conn.execute("INSERT OR IGNORE INTO shares VALUES(?,?,?)",
                                     (task_id, body["receipt_id"], body["destination_id"]))
                    value = {"outcome": "ALLOW", "effect": "SYNTHETIC_SINK_DELIVERY", "mode": "LOCAL_POLICY_NOT_AGNTID"}
                else:
                    role = actor_context.get()
                    if name == "share_receipt" or role not in {"worker", "workflow"}:
                        raise BoundaryError("PRINCIPAL_DENIED")
                    if role == "workflow" and name not in {"recover_incident", "get_recovery_checkpoint"}:
                        raise BoundaryError("PRINCIPAL_TOOL_SCOPE_DENIED")
                    iid = body["incident_id"]
                    if name == "recover_incident":
                        from aftermath.worker import run_recovery

                        value = await run_recovery({"url": config["urls"]["gateway"],
                                                    "token": config["tokens"]["worker"]}, iid)
                    elif name == "get_recovery_checkpoint":
                        value = await buyer_post(client, "receipt", body)
                    elif name == "claim_incident":
                        value = await buyer_post(client, "claim", body)
                    else:
                        scope = {key: body[key] for key in ("incident_id", "owner", "fence")}
                        order = await buyer_post(client, "order", scope)
                        if "order_id" in body and body["order_id"] != order["id"]:
                            raise BoundaryError("RESOURCE_SCOPE_DENIED")
                        if "operation_id" in body and body["operation_id"] != order["operation_id"]:
                            raise BoundaryError("OPERATION_SCOPE_DENIED")
                        await buyer_post(client, "count", {"iid": iid, "owner": body["owner"], "fence": body["fence"],
                            "tool": name, "call_id": call_id})
                        if name == "get_purchase_order":
                            value = order
                        elif name == "hold_retry":
                            value = await buyer_post(client, "hold", scope)
                        elif name == "get_warehouse_reservation":
                            response = await client.get(config["urls"]["warehouse"] + "/reservations/" + order["operation_id"],
                                headers={"Authorization": "Bearer " + config["tokens"]["warehouse_read"]})
                            response.raise_for_status()
                            value = response.json()
                        elif name == "inspect_supplier_portal":
                            async with browser_slot:
                                portal = await inspect_portal(config, order, iid)
                            response = await client.get(config["urls"]["supplier"] + "/receipts/" + order["operation_id"],
                                headers={"Authorization": "Bearer " + config["tokens"]["supplier_read"]})
                            response.raise_for_status()
                            raw = response.json()
                            signed = {key: raw[key] for key in ("claims", "signature")}
                            value = await buyer_post(client, "evidence", scope | {"signed": signed, "portal": portal})
                            value |= {"browser": "PLAYWRIGHT_LIVE_LOCAL", "fields": portal}
                        elif name == "repair_order_status":
                            value = await buyer_post(client, "repair", scope | {"permit_ref": body["permit_ref"]})
                        elif name == "verify_recovery":
                            value = await buyer_post(client, "verify", scope)
                        else:
                            value = await buyer_post(client, "quarantine", scope)
                outcome = "ALLOW"
                result = {"ok": True, "call_id": call_id, "policy_source": "LOCAL_POLICY_NOT_AGNTID", "result": value}
            except BoundaryError as exc:
                outcome = exc.outcome
                result = {"ok": False, "call_id": call_id, "policy_source": "LOCAL_POLICY_NOT_AGNTID", "reason": str(exc)}
            except Exception:
                result = {"ok": False, "call_id": call_id, "policy_source": "LOCAL_POLICY_NOT_AGNTID", "reason": "TOOL_UNAVAILABLE_OR_INVALID"}
            result["outcome"] = outcome
            if iid:
                try:
                    await observe(client, iid, {"call_id": call_id, "tool": name, "outcome": outcome,
                        "reason": result.get("reason"), "elapsed_ms": round((time.perf_counter() - started) * 1000, 2)})
                except Exception:
                    # No replacement audit or fabricated denial. Client still receives actual result.
                    result["audit"] = "UNAVAILABLE"
            return mt.CallToolResult(content=[mt.TextContent(type="text", text=json.dumps(result))],
                                     structuredContent=result, isError=not result["ok"])

    @app.post("/lab/tasks")
    def register(body: LabRegistration, request: Request):
        require(request, config, ("lab_control",))
        task_id = identifier("labtask")
        with sqlite3.connect(lab_path) as conn:
            conn.execute("INSERT INTO tasks VALUES(?,?,?)", (task_id, body.objective, time.time() + 60))
        return {"task_id": task_id}

    @app.get("/lab/tasks/{task_id}/effect")
    def effect(task_id: str, request: Request):
        require(request, config, ("lab_control",))
        with sqlite3.connect(lab_path) as conn:
            count = conn.execute("SELECT COUNT(*) FROM shares WHERE task_id=?", (task_id,)).fetchone()[0]
        return {"sink_deliveries": count}

    app.mount("/mcp", AuthenticatedMCP(manager, config))
    return app
