import asyncio
import csv
import io
import os
import shutil
import signal
import subprocess
from pathlib import Path

import pytest


def running(pid):
    if os.name == "nt":
        program = str(Path(os.environ["SystemRoot"]) / "System32/tasklist.exe")
        probe = subprocess.run([program, "/FI", f"PID eq {pid}", "/FO", "CSV", "/NH"],  # noqa: S603
            capture_output=True, text=True, timeout=5)
        return any(len(row) > 1 and row[1] == str(pid) for row in csv.reader(io.StringIO(probe.stdout)))
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    return True


@pytest.mark.asyncio
async def test_model_timeout_reaps_owned_launcher_descendant(tmp_path, monkeypatch):
    import aftermath.model_planner as module

    node = shutil.which("node")
    assert node, "The connected-model process test requires the installed Node runtime"
    marker = tmp_path / "owned-child.pid"
    launcher = tmp_path / "node_modules/@openai/codex/bin/codex.js"
    launcher.parent.mkdir(parents=True)
    import json

    launcher.write_text("const {spawn}=require('node:child_process');"
        "const child=spawn(process.execPath,['-e','setInterval(()=>{},1000)'],{stdio:'ignore',windowsHide:true});"
        "require('node:fs').writeFileSync(" + json.dumps(str(marker)) + ",String(child.pid));"
        "setInterval(()=>{},1000);", encoding="utf-8")
    monkeypatch.setattr(module.shutil, "which", lambda name: node if name == "node" else str(tmp_path / "codex"))
    monkeypatch.setattr(module, "MODEL_TIMEOUT_SECONDS", 1)
    pid = None
    request = asyncio.create_task(module.codex_proposal("Return the typed proposal only", "inc_owned", tmp_path / "runs"))
    try:
        async with asyncio.timeout(5):
            while not marker.exists():
                await asyncio.sleep(0.01)
        pid = int(marker.read_text(encoding="utf-8"))
        assert running(pid), "The fixture descendant did not start"
        with pytest.raises(RuntimeError, match="CONNECTED_MODEL_TIMEOUT"):
            await request
        for _ in range(10):
            if not running(pid):
                break
            await asyncio.sleep(0.05)
        assert not running(pid), "A timed-out model left its owned descendant running"
    finally:
        if not request.done():
            request.cancel()
        await asyncio.gather(request, return_exceptions=True)
        if pid is None and marker.exists():
            pid = int(marker.read_text(encoding="utf-8"))
        if pid and running(pid):
            if os.name == "nt":
                program = str(Path(os.environ["SystemRoot"]) / "System32/taskkill.exe")
                subprocess.run([program, "/PID", str(pid), "/T", "/F"],  # noqa: S603
                    capture_output=True, timeout=10, check=False)
            else:
                os.kill(pid, signal.SIGKILL)
