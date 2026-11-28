"""Local lifecycle commands. Owned child processes are always reaped."""

import argparse
import asyncio
import json
import os
import subprocess
import sys
import time
from contextlib import contextmanager
from pathlib import Path
from urllib.parse import urlsplit

import httpx

from aftermath.agntid_runtime import validate_profile
from aftermath.config import initialize, load, restrict_runtime_worker


def child_environment():
    allowed = {"SYSTEMROOT", "WINDIR", "PATH", "TEMP", "TMP", "USERPROFILE", "LOCALAPPDATA", "APPDATA",
               "COMSPEC", "PATHEXT", "PROGRAMFILES", "PROGRAMFILES(X86)", "PLAYWRIGHT_BROWSERS_PATH"}
    return {k: v for k, v in os.environ.items() if k.upper() in allowed} | {"PYTHONUTF8": "1"}


@contextmanager
def stack(root: Path):
    configs = {name: load(root / f"{name}.json") for name in ("supplier", "warehouse", "buyer", "gateway", "console")}
    processes = []
    logs = []
    try:
        for name in configs:
            # Retain only OS necessities; do not inherit unrelated provider/service credentials.
            child_env = child_environment()
            if name == "console":
                profile = load(root / "worker.json").get("agntid", {})
                credential_name = profile.get("token_environment")
                if credential_name and credential_name in os.environ:
                    child_env[credential_name] = os.environ[credential_name]
            handle = (root / f"{name}.log").open("a", encoding="utf-8")
            logs.append(handle)
            process = subprocess.Popen(  # noqa: S603
                [sys.executable, "-m", "aftermath", "service", name, "--runtime", str(root)],
                env=child_env, stdout=handle, stderr=handle, cwd=Path(__file__).resolve().parents[1])
            processes.append(process)
            deadline = time.monotonic() + 25
            with httpx.Client(timeout=1, trust_env=False) as client:
                while True:
                    if process.poll() is not None:
                        raise RuntimeError(f"{name} exited; inspect its local runtime log")
                    try:
                        response = client.get(configs[name]["urls"][name] + "/health")
                        if response.status_code == 200:
                            break
                    except httpx.RequestError:
                        pass
                    if time.monotonic() > deadline:
                        raise RuntimeError(f"{name} did not become healthy")
                    time.sleep(0.1)
        yield configs
    finally:
        for process in reversed(processes):
            if process.poll() is None:
                process.terminate()
        for process in processes:
            try:
                process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait(timeout=5)
        for handle in logs:
            handle.close()


async def demo(root, case, output):
    from aftermath.worker import run_recovery

    config = load(root / "console.json")
    async with httpx.AsyncClient(timeout=20, trust_env=False) as client:
        response = await client.post(config["urls"]["buyer"] + "/fixture/scenarios", json={"case": case},
            headers={"Authorization": "Bearer " + config["tokens"]["fixture"]})
        response.raise_for_status()
        fixture = response.json()
        result = await run_recovery(load(root / "worker.json"), fixture["incident_id"])
        admission = await client.post(config["urls"]["buyer"] + f"/fixture/retry-admission/{fixture['incident_id']}",
            headers={"Authorization": "Bearer " + config["tokens"]["fixture"]})
        admission.raise_for_status()
        snapshot = await client.get(config["urls"]["buyer"] + "/control/incidents/" + fixture["incident_id"],
            headers={"Authorization": "Bearer " + config["tokens"]["control"]})
        snapshot.raise_for_status()
        events = await client.get(config["urls"]["buyer"] + f"/control/incidents/{fixture['incident_id']}/events",
            headers={"Authorization": "Bearer " + config["tokens"]["control"]})
        oracle = await client.get(config["urls"]["supplier"] + "/fixture/oracle/" + fixture["operation_id"],
            headers={"Authorization": "Bearer " + config["tokens"]["fixture"]})
        report = {"fixture": fixture, "worker": result, "snapshot": snapshot.json(), "events": events.json(),
                  "oracle": oracle.json(), "retry_admission": admission.json(),
                  "vendor": {"status": ("CLIENT_OBSERVED" if result["mode"] != "LOCAL_POLICY_NOT_AGNTID"
                                         else "NOT_CONFIGURED"), "audit": "NOT_IMPORTED", "decisions": []}}
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8", newline="")
        print(json.dumps({"state": result["state"], "mode": result["mode"], "trace_file": str(output),
                          "supplier_operation_count": report["oracle"]["operation_count"]}))
        return report


