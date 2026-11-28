"""SQLite transaction boundary. No network work belongs inside a transaction."""

import json
import sqlite3
import time
import uuid
from contextlib import closing, contextmanager
from pathlib import Path

MIGRATIONS = [Path(__file__).parent / "migrations" / name for name in (
    "001_buyer.sql", "002_remote_outcomes.sql")]


def identifier(prefix: str) -> str:
    return f"{prefix}_{uuid.uuid4().hex[:20]}"


class Store:
    def __init__(self, path: str | Path):
        self.path = str(path)
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        with closing(self.connect()) as conn:
            version = conn.execute("PRAGMA user_version").fetchone()[0]
            if version > len(MIGRATIONS):
                raise RuntimeError("DATABASE_SCHEMA_NEWER_THAN_APPLICATION")
            for target_version, migration in enumerate(MIGRATIONS, 1):
                if target_version > version:
                    conn.executescript("BEGIN IMMEDIATE;\n" + migration.read_text(encoding="utf-8") +
                                       f"\nPRAGMA user_version={target_version};\nCOMMIT;")
            conn.execute("INSERT OR IGNORE INTO controls VALUES('atlas',0,1)")

    def connect(self):
        conn = sqlite3.connect(self.path, timeout=10, isolation_level=None)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys=ON")
        conn.execute("PRAGMA journal_mode=WAL")
        conn.execute("PRAGMA busy_timeout=10000")
        return conn

    @contextmanager
    def tx(self):
        conn = self.connect()
        try:
            conn.execute("BEGIN IMMEDIATE")
            yield conn
            conn.commit()
        except BaseException:
            conn.rollback()
            raise
        finally:
            conn.close()

    def read(self, sql: str, args=()):
        with closing(self.connect()) as conn:
            return [dict(row) for row in conn.execute(sql, args).fetchall()]

    @staticmethod
    def emit(conn, incident_id: str, source: str, kind: str, payload: dict):
        # BEGIN IMMEDIATE serializes allocation and commit; no independently allocated sequence.
        row = conn.execute(
            "UPDATE incidents SET seq=seq+1 WHERE id=? RETURNING seq,tenant", (incident_id,)
        ).fetchone()
        if row is None:
            raise ValueError("UNKNOWN_INCIDENT")
        conn.execute(
            "INSERT INTO events VALUES(?,?,?,?,?,?,?)",
            (incident_id, row["seq"], row["tenant"], time.time(), source, kind,
             json.dumps(payload, separators=(",", ":"), allow_nan=False)),
        )

    def snapshot(self, incident_id: str):
        with closing(self.connect()) as conn:
            conn.execute("BEGIN")
            incident = conn.execute("SELECT * FROM incidents WHERE id=?", (incident_id,)).fetchone()
            if incident is None:
                return None
            order = conn.execute("SELECT * FROM orders WHERE id=?", (incident["order_id"],)).fetchone()
            mandate = conn.execute("SELECT * FROM mandates WHERE id=?", (incident["mandate_id"],)).fetchone()
            actions = [dict(x) for x in conn.execute("SELECT * FROM actions WHERE incident_id=?", (incident_id,))]
            evidence = [dict(x) for x in conn.execute(
                "SELECT id,digest,source,expires_at FROM evidence WHERE incident_id=?", (incident_id,))]
            remote = [dict(x) for x in conn.execute(
                "SELECT * FROM remote_dispatches WHERE incident_id=?", (incident_id,))]
            fault = conn.execute("SELECT fixture_case FROM incident_faults WHERE incident_id=?", (incident_id,)).fetchone()
            released = conn.execute("SELECT 1 FROM events WHERE incident_id=? AND type='fixture.remote_released'",
                                    (incident_id,)).fetchone()
            return {"incident": dict(incident), "order": dict(order), "mandate": dict(mandate),
                    "actions": actions, "evidence": evidence, "remote_dispatches": remote, "cursor": incident["seq"],
                    "fixture": {"case": fault["fixture_case"] if fault else None, "remote_released": bool(released)}}
