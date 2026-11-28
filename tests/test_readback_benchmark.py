from contextlib import asynccontextmanager
from copy import deepcopy
from types import SimpleNamespace

import pytest


def test_readback_state_check_accepts_only_expected_audit_sequence_changes():
    from scripts.run_readback_benchmark import unchanged_business

    before = {"incident": {"id": "inc_owned", "seq": 3, "state": "DETECTED"}, "cursor": 3,
        "order": {"quantity": 500}, "mandate": {"objective": "READ_ONLY_AUDIT"}, "actions": []}
    after = deepcopy(before)
    after["cursor"] += 6
    after["incident"]["seq"] += 6
    assert unchanged_business(before, after, 6)
    assert not unchanged_business(before, after, 5)
    after["order"]["quantity"] = 999
    assert not unchanged_business(before, after, 6)


@pytest.mark.asyncio
async def test_comparison_preserves_three_fresh_reads_with_fewer_session_initializations(monkeypatch):
    from scripts import run_readback_benchmark as module

    observed = {"initializations": 0, "reads": 0, "calls": []}

    @asynccontextmanager
    async def transport(*args):
        yield None, None, None

    class Session:
        def __init__(self, *args):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            pass

        async def initialize(self):
            observed["initializations"] += 1

        async def call_tool(self, name, arguments):
            observed["calls"].append((name, arguments))
            observed["reads"] += 1
            return SimpleNamespace(isError=False, structuredContent={"ok": True, "result": {"read": observed["reads"]}})

    monkeypatch.setattr(module, "transport", transport)
    monkeypatch.setattr(module, "ClientSession", Session)
    config = {"url": "http://127.0.0.1:8414", "token": "synthetic-only"}
    legacy = await module.sample(config, "inc_owned", reuse=False)
    improved = await module.sample(config, "inc_owned", reuse=True)
    assert legacy["initializations"] == 3 and improved["initializations"] == 1
    assert [row["read"] for row in legacy["readings"]] == [1, 2, 3]
    assert [row["read"] for row in improved["readings"]] == [4, 5, 6]
    assert observed["initializations"] == 4
    assert observed["calls"] == [("get_recovery_checkpoint", {"incident_id": "inc_owned"})] * 6
