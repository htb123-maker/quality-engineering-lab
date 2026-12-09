"""Typed contracts for read-only monitoring events, evidence, and diagnostics."""

from __future__ import annotations

from datetime import UTC, datetime
from enum import StrEnum
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from qa_core.agent_monitoring.sanitization import (
    contains_secret_like_content,
    is_sensitive_key_name,
)

type MetadataValue = str | int | float | bool | None


class AgentKind(StrEnum):
    """Monitoring workflows defined in the project execution plan."""

    PERFORMANCE = "performance"
    FLAKY = "flaky"
    CI = "ci"
    IOS_ENVIRONMENT = "ios-environment"
    WEEKLY_MAINTENANCE = "weekly-maintenance"


class MonitorStatus(StrEnum):
    """Source status values that must remain traceable without false promotion."""

    PASS = "PASS"
    PARTIAL = "PARTIAL"
    FAILED = "FAILED"
    NOT_RUN = "NOT RUN"
    BLOCKED = "BLOCKED"
    DEFERRED = "DEFERRED"
    INSUFFICIENT_EVIDENCE = "INSUFFICIENT_EVIDENCE"


class Severity(StrEnum):
    """Finding severity used for human review ordering."""

    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    UNKNOWN = "unknown"
    NONE = "none"


class SuspectedLayer(StrEnum):
    """Broad failure boundary candidates, not causal conclusions."""

    APPLICATION = "application"
    DATABASE = "database"
    CACHE = "cache"
    NETWORK = "network"
    DEVICE_LAB = "device-lab"
    IOS_ENVIRONMENT = "ios-environment"
    CI = "ci"
    TEST = "test"
    UNKNOWN = "unknown"
    NONE = "none"


class DiagnosisOutcome(StrEnum):
    """Machine-readable result of one monitoring workflow run."""

    DIAGNOSED = "DIAGNOSED"
    NO_ANOMALY = "NO_ANOMALY"
    INSUFFICIENT_EVIDENCE = "INSUFFICIENT_EVIDENCE"
    FAILED = "FAILED"


class TriggerType(StrEnum):
    """Supported monitor invocation paths."""

    MANUAL = "manual"
    SCHEDULE = "schedule"
    CI_EVENT = "ci-event"
    WORKFLOW_RUN = "workflow-run"


class EvidenceState(StrEnum):
    """Outcome of collecting and packaging one evidence path."""

    PACKAGED = "PACKAGED"
    MISSING = "MISSING"
    UNSAFE_PATH = "UNSAFE_PATH"
    UNSAFE_SECRET = "UNSAFE_SECRET"
    UNSUPPORTED_TYPE = "UNSUPPORTED_TYPE"
    TOO_LARGE = "TOO_LARGE"
    BINARY = "BINARY"


class ModelConfig(BaseModel):
    """Analyzer identity; deterministic mode records zero external model usage."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    provider: Literal["deterministic"]
    name: str = Field(min_length=1, max_length=120)
    version: str = Field(min_length=1, max_length=40)
    external_calls: int = Field(default=0, ge=0)


class MonitoringTrigger(BaseModel):
    """Where and why a monitoring run was requested."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    type: TriggerType
    source: str = Field(min_length=1, max_length=200)
    reference: str | None = Field(default=None, max_length=500)

    @field_validator("source", "reference")
    @classmethod
    def reject_secret_like_trigger(cls, value: str | None) -> str | None:
        if value is not None and contains_secret_like_content(value):
            raise ValueError("trigger fields cannot contain secret-like content")
        return value


