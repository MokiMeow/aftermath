"""Execute one trusted job against an already prepared protected runtime."""

import argparse
import asyncio
import json
from pathlib import Path

from aftermath.config import load
from aftermath.delegation import run_delegated_recovery


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--runtime", type=Path, required=True)
    parser.add_argument("--incident", required=True)
    parser.add_argument("--objective", choices=["READ_ONLY_AUDIT", "RECOVER_HISTORICAL_ACK"], required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error("Choose a new output path; previous evidence is preserved")
    result = asyncio.run(run_delegated_recovery(load(args.runtime / "worker.json"), args.incident, args.objective))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2), encoding="utf-8", newline="")
    print(json.dumps({"state": result["state"], "task_completed": result["task_completed"], "output": str(args.output)}))


if __name__ == "__main__":
    main()
