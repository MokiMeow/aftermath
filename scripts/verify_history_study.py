"""Independently recompute the published bounded history coverage and outcomes."""

import argparse
import hashlib
import json
from pathlib import Path

from aftermath.history_checks import HistoryViolation, verify_report


def verify(path, source_root=None):
    report = json.loads(path.read_text(encoding="utf-8"))
    manifest = json.loads(path.with_suffix(".manifest.json").read_text(encoding="utf-8"))
    if report["manifest"] != manifest:
        raise HistoryViolation("Preregistration differs from report")
    source = manifest["source"]
    combined = hashlib.sha256("\n".join(f"{name}:{value}" for name, value in source["files"].items()).encode()).hexdigest()
    if combined != source["source_digest"] or manifest["harness_sha256"] != source["files"]["aftermath/history_checks.py"]:
        raise HistoryViolation("Source receipt mismatch")
    if source_root is not None:
        root = source_root.resolve()
        for name, digest in source["files"].items():
            file = (root / name).resolve()
            if not file.is_relative_to(root) or hashlib.sha256(file.read_bytes()).hexdigest() != digest:
                raise HistoryViolation("Collection source does not match supplied checkout")
    return verify_report(report)

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--report", type=Path, required=True)
    parser.add_argument("--source-root", type=Path)
    args = parser.parse_args()
    print(json.dumps(verify(args.report, args.source_root)))