class MonitorEvent(BaseModel):
    """One bounded failure, warning, or maintenance input."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    event_id: str = Field(pattern=r"^[A-Za-z0-9][A-Za-z0-9._-]{0,119}$")
    agent: AgentKind
    event_type: str = Field(pattern=r"^[A-Za-z0-9][A-Za-z0-9._-]{0,119}$")
    status: MonitorStatus
    summary: str = Field(min_length=1, max_length=4_000)
    evidence_paths: tuple[str, ...] = ()
    metadata: dict[str, MetadataValue] = Field(default_factory=dict)
    trigger: MonitoringTrigger
    observed_at: datetime = Field(default_factory=lambda: datetime.now(UTC))

    @field_validator("evidence_paths")
    @classmethod
    def validate_evidence_paths(cls, value: tuple[str, ...]) -> tuple[str, ...]:
        if len(value) > 50:
            raise ValueError("evidence_paths must contain at most 50 paths")
        if any(not path.strip() for path in value):
            raise ValueError("evidence_paths cannot contain empty paths")
        if any(contains_secret_like_content(path) for path in value):
            raise ValueError("evidence_paths cannot contain secret-like content")
        return value

    @field_validator("summary")
    @classmethod
    def reject_secret_like_summary(cls, value: str) -> str:
        if contains_secret_like_content(value):
            raise ValueError("summary cannot contain secret-like content")
        return value

    @field_validator("metadata")
    @classmethod
    def validate_metadata(cls, value: dict[str, MetadataValue]) -> dict[str, MetadataValue]:
        if len(value) > 50:
            raise ValueError("metadata must contain at most 50 entries")
        for key in value:
            if not key or len(key) > 120:
                raise ValueError("metadata keys must contain 1 to 120 characters")
            if is_sensitive_key_name(key) or contains_secret_like_content(key):
                raise ValueError("metadata contains a sensitive key name")
            item = value[key]
            if isinstance(item, str) and contains_secret_like_content(item):
                raise ValueError("metadata values cannot contain secret-like content")
        return value


class EvidenceReference(BaseModel):
    """Reproducible reference to one accepted or rejected evidence source."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    source_path: str = Field(min_length=1, max_length=1_000)
    packaged_path: str | None = None
    sha256: str | None = Field(default=None, pattern=r"^[a-f0-9]{64}$")
    size_bytes: int = Field(default=0, ge=0)
    state: EvidenceState
    detail: str = Field(default="", max_length=500)


class Finding(BaseModel):
    """One evidence-backed diagnosis that still requires human review."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    finding_id: str = Field(pattern=r"^FND-[A-F0-9]{16}$")
    fingerprint: str = Field(pattern=r"^[a-f0-9]{64}$")
    source_event_id: str
    source_event_type: str
    source_status: MonitorStatus
    evidence_statuses: tuple[MonitorStatus, ...] = ()
    severity: Severity
    suspected_layer: SuspectedLayer
    summary: str = Field(min_length=1, max_length=2_000)
    evidence_paths: tuple[str, ...] = ()
    confidence: float = Field(ge=0.0, le=1.0)
    proposed_actions: tuple[str, ...] = Field(min_length=1)
    requires_human_approval: Literal[True] = True


class AgentRun(BaseModel):
    """Persisted result of one read-only monitoring workflow."""

    model_config = ConfigDict(
        frozen=True,
        extra="forbid",
        populate_by_name=True,
        serialize_by_alias=True,
    )

    schema_version: Literal[1] = 1
    run_id: str = Field(pattern=r"^[A-Za-z0-9][A-Za-z0-9._-]{0,159}$")
    source_event_id: str
    agent: AgentKind
    trigger: MonitoringTrigger
    outcome: DiagnosisOutcome
    analyzer_config: ModelConfig = Field(
        alias="model_config",
        serialization_alias="model_config",
    )
    evidence_paths: tuple[str, ...] = ()
    evidence_references: tuple[EvidenceReference, ...] = ()
    findings: tuple[Finding, ...] = ()
    severity: Severity
    suspected_layer: SuspectedLayer
    confidence: float = Field(ge=0.0, le=1.0)
    proposed_actions: tuple[str, ...] = ()
    requires_human_approval: Literal[True] = True
    token_usage: int = Field(default=0, ge=0)
    cost: float = Field(default=0.0, ge=0.0)
    latency_ms: float = Field(ge=0.0)
    human_modified: bool = False
    accepted: bool | None = None
    diagnosed_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    report_path: str
