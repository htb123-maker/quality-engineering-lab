"""Fetch read-only GitHub defect evidence and build lifecycle metrics."""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path

from qa_core.reporting.defect_metrics import (
    build_report,
    fetch_issue_evidence,
    load_defect_tracking,
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--config",
        type=Path,
        default=Path("configs/defect-tracking.yaml"),
    )
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--evidence-dir", type=Path, required=True)
    parser.add_argument("--fail-on-incomplete", action="store_true")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    token = os.getenv("GITHUB_TOKEN", "").strip()
    if not token:
        raise SystemExit("GITHUB_TOKEN is required for read-only issue evidence")
    config = load_defect_tracking(args.config)
    facts = fetch_issue_evidence(
        config,
        token=token,
        evidence_dir=args.evidence_dir,
    )
    report = build_report(config, facts)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(report, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    print(
        f"defect metrics status={report['status']} "
        f"issues={len(facts)} mttr_hours={report['metrics']['mttr_hours']}"
    )
    if args.fail_on_incomplete and report["status"] != "PASS":
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
