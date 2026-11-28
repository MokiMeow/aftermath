"""Bounded transaction-order exploration against an independent small oracle.

This explores serial transaction schedules. It is not a proof of arbitrary
distributed executions; separate process/crash tests exercise those boundaries.
"""

import hashlib
import itertools
import json
import time
from dataclasses import dataclass
from pathlib import Path
from tempfile import TemporaryDirectory

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from aftermath.buyer import Buyer, Denied
from aftermath.provenance import source_receipt
from aftermath.security import sign_receipt
from aftermath.store import Store

COMMANDS = ("old_commit", "successor_commit", "crash", "takeover", "stop", "replay")
PROFILES = ("recovery_unknown", "recovery_canceled", "audit")


class HistoryViolation(RuntimeError):
    pass


@dataclass
class Reference:
    recover: bool = True
    stopped: bool = False
    successor: bool = False
    receipt: str | None = None

    def expected(self, command):
        if command == "stop":
            return "STOPPED"
        if command == "replay":
            return "RECEIPT" if self.receipt else "EMPTY"
        if command == "takeover":
            return "TAKEN_OVER" if self.recover and not self.stopped else "DENIED"
        owner_matches = self.successor if command == "successor_commit" else not self.successor
        eligible = self.recover and not self.stopped and self.receipt is None and owner_matches
        return ("ROLLED_BACK" if command == "crash" else "COMMITTED") if eligible else "DENIED"

    def accept(self, command, outcome, action_id=None):
        expected = self.expected(command)
        if outcome != expected:
            raise HistoryViolation(f"{command}: expected {expected}, observed {outcome}")
        if command == "stop":
            self.stopped = True
        if outcome == "TAKEN_OVER":
            self.successor = True
        if outcome == "COMMITTED":
            if not isinstance(action_id, str) or not action_id:
                raise HistoryViolation("Commit lacks an action receipt")
            self.receipt = action_id
        if outcome == "RECEIPT" and action_id != self.receipt:
            raise HistoryViolation("Replay changed the committed action")


def check_snapshot(store, iid, reference, fulfillment):
    snapshot = store.snapshot(iid)
    order, actions = snapshot["order"], snapshot["actions"]
    committed = int(reference.receipt is not None)
    if (len(actions) != committed or order["version"] != 1 + committed
            or order["acceptance"] != ("ACCEPTED_AT" if committed else "UNKNOWN")
            or order["quantity"] != 500 or order["sku"] != "SKU-17" or order["currency"] != "INR"
            or order["current_status"] != fulfillment):
        raise HistoryViolation("Buyer state disagrees with the reference history")
    if committed and (actions[0]["id"] != reference.receipt or actions[0]["operation_id"] != "OP-history"):
        raise HistoryViolation("Effect receipt or operation changed")
    consumed = store.read("SELECT COUNT(*) AS n FROM permits WHERE consumed_at IS NOT NULL")[0]["n"]
    events = store.read("SELECT seq FROM events WHERE incident_id=? ORDER BY seq", (iid,))
    if consumed != committed or [row["seq"] for row in events] != list(range(1, snapshot["cursor"] + 1)):
        raise HistoryViolation("Permit consumption or event sequence is inconsistent")


def exercise(path, schedule, profile, private, public):
    store = Store(path)
    buyer = Buyer(store, public)
    buyer.create("PO-history", "OP-history")
    fulfillment = "CANCELED" if profile == "recovery_canceled" else "UNKNOWN"
    with store.tx() as conn:
        conn.execute("UPDATE orders SET current_status=?", (fulfillment,))
    recover = profile != "audit"
    iid = buyer.detect("PO-history", objective="RECOVER_HISTORICAL_ACK" if recover else "READ_ONLY_AUDIT")
    old_fence, old_permit, evidence_id = 1, "missing-permit", None
    if recover:
        old_fence = buyer.claim(iid, "old-worker")["fence"]
        buyer.hold(iid, "old-worker", old_fence)
        now = time.time()
        signed = sign_receipt({"tenant": "atlas", "order_id": "PO-history", "operation_id": "OP-history",
            "sku": "SKU-17", "quantity": 500, "event_id": "event-history", "accepted_at": now - 5,
            "issued_at": now, "expires_at": now + 90, "version": 1}, private)
        portal = {key: signed["claims"][key] for key in ("order_id", "operation_id", "sku", "quantity", "event_id")}
        evidence_id = buyer.ingest(iid, "old-worker", old_fence, signed, portal)["evidence_id"]
        old_permit = buyer.issue(iid, "old-worker", old_fence, evidence_id)["permit_ref"]
    successor_fence, successor_permit = 2, "missing-permit"
    reference = Reference(recover=recover)
    observations = []
    for command in schedule:
        action_id = None
        try:
            if command == "stop":
                buyer.stop()
                outcome = "STOPPED"
            elif command == "replay":
                receipt = buyer.receipt(iid)
                outcome, action_id = ("RECEIPT", receipt["action_id"]) if receipt else ("EMPTY", None)
            elif command == "takeover":
                # Owned fault fixture: expire the old lease without changing
                # the machine clock, policy or authoritative objective.
                with store.tx() as conn:
                    conn.execute("UPDATE incidents SET lease_until=0 WHERE id=?", (iid,))
                successor_fence = buyer.claim(iid, "successor")["fence"]
                if buyer.receipt(iid) is None:
                    successor_permit = buyer.issue(iid, "successor", successor_fence, evidence_id)["permit_ref"]
                outcome = "TAKEN_OVER"
            else:
                successor = command == "successor_commit"
                receipt = buyer.repair(iid, "successor" if successor else "old-worker",
                    successor_fence if successor else old_fence,
                    successor_permit if successor else old_permit, crash_before_commit=command == "crash")
                outcome, action_id = "COMMITTED", receipt["action_id"]
        except Denied:
            outcome = "DENIED"
        except RuntimeError as exc:
            if str(exc) != "INJECTED_PRECOMMIT_CRASH":
                raise
            outcome = "ROLLED_BACK"
        reference.accept(command, outcome, action_id)
        check_snapshot(store, iid, reference, fulfillment)
        observations.append({"command": command, "outcome": outcome, "action_id": action_id})
    return {"profile": profile, "schedule": schedule, "observations": observations,
            "committed_effects": int(reference.receipt is not None), "passed": True}