def main():
    parser = argparse.ArgumentParser(description="Aftermath owned local sandbox")
    parser.add_argument("command", choices=["init", "serve", "demo", "service", "lab", "benchmark", "recover"])
    parser.add_argument("service_name", nargs="?")
    parser.add_argument("--runtime", type=Path, default=Path(".runtime"))
    parser.add_argument("--mode", choices=["local", "protected"], default="protected")
    parser.add_argument("--case", default="lost_ack")
    parser.add_argument("--incident")
    parser.add_argument("--base-port", type=int, default=8410)
    parser.add_argument("--output", type=Path, default=Path("traces/latest.json"))
    parser.add_argument("--agntid-profile", type=Path)
    args = parser.parse_args()
    root = args.runtime.resolve()
    if args.command == "init":
        urls = initialize(root, args.base_port)
        print(json.dumps({"initialized": str(root), "console": urls["console"],
                          "credential_file": str(root / "operator-token"), "credential_values": "NOT_PRINTED"}))
        return
    if args.command == "service":
        import uvicorn

        from aftermath.console import console_app
        from aftermath.gateway import gateway_app
        from aftermath.services import buyer_app, supplier_app, warehouse_app

        factories = {"buyer": buyer_app, "supplier": supplier_app, "warehouse": warehouse_app,
                     "gateway": gateway_app, "console": console_app}
        if args.service_name not in factories:
            parser.error("Unknown service")
        config = load(root / f"{args.service_name}.json")
        port = urlsplit(config["urls"][args.service_name]).port
        uvicorn.run(factories[args.service_name](config), host="127.0.0.1", port=port,
                    access_log=False, log_level="warning")
        return
    if args.mode == "protected" and not args.agntid_profile:
        parser.exit(2, "PROTECTED_MODE_BLOCKED: An explicit verified runtime profile is required. No fallback.\n")
    if args.mode == "local" and args.agntid_profile:
        parser.error("An AgntID profile requires explicit protected mode")
    if not (root / "console.json").exists():
        initialize(root, args.base_port)
    if args.agntid_profile:
        profile = validate_profile(json.loads(args.agntid_profile.read_text(encoding="utf-8")))
        worker_path = root / "worker.json"
        worker_config = load(worker_path)
        if profile.get("strategy") == "workflow":
            if args.command == "recover" and worker_config.get("credential_scope") != "WORKFLOW_ONLY":
                parser.error("Prepare the scoped runtime and restart its stack before protected recovery")
            if args.command != "recover":
                restrict_runtime_worker(root)
                worker_config = load(worker_path)
        worker_path.write_text(json.dumps(worker_config | {"agntid": profile}, indent=2),
                               encoding="utf-8", newline="")
    elif (load(root / "worker.json").get("agntid")
          or load(root / "worker.json").get("credential_scope") == "WORKFLOW_ONLY"):
        parser.error("This runtime has an AgntID route. Use protected mode and its explicit profile.")
    if args.command == "recover":
        from aftermath.worker import run_recovery
        if not args.incident:
            parser.error("recover requires --incident and an already running local stack")
        result = asyncio.run(run_recovery(load(root / "worker.json"), args.incident))
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8", newline="")
        print(json.dumps({"state": result["state"], "mode": result["mode"], "trace_file": str(args.output)}))
        return
    with stack(root):
        if args.command == "serve":
            route = "AGNTID ROUTE CONFIGURED" if args.agntid_profile else "LOCAL POLICY, NOT AGNTID"
            print(f"{route}. Console: {load(root / 'console.json')['urls']['console']}")
            print("Use the locally generated operator-token file to sign in. Ctrl+C stops owned services.")
            try:
                while True:
                    time.sleep(0.5)
            except KeyboardInterrupt:
                pass
        elif args.command == "demo":
            asyncio.run(demo(root, args.case, args.output))
        elif args.command == "lab":
            if args.agntid_profile:
                from aftermath.runtime_experiments import run_runtime_intent_pair

                report = asyncio.run(run_runtime_intent_pair(load(root / "console.json")))
            else:
                from aftermath.worker import run_intent_pair

                report = asyncio.run(run_intent_pair(load(root / "console.json")))
            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8", newline="")
            print(f"{report['mode']} forced-call observations saved to {args.output}")
        else:
            from aftermath.benchmarks import benchmark
            asyncio.run(benchmark(root, args.output))


if __name__ == "__main__":
    main()
