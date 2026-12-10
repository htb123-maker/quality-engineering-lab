"""Run evidence-cited LLM analysis over one deterministic monitor report."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from ai.agents.controlled_llm import (  # noqa: E402
    MonitorReport,
    run_controlled_analysis,
    write_analysis_record,
)
from ai.agents.provider_contracts import ProviderConfigurationError  # noqa: E402
from ai.agents.provider_factory import create_analysis_provider  # noqa: E402


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--report", type=Path, required=True)
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("artifacts/ai/week38/controlled-analysis.json"),
    )
    parser.add_argument(
        "--provider",
        choices=("auto", "openai", "gemini", "compatible", "codex", "none"),
        default="auto",
        help="auto prefers API providers; codex uses the local authenticated CLI",
    )
    parser.add_argument("--require-provider", action="store_true")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    report = MonitorReport.model_validate_json(
        args.report.read_text(encoding="utf-8")
    )
    provider = None
    try:
        provider = create_analysis_provider(args.provider)
        record = run_controlled_analysis(report, provider)
    except ProviderConfigurationError as exc:
        record = run_controlled_analysis(report, None)
        record["reason"] = str(exc)
    finally:
        if provider is not None:
            provider.close()

    write_analysis_record(record, args.output)
    print(
        json.dumps(
            {
                "status": record["status"],
                "final_outcome": record["final_outcome"],
                "reason": record.get("reason"),
                "output": str(args.output),
            },
            sort_keys=True,
        )
    )
    if args.require_provider and record["status"] != "PASS":
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