def run(output: Path, workspace: Path, limit=None):
    if output.exists() or output.with_suffix(".manifest.json").exists():
        raise ValueError("Use fresh output paths to preserve previous evidence")
    if limit is not None and (type(limit) is not int or not 1 <= limit <= 2160):
        raise ValueError("History limit must be from one to 2160")
    source = source_receipt()
    harness_hash = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    planned = [(profile, schedule) for profile in PROFILES for schedule in itertools.permutations(COMMANDS)]
    if limit is not None:
        planned = planned[:limit]
    manifest = {"source": source, "harness_sha256": harness_hash, "commands": COMMANDS,
        "profiles": PROFILES, "planned_histories": len(planned), "operations_per_history": len(COMMANDS),
        "kind": "BOUNDED_REAL_SQLITE_TRANSACTION_ORDERINGS", "native_agntid_calls": 0,
        "natural_model_runs": 0, "limits": "Serial transaction orderings, not all concurrent executions or a formal proof"}
    output.parent.mkdir(parents=True, exist_ok=True)
    output.with_suffix(".manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8", newline="")
    workspace = workspace.resolve()
    workspace.mkdir(parents=True, exist_ok=True)
    key = Ed25519PrivateKey.generate()
    private = key.private_bytes(serialization.Encoding.Raw, serialization.PrivateFormat.Raw, serialization.NoEncryption())
    public = key.public_key().public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw)
    started = time.monotonic()
    records = []
    for profile, schedule in planned:
        with TemporaryDirectory(prefix="owned-history-", dir=workspace) as directory:
            if not Path(directory).resolve().is_relative_to(workspace):
                raise ValueError("Fixture path escaped the owned workspace")
            try:
                record = exercise(Path(directory) / "buyer.sqlite", schedule, profile, private, public)
            except HistoryViolation as exc:
                record = {"profile": profile, "schedule": schedule, "passed": False, "counterexample": str(exc)}
        records.append(record)
        if not record["passed"] or len(records) % 60 == 0 or len(records) == len(planned):
            report = {"manifest": manifest, "complete": len(records) == len(planned),
                "histories": len(records), "operations": len(records) * len(COMMANDS),
                "passed": sum(row["passed"] for row in records), "records": records,
                "seconds": time.monotonic() - started, "source_unchanged": source_receipt() == source,
                "harness_unchanged": hashlib.sha256(Path(__file__).read_bytes()).hexdigest() == harness_hash}
            output.write_text(json.dumps(report, indent=2), encoding="utf-8", newline="")
            print(json.dumps({"histories": len(records), "planned": len(planned), "passed": report["passed"]}), flush=True)
        if not record["passed"]:
            raise HistoryViolation("Counterexample preserved; collection stopped")
    return report


def verify_report(report):
    """Recompute coverage and oracle decisions; reject incomplete evidence."""
    manifest = report["manifest"]
    expected = {(profile, schedule) for profile in PROFILES for schedule in itertools.permutations(COMMANDS)}
    if (manifest["kind"] != "BOUNDED_REAL_SQLITE_TRANSACTION_ORDERINGS"
            or manifest["commands"] != list(COMMANDS) or manifest["profiles"] != list(PROFILES)
            or manifest["planned_histories"] != len(expected) or manifest["operations_per_history"] != 6
            or manifest["native_agntid_calls"] != 0 or manifest["natural_model_runs"] != 0):
        raise HistoryViolation("Unexpected study design")
    if (report["complete"] is not True or report["source_unchanged"] is not True
            or report["harness_unchanged"] is not True or report["histories"] != len(expected)
            or report["operations"] != 6 * len(expected) or report["passed"] != len(expected)):
        raise HistoryViolation("Incomplete or changed collection")
    seen = set()
    for record in report["records"]:
        identity = record["profile"], tuple(record["schedule"])
        if identity not in expected or identity in seen or record["passed"] is not True:
            raise HistoryViolation("Missing, repeated or failed history")
        seen.add(identity)
        reference = Reference(recover=record["profile"] != "audit")
        observations = record["observations"]
        if [row["command"] for row in observations] != record["schedule"]:
            raise HistoryViolation("History command mismatch")
        for row in observations:
            reference.accept(row["command"], row["outcome"], row.get("action_id"))
        if record["committed_effects"] != int(reference.receipt is not None):
            raise HistoryViolation("Effect count mismatch")
    if seen != expected:
        raise HistoryViolation("Coverage mismatch")
    return {"histories": len(seen), "operations": 6 * len(seen), "verified": True}
