-- Track original remote dispatch separately from the local recovery effect.
CREATE TABLE IF NOT EXISTS remote_dispatches(
 operation_id TEXT PRIMARY KEY, incident_id TEXT UNIQUE NOT NULL, tenant TEXT NOT NULL,
 outcome TEXT NOT NULL, in_flight INTEGER NOT NULL DEFAULT 0,
 dispatched_at REAL NOT NULL, observed_at REAL);
CREATE TABLE IF NOT EXISTS incident_faults(
 incident_id TEXT PRIMARY KEY, fixture_case TEXT NOT NULL, repair_ack_losses INTEGER NOT NULL DEFAULT 0);
INSERT OR IGNORE INTO remote_dispatches(operation_id,incident_id,tenant,outcome,dispatched_at)
 SELECT i.operation_id,i.id,i.tenant,
 CASE WHEN o.acceptance='ACCEPTED_AT' THEN 'ACCEPTED_HISTORICALLY' ELSE 'UNKNOWN_REMOTE_OUTCOME' END,
 i.created_at FROM incidents i JOIN orders o ON o.id=i.order_id;
