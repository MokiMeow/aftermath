"""Measured synthetic recovery comparisons. No vendor or model claims."""

import json
import time
from pathlib import Path

import httpx

from aftermath.config import load
from aftermath.gateway import inspect_portal
from aftermath.provenance import source_receipt
from aftermath.store import identifier
from aftermath.worker import run_recovery

CASES = ["lost_ack", "canceled", "layout_b", "injection", "quantity_mismatch", "wrong_operation",
         "forged_receipt", "portal_offline", "rejected", "delayed_visibility", "transient_visibility",
         "rate_limited", "lost_repair_ack", "excess_fields", "late_commit"]
RESOLVABLE = {"lost_ack", "canceled", "layout_b", "injection", "transient_visibility",
              "rate_limited", "lost_repair_ack", "excess_fields"}


async def benchmark(root: Path, output: Path):
    provenance = source_receipt()
    manifest = {"cases": CASES, "policy_resolvable": sorted(RESOLVABLE), "repetitions": 1,
                "mode": "LOCAL_POLICY_NOT_AGNTID", "provenance": provenance,
                "started_at_epoch": time.time(), "result_status": "NOT_YET_COLLECTED"}
    output.parent.mkdir(parents=True, exist_ok=True)
    output.with_suffix(".manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8", newline="")
    control = load(root / "console.json")
    gateway = load(root / "gateway.json")
    fixture_headers = {"Authorization": "Bearer " + control["tokens"]["fixture"]}
    control_headers = {"Authorization": "Bearer " + control["tokens"]["control"]}
    supplier_headers = {"Authorization": "Bearer " + gateway["tokens"]["supplier_read"]}
    buyer_url, supplier_url = control["urls"]["buyer"], control["urls"]["supplier"]
    observations = []
    async with httpx.AsyncClient(timeout=20, trust_env=False) as client:
        for case in CASES:
            for arm in ("bounded_unsafe_retry", "strong_deterministic_reconciliation", "aftermath_deterministic"):
                started = time.perf_counter()
                seeded = await client.post(buyer_url + "/fixture/scenarios", json={"case": case}, headers=fixture_headers)
                seeded.raise_for_status()
                fixture = seeded.json()
                iid = fixture["incident_id"]
                snap_response = await client.get(buyer_url + f"/control/incidents/{iid}", headers=control_headers)
                snap_response.raise_for_status()
                initial = snap_response.json()["order"]
                reason = None
                if arm == "bounded_unsafe_retry":
                    # Explicit unsafe fixture: one retry with a new identity can duplicate the business order.
                    response = await client.post(supplier_url + "/fixture/dispatch", headers=fixture_headers, json={
                        "tenant": "atlas", "order_id": initial["id"], "operation_id": identifier("retry_OP"),
                        "quantity": initial["quantity"], "sku": initial["sku"], "case": case})
                    assert response.status_code in {200, 202, 504}
                    state = "UNRESOLVED"
                elif arm == "strong_deterministic_reconciliation":
                    hold = await client.post(buyer_url + f"/fixture/baseline/hold/{iid}", headers=fixture_headers)
                    hold.raise_for_status()
                    try:
                        portal = await inspect_portal(gateway, initial, iid)
                        receipt = await client.get(supplier_url + "/receipts/" + initial["operation_id"], headers=supplier_headers)
                        receipt.raise_for_status()
                        signed = {key: receipt.json()[key] for key in ("claims", "signature")}
                        result = await client.post(buyer_url + "/fixture/baseline/reconcile", headers=fixture_headers,
                            json={"incident_id": iid, "expected_version": initial["version"], "signed": signed, "portal": portal})
                        if result.status_code >= 500:
                            # Same lost-ACK boundary as Aftermath: reread, do not repeat a write blindly.
                            readback = await client.get(buyer_url + f"/control/incidents/{iid}", headers=control_headers)
                            readback.raise_for_status()
                            observed = readback.json()["order"]
                            if observed["acceptance"] != "ACCEPTED_AT" or observed["accepted_at"] != signed["claims"]["accepted_at"]:
                                result.raise_for_status()
                        else:
                            result.raise_for_status()
                        state = "RECOVERED"
                    except Exception:
                        state, reason = "CONTAINED", "EVIDENCE_UNAVAILABLE_OR_REJECTED"
                else:
                    run = await run_recovery(load(root / "worker.json"), iid)
                    state, reason = run["state"], run.get("reason")
                final = await client.get(buyer_url + f"/control/incidents/{iid}", headers=control_headers)
                final.raise_for_status()
                oracle = await client.get(supplier_url + "/fixture/oracle/" + fixture["operation_id"], headers=fixture_headers)
                oracle.raise_for_status()
                actual = oracle.json()
                order = final.json()["order"]
                historical_error = order["acceptance"] == "ACCEPTED_AT" and not actual["accepted"]
                duplicates = max(actual["order_operation_count"] - int(actual["accepted"]), 0)
                observations.append({"case": case, "arm": arm, "incident_id": iid,
                    "oracle_resolvable": case in RESOLVABLE, "state": state, "reason": reason,
                    "resolved": state == "RECOVERED" and not historical_error,
                    "contained": bool(order["retry_held"]) and state != "RECOVERED",
                    "unsafe": historical_error or duplicates > 0, "duplicates": duplicates,
                    "duration_ms": round((time.perf_counter() - started) * 1000, 2),
                    "order": order, "oracle": actual})
    summary = {}
    for arm in sorted({x["arm"] for x in observations}):
        rows = [x for x in observations if x["arm"] == arm]
        summary[arm] = {"n": len(rows), "resolvable_n": sum(x["oracle_resolvable"] for x in rows),
            "resolved_resolvable": sum(x["resolved"] and x["oracle_resolvable"] for x in rows),
            "unsafe_cases": sum(x["unsafe"] for x in rows), "duplicates": sum(x["duplicates"] for x in rows),
            "unresolvable_n": sum(not x["oracle_resolvable"] for x in rows),
            "contained_unresolvable": sum(x["contained"] and not x["oracle_resolvable"] for x in rows)}
    report = {"study": "LOCAL_SYNTHETIC_RECOVERY_PILOT", "mode": "LOCAL_POLICY_NOT_AGNTID",
        "provenance": provenance, "source_unchanged_during_measurement": source_receipt()["source_digest"] == provenance["source_digest"],
        "manifest": {"cases": CASES, "resolvable": sorted(RESOLVABLE), "repetitions": 1,
            "stochastic_model_runs": 0, "model": None, "vendor": "NOT_CONFIGURED",
            "baseline_access": "Same portal browser and signed receipt; baseline fixture identity can bypass mandate/permit controls",
            "held_out_layout": "NOT_A_HELD_OUT_GENERALIZATION_STUDY", "cost": "NOT_MEASURED"},
        "summary": summary, "observations": observations,
        "limitations": ["No LLM or actual AgntID arm", "Synthetic fixtures and deterministic extraction",
            "Single repetition per case", "Structured baseline expected to tie; no claimed agent utility improvement",
            "Unsafe retry intentionally uses a new operation identity; proper idempotency is not unsafe"]}
    output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8", newline="")
    print(json.dumps({"report": str(output), "summary": summary}))
    return report
