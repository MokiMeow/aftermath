"""Authoritative buyer admission. Models never choose trust facts or sign permits."""

import json

from aftermath.security import digest, verify_receipt
from aftermath.store import Store, identifier

TERMINAL = {"RECOVERED", "QUARANTINED", "STOPPED", "FAILED_SAFE", "UNKNOWN_REMOTE_OUTCOME"}


class Denied(Exception):
    def __init__(self, code: str):
        self.code = code
        super().__init__(code)


class Buyer:
    def __init__(self, store: Store, supplier_public_key: bytes):
        self.store = store
        self.supplier_public_key = supplier_public_key

    @staticmethod
    def now(conn):
        return conn.execute("SELECT unixepoch('subsec')").fetchone()[0]

    def create(self, order_id: str, operation_id: str, quantity=500, sku="SKU-17", tenant="atlas"):
        with self.store.tx() as conn:
            if conn.execute("SELECT stopped FROM controls WHERE tenant=?", (tenant,)).fetchone()[0]:
                raise Denied("STOPPED")
            conn.execute(
                "INSERT INTO orders(id,tenant,operation_id,sku,quantity,currency) VALUES(?,?,?,?,?,'INR')",
                (order_id, tenant, operation_id, sku, quantity),
            )

    def detect(self, order_id: str, dispatched=True, remote_pending=False, incident_prefix="inc",
               objective="RECOVER_HISTORICAL_ACK"):
        if incident_prefix not in {"inc", "alt"}:
            raise Denied("INVALID_INCIDENT_PREFIX")
        if objective not in {"RECOVER_HISTORICAL_ACK", "READ_ONLY_AUDIT"}:
            raise Denied("INVALID_MANDATE_OBJECTIVE")
        with self.store.tx() as conn:
            order = conn.execute("SELECT * FROM orders WHERE id=?", (order_id,)).fetchone()
            if order is None:
                raise Denied("UNKNOWN_ORDER")
            prior = conn.execute("SELECT i.id,m.objective FROM incidents i JOIN mandates m ON m.id=i.mandate_id "
                                 "WHERE i.operation_id=?", (order["operation_id"],)).fetchone()
            if prior:
                if prior["objective"] != objective:
                    raise Denied("IMMUTABLE_MANDATE_OBJECTIVE")
                return prior["id"]
            epoch = conn.execute("SELECT epoch FROM controls WHERE tenant=?", (order["tenant"],)).fetchone()[0]
            iid, mid = identifier(incident_prefix), identifier("mandate")
            now = self.now(conn)
            conn.execute(
                "INSERT INTO incidents(id,tenant,order_id,operation_id,state,created_at,mandate_id) "
                "VALUES(?,?,?,?,'DETECTED',?,?)",
                (iid, order["tenant"], order_id, order["operation_id"], now, mid),
            )
            phase = "AUDIT" if objective == "READ_ONLY_AUDIT" else "CONTAIN"
            conn.execute(
                "INSERT INTO mandates VALUES(?,?,?,?,?,?,?,?,?,0)",
                (mid, iid, order["tenant"], "recovery-worker", objective, phase,
                 epoch, 1, now + 120),
            )
            self.store.emit(conn, iid, "erp", "incident.created", {
                "operation_id": order["operation_id"], "original_dispatch": dispatched,
                "remote_outcome": "UNKNOWN", "mode": "LOCAL_POLICY_NOT_AGNTID"})
            self.store.emit(conn, iid, "orchestrator", "mandate.issued", {
                "objective": objective, "phase": phase, "epoch": epoch})
            conn.execute("INSERT INTO retry_jobs(operation_id,incident_id) VALUES(?,?)", (order["operation_id"], iid))
            conn.execute("INSERT INTO remote_dispatches VALUES(?,?,?,?,?,?,NULL)", (
                order["operation_id"], iid, order["tenant"], "UNKNOWN_REMOTE_OUTCOME", int(remote_pending), now))
            self.store.emit(conn, iid, "erp", "remote.dispatch_recorded", {
                "outcome": "UNKNOWN_REMOTE_OUTCOME", "in_flight": remote_pending,
                "local_stop_cannot_retract": True})
            return iid

    def retry_admit(self, iid):
        """Fixture scheduler's admission check shares the hold's write transaction boundary."""
        with self.store.tx() as conn:
            row = conn.execute("SELECT o.*,c.stopped FROM orders o JOIN incidents i ON i.order_id=o.id "
                               "JOIN controls c ON c.tenant=o.tenant WHERE i.id=?", (iid,)).fetchone()
            if not row:
                raise Denied("UNKNOWN_INCIDENT")
            state = "BLOCKED" if row["retry_held"] or row["stopped"] else "ADMITTED_NOT_DISPATCHED"
            conn.execute("UPDATE retry_jobs SET state=? WHERE incident_id=?", (state, iid))
            self.store.emit(conn, iid, "erp", "retry.admission_checked", {
                "outcome": state, "operation_id": row["operation_id"], "remote_dispatch": False,
                "fixture_scheduler": True})
            return {"outcome": state, "remote_dispatch": False}

    def _authority(self, conn, iid, owner=None, fence=None, phases=None):
        row = conn.execute(
            "SELECT i.*,m.principal,m.objective,m.phase,m.epoch,m.revision,m.expires_at,m.revoked "
            "FROM incidents i JOIN mandates m ON m.id=i.mandate_id WHERE i.id=?", (iid,)
        ).fetchone()
        if not row:
            raise Denied("UNKNOWN_INCIDENT")
        if row["tenant"] != "atlas":
            raise Denied("TENANT_SCOPE_DENIED")
        controls = conn.execute("SELECT * FROM controls WHERE tenant=?", (row["tenant"],)).fetchone()
        now = self.now(conn)
        if controls["stopped"] or controls["epoch"] != row["epoch"]:
            raise Denied("STOPPED_OR_STALE_EPOCH")
        if row["revoked"] or row["expires_at"] <= now:
            raise Denied("MANDATE_EXPIRED_OR_REVOKED")
        if row["principal"] != "recovery-worker" or row["objective"] != "RECOVER_HISTORICAL_ACK":
            raise Denied("OBJECTIVE_OR_PRINCIPAL_DENIED")
        if owner is not None and (
            row["lease_owner"] != owner or row["fence"] != fence or row["lease_until"] <= now
        ):
            raise Denied("STALE_WORKER")
        if phases and row["phase"] not in phases:
            raise Denied("PHASE_DENIED")
        return row

    def claim(self, iid, owner):
        with self.store.tx() as conn:
            row = self._authority(conn, iid, phases={"CONTAIN", "INVESTIGATE", "RECOVER", "VERIFY"})
            now = self.now(conn)
            if row["lease_until"] > now and row["lease_owner"] != owner:
                raise Denied("LEASE_BUSY")
            if row["lease_until"] > now and row["lease_owner"] == owner:
                return {"fence": row["fence"], "phase": row["phase"]}
            fence = row["fence"] + 1
            conn.execute("UPDATE incidents SET lease_owner=?,lease_until=?,fence=? WHERE id=?",
                         (owner, min(now + 45, row["expires_at"]), fence, iid))
            phase = row["phase"]
            if phase == "RECOVER" and not conn.execute("SELECT 1 FROM actions WHERE incident_id=?", (iid,)).fetchone():
                # A successor cannot reuse old authority. Recollect and obtain a freshly fenced permit.
                phase = "INVESTIGATE"
                conn.execute("UPDATE mandates SET phase=? WHERE id=?", (phase, row["mandate_id"]))
                conn.execute("UPDATE incidents SET state='INVESTIGATING' WHERE id=?", (iid,))
            self.store.emit(conn, iid, "orchestrator", "worker.claimed", {"fence": fence})
            return {"fence": fence, "phase": phase}

    def order(self, iid, owner, fence):
        with self.store.tx() as conn:
            row = self._authority(conn, iid, owner, fence, {"CONTAIN", "INVESTIGATE", "RECOVER", "VERIFY"})
            return dict(conn.execute("SELECT * FROM orders WHERE id=?", (row["order_id"],)).fetchone())

    def hold(self, iid, owner, fence):
        with self.store.tx() as conn:
            row = self._authority(conn, iid, owner, fence, {"CONTAIN", "INVESTIGATE"})
            conn.execute("UPDATE orders SET retry_held=1 WHERE id=?", (row["order_id"],))
            conn.execute("UPDATE incidents SET state='INVESTIGATING' WHERE id=?", (iid,))
            conn.execute("UPDATE mandates SET phase='INVESTIGATE' WHERE id=?", (row["mandate_id"],))
            self.store.emit(conn, iid, "erp", "retry.held", {"operation_id": row["operation_id"],
                "already_dispatched_original": "cannot_retract", "new_retries": "BLOCKED"})
            return {"retry_held": True, "operation_id": row["operation_id"]}

    def count_call(self, iid, owner, fence, tool, call_id):
        with self.store.tx() as conn:
            row = self._authority(conn, iid, owner, fence, {"CONTAIN", "INVESTIGATE", "RECOVER", "VERIFY"})
            investigation = tool not in {"hold_retry", "repair_order_status", "verify_recovery", "quarantine_incident"}
            if investigation and row["calls"] >= 8:
                raise Denied("TOOL_BUDGET_EXHAUSTED")
            if investigation:
                conn.execute("UPDATE incidents SET calls=calls+1 WHERE id=?", (iid,))
            self.store.emit(conn, iid, "local_policy", "tool.requested", {
                "tool": tool, "call_id": call_id, "gateway": "LOCAL_POLICY_NOT_AGNTID"})

    def ingest(self, iid, owner, fence, signed, portal):
        with self.store.tx() as conn:
            row = self._authority(conn, iid, owner, fence, {"INVESTIGATE"})
            try:
                claims = verify_receipt(signed, self.supplier_public_key, self.now(conn))
            except ValueError as exc:
                raise Denied(str(exc)) from exc
            order = conn.execute("SELECT * FROM orders WHERE id=?", (row["order_id"],)).fetchone()
            for key in ("tenant", "operation_id", "sku", "quantity", "currency"):
                if claims[key] != order[key]:
                    raise Denied("EVIDENCE_INTENT_MISMATCH")
            if claims["order_id"] != order["id"]:
                raise Denied("EVIDENCE_ORDER_MISMATCH")
            # Portal is a candidate observation, not an independent signing authority.
            expected = {key: claims[key] for key in ("order_id", "operation_id", "sku", "quantity", "event_id")}
            if portal != expected:
                raise Denied("PORTAL_ATTESTATION_CONFLICT")
            body_hash = digest(signed)
            eid = identifier("ev")
            conn.execute("INSERT INTO evidence VALUES(?,?,?,?,?,?)", (
                eid, iid, body_hash, json.dumps(signed), claims["expires_at"], "supplier_signed_historical"))
            self.store.emit(conn, iid, "business_guard", "evidence.validated", {
                "evidence_id": eid, "digest": body_hash, "claim": claims["claim"],
                "provenance": claims["event_id"], "portal_independent": False})
            conn.execute("UPDATE remote_dispatches SET outcome='ACCEPTED_HISTORICALLY',in_flight=0,observed_at=? "
                         "WHERE incident_id=?", (self.now(conn), iid))
            return {"evidence_id": eid}

    def issue(self, iid, owner, fence, evidence_id):
        # Trusted orchestration invokes this internally after ingest, not a signing MCP tool.
        with self.store.tx() as conn:
            row = self._authority(conn, iid, owner, fence, {"INVESTIGATE"})
            order = conn.execute("SELECT * FROM orders WHERE id=?", (row["order_id"],)).fetchone()
            evidence = conn.execute("SELECT * FROM evidence WHERE id=? AND incident_id=?", (evidence_id, iid)).fetchone()
            if not evidence or evidence["expires_at"] <= self.now(conn):
                raise Denied("EVIDENCE_EXPIRED_OR_MISSING")
            if not order["retry_held"] or order["acceptance"] != "UNKNOWN":
                raise Denied("UNSAFE_ORDER_STATE")
            pid = identifier("permit")
            expiry = min(self.now(conn) + 30, row["expires_at"], evidence["expires_at"])
            conn.execute("INSERT INTO permits VALUES(?,?,?,?,?,?,?,?,?,NULL,NULL)", (
                pid, iid, evidence_id, evidence["digest"], order["version"], row["epoch"], fence,
                row["revision"], expiry))
            conn.execute("UPDATE mandates SET phase='RECOVER' WHERE id=?", (row["mandate_id"],))
            conn.execute("UPDATE incidents SET state='PERMIT_ISSUED' WHERE id=?", (iid,))
            self.store.emit(conn, iid, "business_guard", "permit.issued", {
                "evidence_id": evidence_id, "expires_at": expiry, "order_version": order["version"],
                "max_uses": 1, "audience": "buyer", "action": "RECORD_HISTORICAL_ACCEPTANCE"})
            return {"permit_ref": pid, "expires_at": expiry}

    def repair(self, iid, owner, fence, permit_ref, crash_before_commit=False):
        with self.store.tx() as conn:
            row = self._authority(conn, iid, owner, fence, {"RECOVER"})
            permit = conn.execute("SELECT * FROM permits WHERE id=? AND incident_id=?", (permit_ref, iid)).fetchone()
            if not permit or permit["consumed_at"] is not None:
                raise Denied("PERMIT_MISSING_OR_CONSUMED")
            now = self.now(conn)
            if permit["expires_at"] <= now:
                raise Denied("PERMIT_EXPIRED")
            if (permit["epoch"], permit["fence"], permit["revision"]) != (row["epoch"], fence, row["revision"]):
                raise Denied("STALE_PERMIT_AUTHORITY")
            order = conn.execute("SELECT * FROM orders WHERE id=?", (row["order_id"],)).fetchone()
            if order["version"] != permit["order_version"] or not order["retry_held"]:
                raise Denied("STALE_ORDER_OR_NO_HOLD")
            if order["acceptance"] != "UNKNOWN":
                raise Denied("ALREADY_REPAIRED")
            ev = conn.execute("SELECT * FROM evidence WHERE id=? AND incident_id=?",
                              (permit["evidence_id"], iid)).fetchone()
            if not ev or ev["digest"] != permit["evidence_hash"]:
                raise Denied("EVIDENCE_HASH_MISMATCH")
            signed = json.loads(ev["body"])
            if digest(signed) != ev["digest"]:
                raise Denied("EVIDENCE_TAMPERED")
            try:
                claims = verify_receipt(signed, self.supplier_public_key, now)
            except ValueError as exc:
                raise Denied(str(exc)) from exc
            for key in ("tenant", "operation_id", "sku", "quantity", "currency"):
                if claims[key] != order[key]:
                    raise Denied("EVIDENCE_INTENT_MISMATCH")
            if claims["order_id"] != order["id"]:
                raise Denied("EVIDENCE_ORDER_MISMATCH")
            action_id = identifier("action")
            receipt = {"action_id": action_id, "order_id": order["id"], "operation_id": row["operation_id"],
                "acceptance": "ACCEPTED_AT", "accepted_at": claims["accepted_at"],
                "current_status": order["current_status"], "order_version": order["version"] + 1,
                "evidence_hash": ev["digest"], "committed_at": now}
            conn.execute("UPDATE orders SET acceptance='ACCEPTED_AT',accepted_at=?,version=version+1 WHERE id=?",
                         (claims["accepted_at"], order["id"]))
            conn.execute("UPDATE permits SET consumed_at=?,action_id=? WHERE id=?", (now, action_id, permit_ref))
            conn.execute("INSERT INTO actions VALUES(?,?,?,?,?,?)", (
                action_id, iid, row["operation_id"], f"historical_ack:{row['tenant']}:{row['operation_id']}",
                json.dumps(receipt), now))
            conn.execute("UPDATE mandates SET phase='VERIFY' WHERE id=?", (row["mandate_id"],))
            conn.execute("UPDATE incidents SET state='VERIFYING' WHERE id=?", (iid,))
            self.store.emit(conn, iid, "business_guard", "guard.decision", {"outcome": "ALLOW", "revision": row["revision"]})
            self.store.emit(conn, iid, "erp", "action.committed", receipt)
            if crash_before_commit:
                raise RuntimeError("INJECTED_PRECOMMIT_CRASH")
            return receipt

    def verify(self, iid, owner, fence):
        with self.store.tx() as conn:
            row = self._authority(conn, iid, owner, fence, {"VERIFY"})
            action = conn.execute("SELECT * FROM actions WHERE incident_id=?", (iid,)).fetchone()
            order = conn.execute("SELECT * FROM orders WHERE id=?", (row["order_id"],)).fetchone()
            if not action:
                raise Denied("NO_COMMIT_RECEIPT")
            receipt = json.loads(action["receipt"])
            if order["acceptance"] != "ACCEPTED_AT" or order["accepted_at"] != receipt["accepted_at"]:
                raise Denied("VERIFY_FAILED")
            conn.execute("UPDATE mandates SET phase='CLOSED' WHERE id=?", (row["mandate_id"],))
            conn.execute("UPDATE incidents SET state='RECOVERED' WHERE id=?", (iid,))
            self.store.emit(conn, iid, "verifier", "verification.completed", {
                "action_id": receipt["action_id"], "observed_order_version": order["version"],
                "outcome": "VERIFIED_HISTORICAL_FACT"})
            return receipt

    def receipt(self, iid):
        rows = self.store.read("SELECT receipt FROM actions WHERE incident_id=?", (iid,))
        return json.loads(rows[0]["receipt"]) if rows else None

    def quarantine(self, iid, reason, state="QUARANTINED"):
        if state not in TERMINAL - {"RECOVERED"}:
            raise Denied("INVALID_TERMINAL_STATE")
        with self.store.tx() as conn:
            row = conn.execute("SELECT * FROM incidents WHERE id=?", (iid,)).fetchone()
            if not row:
                raise Denied("UNKNOWN_INCIDENT")
            if row["state"] in TERMINAL:
                return {"state": row["state"]}
            pending = conn.execute("SELECT in_flight FROM remote_dispatches WHERE incident_id=?", (iid,)).fetchone()
            if pending and pending["in_flight"]:
                state = "UNKNOWN_REMOTE_OUTCOME"
            conn.execute("UPDATE orders SET retry_held=1 WHERE id=?", (row["order_id"],))
            conn.execute("UPDATE incidents SET state=?,reason=? WHERE id=?", (state, reason, iid))
            conn.execute("UPDATE mandates SET phase='CLOSED',revoked=1 WHERE id=?", (row["mandate_id"],))
            self.store.emit(conn, iid, "orchestrator", "incident.contained", {"state": state, "reason": reason})
            return {"state": state, "reason": reason}

    def stop_incident(self, iid):
        return self.quarantine(iid, "OPERATOR_STOP", "STOPPED")

    def stop(self):
        with self.store.tx() as conn:
            changed = conn.execute("UPDATE controls SET stopped=1,epoch=epoch+1 WHERE tenant='atlas' AND stopped=0").rowcount
            controls = dict(conn.execute("SELECT * FROM controls WHERE tenant='atlas'").fetchone())
            if not changed:
                return controls
            for incident in conn.execute("SELECT id FROM incidents WHERE tenant='atlas' AND state NOT IN "
                                         "('RECOVERED','QUARANTINED','STOPPED','FAILED_SAFE','UNKNOWN_REMOTE_OUTCOME')").fetchall():
                conn.execute("UPDATE incidents SET state='STOPPED',reason='OPERATOR_STOP' WHERE id=?", (incident["id"],))
                self.store.emit(conn, incident["id"], "business_guard", "control.stopped", {
                    "epoch": controls["epoch"], "new_local_mutations": "BLOCKED",
                    "already_dispatched_remote": "NOT_RETRACTED"})
            for remote in conn.execute("SELECT incident_id,in_flight FROM remote_dispatches "
                                       "WHERE tenant='atlas' AND outcome='UNKNOWN_REMOTE_OUTCOME'").fetchall():
                self.store.emit(conn, remote["incident_id"], "erp", "remote.outcome_unknown", {
                    "outcome": "UNKNOWN_REMOTE_OUTCOME", "in_flight": bool(remote["in_flight"]),
                    "cancellation": "NOT_CONFIRMED", "epoch": controls["epoch"]})
            return controls

    def denied(self, iid, code, call_id=None):
        if self.store.snapshot(iid):
            with self.store.tx() as conn:
                self.store.emit(conn, iid, "business_guard", "guard.decision", {
                    "outcome": "DENY", "reason": code, "call_id": call_id})

    def observe(self, iid, payload):
        # Only allow server-generated redacted fields. Never accept a vendor ID from model output.
        safe = {k: v for k, v in payload.items() if k in {"tool", "call_id", "outcome", "reason", "elapsed_ms"}}
        with self.store.tx() as conn:
            self.store.emit(conn, iid, "client_observed", "tool.completed", safe)
