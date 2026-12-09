"""Run one event-triggered or scheduled read-only monitoring workflow."""

from __future__ import annotations

import argparse
import json
import sys
import time
from collections.abc import Sequence
from pathlib import Path

from qa_core.agent_monitoring import (
    MonitorEvent,
    build_weekly_maintenance_event,
    run_monitoring,
)
from qa_core.agent_monitoring.runner import failed_run

PROJECT_ROOT = Path(__file__).resolve().parents[1]


def parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    """Parse event-file or weekly-scan inputs."""

    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--event", type=Path, help="JSON file containing a MonitorEvent")
    source.add_argument(
        "--scan-weekly",
        action="store_true",
        help="build an event from recent weekly report status headers",
    )
    parser.add_argument("--reports-directory", default="reports/weekly")
    parser.add_argument("--max-reports", type=int, default=4)
    parser.add_argument("--runs-root", type=Path, default=PROJECT_ROOT / "ai" / "runs")
    parser.add_argument("--run-id")
    parser.add_argument("--trigger-source", default="manual")
    return parser.parse_args(argv)


def main(argv: Sequence[str] | None = None) -> int:
    """Load or build one event, execute it, and print the structured result."""

    args = parse_args(argv)
    if args.event is not None:
        event = MonitorEvent.model_validate_json(args.event.read_text(encoding="utf-8"))
    else:
        event = build_weekly_maintenance_event(
            project_root=PROJECT_ROOT,
            reports_directory=args.reports_directory,
            max_reports=args.max_reports,
            trigger_source=args.trigger_source,
        )

    started = time.perf_counter()
    try:
        run = run_monitoring(
            event,
            project_root=PROJECT_ROOT,
            runs_root=args.runs_root,
            run_id=args.run_id,
        )
    except Exception as exc:
        failed_id = args.run_id or f"monitor-failed-{int(time.time())}"
        run = failed_run(
            event=event,
            runs_root=args.runs_root.resolve(),
            run_id=failed_id,
            error_type=type(exc).__name__,
            started=started,
        )
        print(json.dumps(run.model_dump(mode="json"), indent=2, sort_keys=True))
        return 2

    print(json.dumps(run.model_dump(mode="json"), indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
