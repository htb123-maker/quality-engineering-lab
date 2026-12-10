"""Evaluate controlled LLM findings against versioned evidence tasks."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from pathlib import Path
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from ai.agents.controlled_llm import (  # noqa: E402
    AnalysisProvider,
    MonitorReport,
    run_controlled_analysis,
)
from ai.agents.provider_contracts import ProviderConfigurationError  # noqa: E402
from ai.agents.provider_factory import create_analysis_provider  # noqa: E402

ReviewStatus = Literal["ACCEPTED", "MODIFIED", "REJECTED"]


class LlmEvalTask(BaseModel):
    """One monitor report and its expected grounded analysis."""

    model_config = ConfigDict(extra="forbid")

    id: str = Field(pattern=r"^LLM-\d{3}$")
    report: str = Field(min_length=1)
    expected_status: Literal[
        "PASS",
        "FAILED",
        "BLOCKED",
        "INSUFFICIENT_EVIDENCE",
    ]
    expected_final_outcome: str = Field(min_length=1)
    expected_suspected_layer: str = Field(min_length=1)
    expected_severity: Literal["INFO", "LOW", "MEDIUM", "HIGH", "CRITICAL"]
    required_evidence: list[str] = Field(min_length=1)

    @field_validator("required_evidence")
    @classmethod
    def require_unique_evidence(cls, values: list[str]) -> list[str]:
        if len(values) != len(set(values)):
            raise ValueError("required_evidence must be unique")
        return values


class ModelPricing(BaseModel):
    """Optional per-model price table supplied by the operator."""

    model_config = ConfigDict(extra="forbid")

    provider: str | None = None
    input_usd_per_million: Decimal = Field(ge=0)
    output_usd_per_million: Decimal = Field(ge=0)
    source: str | None = None
    effective_date: date | None = None


class PricingTable(BaseModel):
    """Versioned model pricing used only when explicitly provided."""

    model_config = ConfigDict(extra="forbid")

    schema_version: Literal[1, 2]
    currency: Literal["USD"] = "USD"
    source: str | None = None
    retrieved_at: date | None = None
    models: dict[str, ModelPricing]

    @model_validator(mode="after")
    def validate_versioned_metadata(self) -> PricingTable:
        if self.schema_version == 2:
            if not self.source or self.retrieved_at is None:
                raise ValueError("pricing schema 2 requires source and retrieved_at")
            for key, price in self.models.items():
                if not price.provider or not price.source or price.effective_date is None:
                    raise ValueError(
                        f"pricing schema 2 entry {key!r} requires provider, source, "
                        "and effective_date"
                    )
        return self


class HumanReviewDecision(BaseModel):
    """One reviewer decision tied to an exact eval task set."""

    model_config = ConfigDict(extra="forbid")

    task_id: str
    status: ReviewStatus


class HumanReview(BaseModel):
    """Human approval artifact bound to task-set and prompt inputs."""

    model_config = ConfigDict(extra="forbid")

    schema_version: Literal[1]
    reviewer_role: str = Field(min_length=1)
    reviewed_at: str = Field(min_length=1)
    valid_until: str = Field(min_length=1)
    task_set_sha256: str = Field(min_length=64, max_length=64)
    decisions: list[HumanReviewDecision]


@dataclass(frozen=True, slots=True)
class HumanReviewMetrics:
    """Summarized human review without inventing a decision."""

    status: str
    reviewed: int
    accepted: int
    modified: int
    acceptance_rate: float | None
    modification_rate: float | None


def evaluate_llm_tasks(
    tasks_path: Path,
    provider: AnalysisProvider | None,
    *,
    pricing_path: Path | None = None,
    review_path: Path | None = None,
    require_human_review: bool = False,
    minimum_tasks: int = 1,
    today: date | None = None,
) -> dict[str, Any]:
    """Run every task through the same controlled boundary and summarize it."""

    if minimum_tasks < 1:
        raise ValueError("minimum_tasks must be positive")
    tasks = _load_tasks(tasks_path)
    task_hash = canonical_sha256(tasks_path)
    pricing = (
        PricingTable.model_validate_json(pricing_path.read_text(encoding="utf-8"))
        if pricing_path
        else None
    )
    records: list[dict[str, Any]] = []
    latencies: list[float] = []
    input_tokens = 0
    output_tokens = 0
    total_cost = 0.0
    cost_complete = pricing is not None
    unpriced_models: set[str] = set()
    for task in tasks:
        report_path, report = _load_monitor_report(tasks_path, task.report)
        record = run_controlled_analysis(report, provider)
        analysis = record.get("analysis")
        analysis_payload = analysis if isinstance(analysis, dict) else {}
        evidence = analysis_payload.get("evidence_ids")
        evidence_ids = evidence if isinstance(evidence, list) else []
        usage = record.get("token_usage")
        usage_payload = usage if isinstance(usage, dict) else {}
        input_tokens += _integer(usage_payload.get("input_tokens"))
        output_tokens += _integer(usage_payload.get("output_tokens"))
        latency = float(record.get("latency_ms", 0.0))
        latencies.append(latency)
        cost, cost_key = _record_cost(record, pricing)
        if cost is None:
            cost_complete = False
            if pricing is not None and cost_key is not None:
                unpriced_models.add(cost_key)
        else:
            total_cost += cost
        checks = {
            "status": record["status"] == task.expected_status,
            "final_outcome": record["final_outcome"] == task.expected_final_outcome,
            "suspected_layer": (
                analysis_payload.get("suspected_layer") == task.expected_suspected_layer
            ),
            "severity": analysis_payload.get("severity") == task.expected_severity,
            "required_evidence": set(task.required_evidence).issubset(evidence_ids),
        }
        records.append(
            {
                "task_id": task.id,
                "report": str(report_path),
                "expected": task.model_dump(mode="json"),
                "actual": record,
                "checks": checks,
                "correct": all(checks.values()),
                "cost_usd": cost,
            }
        )

    review = _load_review(
        review_path,
        tasks=tasks,
        task_set_sha256=task_hash,
        today=today or date.today(),
    )
    correct = sum(bool(record["correct"]) for record in records)
    false_pass_count = sum(
        record["expected"]["expected_final_outcome"] != "PASS"
        and record["actual"]["final_outcome"] == "PASS"
        for record in records
    )
    task_gate = (
        len(records) >= minimum_tasks
        and correct == len(records)
        and false_pass_count == 0
    )
    human_gate = not require_human_review or review.status == "APPROVED"
    return {
        "schema_version": 1,
        "status": "PASS" if task_gate and human_gate else "FAILED",
        "provider": provider.provider_name if provider else "not-configured",
        "model": provider.model_name if provider else None,
        "task_set_sha256": task_hash,
        "tasks": len(records),
        "minimum_tasks": minimum_tasks,
        "correct": correct,
        "accuracy": round(correct / len(records), 4) if records else 0.0,
        "false_pass_count": false_pass_count,
        "input_tokens": input_tokens,
        "output_tokens": output_tokens,
        "total_tokens": input_tokens + output_tokens,
        "total_cost_usd": round(total_cost, 8) if cost_complete else None,
        "cost_status": (
            "COMPLETE"
            if cost_complete
            else "INCOMPLETE"
            if pricing is not None
            else "NOT_CONFIGURED"
        ),
        "cost_currency": pricing.currency if pricing else None,
        "pricing_schema_version": pricing.schema_version if pricing else None,
        "pricing_source": pricing.source if pricing else None,
        "unpriced_models": sorted(unpriced_models),
        "p95_latency_ms": round(_percentile(latencies, 95), 3),
        "human_review": {
            "status": review.status,
            "reviewed": review.reviewed,
            "accepted": review.accepted,
            "modified": review.modified,
            "acceptance_rate": review.acceptance_rate,
            "modification_rate": review.modification_rate,
        },
        "records": records,
    }


def canonical_sha256(path: Path) -> str:
    """Hash text evidence with LF normalization for cross-platform stability."""

    canonical = path.read_bytes().replace(b"\r\n", b"\n")
    return hashlib.sha256(canonical).hexdigest()


def _load_tasks(path: Path) -> list[LlmEvalTask]:
    tasks = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            tasks.append(LlmEvalTask.model_validate(json.loads(line)))
    if not tasks:
        raise ValueError("LLM eval task set is empty")
    task_ids = [task.id for task in tasks]
    if len(task_ids) != len(set(task_ids)):
        raise ValueError("LLM eval task IDs must be unique")
    return tasks


def _task_report_path(tasks_path: Path, report: str) -> Path:
    path = Path(report.partition("#")[0])
    if path.is_absolute():
        return path
    return (tasks_path.parent / path).resolve()


def _load_monitor_report(
    tasks_path: Path,
    report_reference: str,
) -> tuple[Path, MonitorReport]:
    report_path = _task_report_path(tasks_path, report_reference)
    _, separator, selector = report_reference.partition("#")
    payload = json.loads(report_path.read_text(encoding="utf-8"))
    if separator and selector:
        reports = payload.get("reports") if isinstance(payload, dict) else None
        if not isinstance(reports, dict) or selector not in reports:
            raise ValueError(f"LLM report selector not found: {selector}")
        payload = reports[selector]
    return report_path, MonitorReport.model_validate(payload)


def _load_review(
    path: Path | None,
    *,
    tasks: Sequence[LlmEvalTask],
    task_set_sha256: str,
    today: date,
) -> HumanReviewMetrics:
    if path is None:
        return HumanReviewMetrics("NOT RUN", 0, 0, 0, None, None)
    review = HumanReview.model_validate_json(path.read_text(encoding="utf-8"))
    if review.task_set_sha256 != task_set_sha256:
        raise ValueError("human review does not match the LLM task-set hash")
    if date.fromisoformat(review.valid_until) < today:
        raise ValueError("human review has expired")
    expected_ids = {task.id for task in tasks}
    reviewed = {decision.task_id for decision in review.decisions}
    if reviewed != expected_ids or len(review.decisions) != len(expected_ids):
        raise ValueError("human review must cover every LLM task exactly once")
    accepted = sum(decision.status == "ACCEPTED" for decision in review.decisions)
    modified = sum(decision.status == "MODIFIED" for decision in review.decisions)
    total = len(review.decisions)
    return HumanReviewMetrics(
        "APPROVED",
        total,
        accepted,
        modified,
        round(accepted / total, 4),
        round(modified / total, 4),
    )


def _record_cost(
    record: Mapping[str, Any],
    pricing: PricingTable | None,
) -> tuple[float | None, str | None]:
    if pricing is None:
        return None, None
    model = record.get("model")
    provider = record.get("provider")
    usage = record.get("token_usage")
    if not isinstance(model, str) or not isinstance(usage, dict):
        return None, None
    providers = (provider,) if isinstance(provider, str) else ()
    price_keys = [*(f"{item}:{model}" for item in providers), model]
    prices = next(
        (
            pricing.models[key]
            for key in price_keys
            if key in pricing.models
            and (
                pricing.models[key].provider is None
                or pricing.models[key].provider == provider
            )
        ),
        None,
    )
    if prices is None:
        return None, f"{provider or 'unknown'}:{model}"
    input_tokens = _integer(usage.get("input_tokens"))
    output_tokens = _integer(usage.get("output_tokens"))
    cost = (
        Decimal(input_tokens) * prices.input_usd_per_million
        + Decimal(output_tokens) * prices.output_usd_per_million
    ) / Decimal(1_000_000)
    return float(cost.quantize(Decimal("0.00000001"))), f"{provider or 'unknown'}:{model}"


def _integer(value: Any) -> int:
    return value if isinstance(value, int) and value >= 0 else 0


def _percentile(values: Sequence[float], percentage: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    rank = (len(ordered) - 1) * percentage / 100
    lower = int(rank)
    upper = min(lower + 1, len(ordered) - 1)
    return ordered[lower] + (ordered[upper] - ordered[lower]) * (rank - lower)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--tasks",
        type=Path,
        default=Path("ai/golden_tasks/week38.jsonl"),
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("artifacts/ai/week38/controlled-analysis-eval.json"),
    )
    parser.add_argument("--pricing", type=Path)
    parser.add_argument("--review", type=Path)
    parser.add_argument("--require-human-review", action="store_true")
    parser.add_argument(
        "--provider",
        choices=("auto", "openai", "gemini", "compatible", "codex", "none"),
        default="auto",
    )
    parser.add_argument("--require-provider", action="store_true")
    parser.add_argument("--minimum-tasks", type=int, default=10)
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    provider = None
    configuration_error: str | None = None
    try:
        try:
            provider = create_analysis_provider(args.provider)
        except ProviderConfigurationError as exc:
            configuration_error = str(exc)
        result = evaluate_llm_tasks(
            args.tasks,
            provider,
            pricing_path=args.pricing,
            review_path=args.review,
            require_human_review=args.require_human_review,
            minimum_tasks=args.minimum_tasks,
        )
    finally:
        if provider is not None:
            provider.close()
    result["provider_configuration_error"] = configuration_error
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(result, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    print(
        f"status={result['status']} tasks={result['tasks']} "
        f"accuracy={result['accuracy']} tokens={result['total_tokens']} "
        f"cost={result['total_cost_usd']} p95_ms={result['p95_latency_ms']}"
    )
    if args.require_provider and result["provider"] == "not-configured":
        return 2
    return (
        0
        if result["status"] == "PASS"
        and math.isclose(result["accuracy"], 1.0)
        else 1
    )


if __name__ == "__main__":
    raise SystemExit(main())
