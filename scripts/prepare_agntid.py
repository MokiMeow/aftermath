"""Pass only the owned backend credential to the dedicated runtime, without printing it."""

import argparse
import os
import shutil
import subprocess
from pathlib import Path

from aftermath.config import load, restrict_runtime_worker


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--runtime", type=Path, required=True)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    runtime = args.runtime.resolve()
    restrict_runtime_worker(runtime)
    worker = load(runtime / "worker.json")
    environment = os.environ.copy()
    environment["AFTERMATH_MCP_TOKEN"] = worker["token"]
    docker = shutil.which("docker")
    if docker is None:
        raise RuntimeError("Docker CLI is unavailable")
    subprocess.run([docker, "compose", "-p", "aftermath-agntid", "-f", str(root / "docker-compose.agntid.yml"),  # noqa: S603
                    "up", "-d", "achr-runtime"], cwd=root, env=environment, check=True)
    print("Dedicated runtime started. Backend credential value was not displayed. Complete bootstrap locally.")


if __name__ == "__main__":
    main()
