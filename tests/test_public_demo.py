"""Static public replay is separate from real authenticated execution."""

import importlib.util
import json
from pathlib import Path


def test_public_demo_contains_only_captured_browser_local_records(tmp_path):
    root = Path(__file__).resolve().parents[1]
    spec = importlib.util.spec_from_file_location("build_public_demo", root / "scripts/build_public_demo.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    payload = module.build(tmp_path / "site")
    assert payload["mode"] == "RECORDED_DEMO"
    assert payload["new_external_effects"] == 0
    assert len(payload["cases"]) == 16
    assert len(payload["intent_pair"]["outcomes"]) == 2
    denied,allowed=payload["intent_pair"]["outcomes"]
    assert denied["actual_effect"]["new_buyer_actions"] == 0
    assert denied["client_observed"]["runtime_payload"]["__agntid_execution_flow"]["final_outcome"] == "denied"
    assert denied["client_observed"]["runtime_payload"]["__agntid_execution_flow"]["error_code"] == "TOOL_NOT_RELEVANT"
    assert denied["client_observed"]["presentation_normalization"] == "PARSED_CAPTURED_NATIVE_ERROR_JSON"
    assert denied["client_observed"]["runtime_payload"]["recorded_original_runtime_text"]
    assert allowed["actual_effect"]["new_buyer_actions"] == 1
    assert allowed["client_observed"]["runtime_payload"]["__agntid_execution_flow"]["final_outcome"] == "success"
    assert payload["cases"]["lost_ack"]["snapshot"]["incident"]["state"] == "RECOVERED"
    content = json.dumps(payload)
    for forbidden in ('"token":', '"tokens":', '"private_key":', '"operator":'):
        assert forbidden not in content
    index = (tmp_path / "site/index.html").read_text(encoding="utf-8")
    assert "/demo-config.js" in index
    assert "AFTERMATH_PUBLIC_DEMO=true" in (tmp_path / "site/demo-config.js").read_text(encoding="utf-8")
    assert index.index("demo-client.js") < index.index("app.js")
    assert not list((tmp_path / "site").rglob("*.key"))
    script = (root / "aftermath/static/demo-client.js").read_text(encoding="utf-8")
    assert "get('demo') === '1'" in script
    assert "RECORDED DEMO" in script
    assert "Public demo actions change browser memory only." in script
    assert "No live service, database or credential is connected" in script
    policy=json.loads((tmp_path / "site/vercel.json").read_text(encoding="utf-8"))
    assert any("script-src 'self'" in header["value"] for header in policy["headers"][0]["headers"])
