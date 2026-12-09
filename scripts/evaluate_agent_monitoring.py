"""Evaluate deterministic read-only monitoring against Golden Tasks."""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Sequence
from pathlib import Path

from qa_core.agent_monitoring import evaluate_golden_tasks, load_golden_tasks

PROJECT_ROOT = Path(__file__).resolve().parents[1]


def parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    """Parse Golden Task and output paths."""

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--tasks",
        type=Path,
        default=PROJECT_ROOT / "ai" / "evals" / "golden_tasks" / "monitoring.yaml",
    )
    parser.add_argument(
        "--output-root",
        type=Path,
        default=PROJECT_ROOT / "ai" / "eval-runs",
    )
    return parser.parse_args(argv)


def main(argv: Sequence[str] | None = None) -> int:
    """Execute every Golden Task and print aggregate metrics."""

    args = parse_args(argv)
    task_set = load_golden_tasks(args.tasks)
    report = evaluate_golden_tasks(
        task_set=task_set,
        project_root=PROJECT_ROOT,
        output_root=args.output_root,
    )
    print(json.dumps(report.model_dump(mode="json"), indent=2, sort_keys=True))
    return 0 if report.accuracy >= 0.9 else 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
