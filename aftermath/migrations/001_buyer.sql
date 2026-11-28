-- Version 1. Initialization is idempotent and preserves existing owned fixture data.
CREATE TABLE IF NOT EXISTS controls(tenant TEXT PRIMARY KEY, stopped INTEGER NOT NULL, epoch INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS orders(
 id TEXT PRIMARY KEY, tenant TEXT NOT NULL, operation_id TEXT UNIQUE NOT NULL,
 sku TEXT NOT NULL, quantity INTEGER NOT NULL CHECK(quantity>0), currency TEXT NOT NULL,
 version INTEGER NOT NULL DEFAULT 1, acceptance TEXT NOT NULL DEFAULT 'UNKNOWN',
 accepted_at REAL, current_status TEXT NOT NULL DEFAULT 'UNKNOWN', retry_held INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS incidents(
 id TEXT PRIMARY KEY, tenant TEXT NOT NULL, order_id TEXT NOT NULL, operation_id TEXT UNIQUE NOT NULL,
 state TEXT NOT NULL, reason TEXT, seq INTEGER NOT NULL DEFAULT 0, created_at REAL NOT NULL,
 mandate_id TEXT NOT NULL, lease_owner TEXT, lease_until REAL NOT NULL DEFAULT 0,
 fence INTEGER NOT NULL DEFAULT 0, calls INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS mandates(
 id TEXT PRIMARY KEY, incident_id TEXT UNIQUE NOT NULL, tenant TEXT NOT NULL, principal TEXT NOT NULL,
 objective TEXT NOT NULL, phase TEXT NOT NULL, epoch INTEGER NOT NULL, revision INTEGER NOT NULL,
 expires_at REAL NOT NULL, revoked INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS evidence(
 id TEXT PRIMARY KEY, incident_id TEXT NOT NULL, digest TEXT UNIQUE NOT NULL,
 body TEXT NOT NULL, expires_at REAL NOT NULL, source TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS permits(
 id TEXT PRIMARY KEY, incident_id TEXT NOT NULL, evidence_id TEXT NOT NULL,
 evidence_hash TEXT NOT NULL, order_version INTEGER NOT NULL, epoch INTEGER NOT NULL,
 fence INTEGER NOT NULL, revision INTEGER NOT NULL, expires_at REAL NOT NULL,
 consumed_at REAL, action_id TEXT UNIQUE);
CREATE TABLE IF NOT EXISTS actions(
 id TEXT PRIMARY KEY, incident_id TEXT NOT NULL, operation_id TEXT UNIQUE NOT NULL,
 effect_key TEXT UNIQUE NOT NULL, receipt TEXT NOT NULL, committed_at REAL NOT NULL);
CREATE TABLE IF NOT EXISTS events(
 incident_id TEXT NOT NULL, seq INTEGER NOT NULL, tenant TEXT NOT NULL, ts REAL NOT NULL,
 source TEXT NOT NULL, type TEXT NOT NULL, payload TEXT NOT NULL,
 PRIMARY KEY(incident_id,seq));
CREATE TABLE IF NOT EXISTS retry_jobs(
 operation_id TEXT PRIMARY KEY, incident_id TEXT NOT NULL, state TEXT NOT NULL DEFAULT 'SCHEDULED');
