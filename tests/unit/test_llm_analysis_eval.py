"""Week 38 controlled LLM evaluation harness contracts."""

import json
from datetime import date
from pathlib import Path
from typing import Any

import pytest
from pydantic import ValidationError

from ai.agents.controlled_llm import (
    AnalysisRequest,
    ProviderResult,
    TokenUsage,
)
from ai.evals.run_llm_analysis_eval import (
    PricingTable,
    canonical_sha256,
    evaluate_llm_tasks,
)

PROJECT_ROOT = Path(__file__).parents[2]
FIXTURE = PROJECT_ROOT / "ai" / "fixtures" / "week38-agent-monitor.json"


class StaticProvider:
    provider_name = "static-eval"
    model_name = "test-model"

    def __init__(self, payload: dict[str, Any]) -> None:
        self.payload = payload

    def analyze(self, request: AnalysisRequest) -> ProviderResult:
        return ProviderResult(
            provider=self.provider_name,
            model=self.model_name,
            payload=self.payload,
            token_usage=TokenUsage(
                input_tokens=100,
                output_tokens=50,
                total_tokens=150,
            ),
            latency_ms=10.0,
            request_id="eval-request",
        )

    def close(self) -> None:
        pass


def _task_set(tmp_path: Path) -> Path:
    task_path = tmp_path / "week38.jsonl"
    task_path.write_text(
        json.dumps(
            {
                "id": "LLM-001",
                "report": str(FIXTURE),
                "expected_status": "PASS",
                "expected_final_outcome": "FAILED",
                "expected_suspected_layer": "performance",
                "expected_severity": "HIGH",
                "required_evidence": ["E001"],
            }
        )
        + "\n",
        encoding="utf-8",
    )
    return task_path


def _payload() -> dict[str, Any]:
    return {
        "summary": "The deterministic performance failure is supported by the SLO evidence.",
        "suspected_layer": "performance",
        "severity": "HIGH",
        "confidence": 0.91,
        "evidence_ids": ["E001"],
        "proposed_actions": ["Review the failed SLO result before retrying."],
        "requires_human_approval": True,
    }


def test_eval_records_accuracy_tokens_and_cost(tmp_path: Path) -> None:
    pricing = tmp_path / "pricing.json"
    pricing.write_text(
        json.dumps(
            {
                "schema_version": 1,
                "models": {
                    "test-model": {
                        "input_usd_per_million": 1.0,
                        "output_usd_per_million": 2.0,
                    }
                },
            }
        ),
        encoding="utf-8",
    )

    result = evaluate_llm_tasks(
        _task_set(tmp_path),
        StaticProvider(_payload()),
        pricing_path=pricing,
        minimum_tasks=1,
    )

    assert result["status"] == "PASS"
    assert result["accuracy"] == 1.0
    assert result["total_tokens"] == 150
    assert result["total_cost_usd"] == 0.0002
    assert result["records"][0]["actual"]["final_outcome"] == "FAILED"


def test_eval_v2_pricing_matches_provider_model_and_source(tmp_path: Path) -> None:
    pricing = tmp_path / "pricing-v2.json"
    pricing.write_text(
        json.dumps(
            {
                "schema_version": 2,
                "currency": "USD",
                "source": "operator-approved-price-sheet",
                "retrieved_at": "2026-12-09",
                "models": {
                    "static-eval:test-model": {
                        "provider": "static-eval",
                        "source": "operator-approved-price-sheet",
                        "effective_date": "2026-12-01",
                        "input_usd_per_million": 1.0,
                        "output_usd_per_million": 2.0,
                    }
                },
            }
        ),
        encoding="utf-8",
    )

    result = evaluate_llm_tasks(
        _task_set(tmp_path),
        StaticProvider(_payload()),
        pricing_path=pricing,
        minimum_tasks=1,
    )

    assert result["total_cost_usd"] == 0.0002
    assert result["cost_status"] == "COMPLETE"
    assert result["pricing_schema_version"] == 2
    assert result["pricing_source"] == "operator-approved-price-sheet"
    assert result["unpriced_models"] == []


