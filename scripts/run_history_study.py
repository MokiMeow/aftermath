"""Run the bounded real-SQLite ordering study without model or runtime access."""

import argparse
from pathlib import Path

from aftermath.history_checks import run

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--workspace", type=Path, default=Path(".runtime-history-fixtures"))
    parser.add_argument("--limit", type=int)
    args = parser.parse_args()
    run(args.output, args.workspace, args.limit)