def test_eval_v2_pricing_does_not_guess_when_provider_is_unpriced(
    tmp_path: Path,
) -> None:
    pricing = tmp_path / "pricing-v2.json"
    pricing.write_text(
        json.dumps(
            {
                "schema_version": 2,
                "source": "operator-approved-price-sheet",
                "retrieved_at": "2026-12-09",
                "models": {
                    "other-provider:test-model": {
                        "provider": "other-provider",
                        "source": "operator-approved-price-sheet",
                        "effective_date": "2026-12-01",
                        "input_usd_per_million": 1.0,
                        "output_usd_per_million": 2.0,
                    }
                },
            }
        ),
        encoding="utf-8",
    )

    result = evaluate_llm_tasks(
        _task_set(tmp_path),
        StaticProvider(_payload()),
        pricing_path=pricing,
        minimum_tasks=1,
    )

    assert result["total_cost_usd"] is None
    assert result["cost_status"] == "INCOMPLETE"
    assert result["unpriced_models"] == ["static-eval:test-model"]


def test_v2_pricing_requires_versioned_source_metadata() -> None:
    with pytest.raises(ValidationError, match="requires source and retrieved_at"):
        PricingTable.model_validate(
            {
                "schema_version": 2,
                "models": {
                    "static-eval:test-model": {
                        "provider": "static-eval",
                        "source": "sheet",
                        "effective_date": "2026-12-01",
                        "input_usd_per_million": 1.0,
                        "output_usd_per_million": 2.0,
                    }
                },
            }
        )


def test_eval_without_provider_is_failed_but_preserves_outcome(tmp_path: Path) -> None:
    result = evaluate_llm_tasks(
        _task_set(tmp_path),
        None,
        minimum_tasks=1,
    )

    assert result["status"] == "FAILED"
    assert result["provider"] == "not-configured"
    assert result["records"][0]["actual"]["status"] == "BLOCKED"
    assert result["records"][0]["actual"]["final_outcome"] == "FAILED"
    assert result["false_pass_count"] == 0


def test_eval_requires_task_bound_human_review(tmp_path: Path) -> None:
    tasks = _task_set(tmp_path)
    review = tmp_path / "review.json"
    review.write_text(
        json.dumps(
            {
                "schema_version": 1,
                "reviewer_role": "project-owner",
                "reviewed_at": "2026-12-03T00:00:00+08:00",
                "valid_until": "2027-01-01",
                "task_set_sha256": canonical_sha256(tasks),
                "decisions": [
                    {"task_id": "LLM-001", "status": "ACCEPTED"},
                ],
            }
        ),
        encoding="utf-8",
    )

    result = evaluate_llm_tasks(
        tasks,
        StaticProvider(_payload()),
        review_path=review,
        require_human_review=True,
        minimum_tasks=1,
        today=date(2026, 12, 3),
    )

    assert result["status"] == "PASS"
    assert result["human_review"]["status"] == "APPROVED"
    assert result["human_review"]["accepted"] == 1


def test_eval_rejects_fewer_than_minimum_tasks(tmp_path: Path) -> None:
    result = evaluate_llm_tasks(
        _task_set(tmp_path),
        StaticProvider(_payload()),
        minimum_tasks=2,
    )

    assert result["status"] == "FAILED"
    assert result["tasks"] == 1
    assert result["minimum_tasks"] == 2
    assert result["accuracy"] == 1.0


def test_eval_resolves_named_report_from_report_bundle(tmp_path: Path) -> None:
    bundle = tmp_path / "reports.json"
    bundle.write_text(
        json.dumps(
            {
                "schema_version": 1,
                "reports": {
                    "LLM-001": json.loads(FIXTURE.read_text(encoding="utf-8"))
                },
            }
        ),
        encoding="utf-8",
    )
    tasks = tmp_path / "week38.jsonl"
    tasks.write_text(
        json.dumps(
            {
                "id": "LLM-001",
                "report": "reports.json#LLM-001",
                "expected_status": "PASS",
                "expected_final_outcome": "FAILED",
                "expected_suspected_layer": "performance",
                "expected_severity": "HIGH",
                "required_evidence": ["E001"],
            }
        )
        + "\n",
        encoding="utf-8",
    )

    result = evaluate_llm_tasks(
        tasks,
        StaticProvider(_payload()),
        minimum_tasks=1,
    )

    assert result["status"] == "PASS"
    assert result["records"][0]["actual"]["final_outcome"] == "FAILED"
