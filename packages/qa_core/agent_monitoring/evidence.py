"""Bounded, read-only evidence collection with secret and path protections."""

from __future__ import annotations

import hashlib
import re
import shutil
from dataclasses import dataclass
from pathlib import Path, PurePosixPath

from qa_core.agent_monitoring.models import EvidenceReference, EvidenceState
from qa_core.agent_monitoring.sanitization import contains_secret_like_content

MAX_EVIDENCE_BYTES = 2 * 1024 * 1024
MAX_EXCERPT_CHARS = 8_000
ALLOWED_SUFFIXES = {
    ".csv",
    ".json",
    ".jsonl",
    ".log",
    ".md",
    ".txt",
    ".xml",
    ".yaml",
    ".yml",
}
@dataclass(frozen=True)
class CollectedEvidence:
    """Packaged evidence references and bounded text used by rule detectors."""

    references: tuple[EvidenceReference, ...]
    excerpts: tuple[str, ...]

    @property
    def packaged_paths(self) -> tuple[str, ...]:
        """Return run-relative paths that were accepted into the evidence package."""

        return tuple(
            reference.packaged_path
            for reference in self.references
            if reference.state is EvidenceState.PACKAGED
            and reference.packaged_path is not None
        )


def collect_evidence(
    *,
    project_root: Path,
    run_directory: Path,
    paths: tuple[str, ...],
) -> CollectedEvidence:
    """Package safe evidence files below the repository root.

    The collector intentionally rejects secret-like content and binary files
    instead of trying to sanitize them after reading unbounded data.
    """

    resolved_root = project_root.resolve()
    evidence_directory = run_directory / "evidence"
    references: list[EvidenceReference] = []
    excerpts: list[str] = []

    for index, raw_path in enumerate(paths, start=1):
        reference, excerpt = _collect_one(
            project_root=resolved_root,
            evidence_directory=evidence_directory,
            raw_path=raw_path,
            index=index,
        )
        references.append(reference)
        if excerpt:
            excerpts.append(excerpt)

    return CollectedEvidence(references=tuple(references), excerpts=tuple(excerpts))


def _collect_one(
    *,
    project_root: Path,
    evidence_directory: Path,
    raw_path: str,
    index: int,
) -> tuple[EvidenceReference, str | None]:
    source = Path(raw_path)
    candidate = source if source.is_absolute() else project_root / source
    normalized_source = PurePosixPath(raw_path.replace("\\", "/")).as_posix()

    if candidate.is_symlink():
        return (
            EvidenceReference(
                source_path=normalized_source,
                state=EvidenceState.UNSAFE_PATH,
                detail="symbolic links are not accepted as monitoring evidence",
            ),
            None,
        )
    resolved = candidate.resolve()
    if not resolved.is_relative_to(project_root):
        return (
            EvidenceReference(
                source_path=normalized_source,
                state=EvidenceState.UNSAFE_PATH,
                detail="evidence path resolves outside the repository root",
            ),
            None,
        )
    if not resolved.is_file():
        return (
            EvidenceReference(
                source_path=normalized_source,
                state=EvidenceState.MISSING,
                detail="evidence file does not exist",
            ),
            None,
        )
    if resolved.suffix.lower() not in ALLOWED_SUFFIXES:
        return (
            EvidenceReference(
                source_path=normalized_source,
                state=EvidenceState.UNSUPPORTED_TYPE,
                detail="evidence file type is not on the read-only allowlist",
            ),
            None,
        )

    size_bytes = resolved.stat().st_size
    if size_bytes > MAX_EVIDENCE_BYTES:
        return (
            EvidenceReference(
                source_path=normalized_source,
                size_bytes=size_bytes,
                state=EvidenceState.TOO_LARGE,
                detail=f"evidence exceeds the {MAX_EVIDENCE_BYTES}-byte read limit",
            ),
            None,
        )

    payload = resolved.read_bytes()
    try:
        text = payload.decode("utf-8")
    except UnicodeDecodeError:
        return (
            EvidenceReference(
                source_path=normalized_source,
                size_bytes=size_bytes,
                state=EvidenceState.BINARY,
                detail="evidence is not UTF-8 text and was not packaged",
            ),
            None,
        )
    if contains_secret_like_content(text):
        return (
            EvidenceReference(
                source_path=normalized_source,
                size_bytes=size_bytes,
                state=EvidenceState.UNSAFE_SECRET,
                detail="secret-like content was detected; the file was not packaged",
            ),
            None,
        )

    evidence_directory.mkdir(parents=True, exist_ok=True)
    packaged_name = f"{index:03d}-{_safe_name(resolved.name)}"
    packaged_path = evidence_directory / packaged_name
    shutil.copyfile(resolved, packaged_path)
    digest = hashlib.sha256(payload).hexdigest()
    excerpt = text[:MAX_EXCERPT_CHARS]
    return (
        EvidenceReference(
            source_path=normalized_source,
            packaged_path=f"evidence/{packaged_name}",
            sha256=digest,
            size_bytes=size_bytes,
            state=EvidenceState.PACKAGED,
        ),
        excerpt,
    )


def _safe_name(name: str) -> str:
    normalized = re.sub(r"[^A-Za-z0-9._-]+", "-", name).strip(".-")
    return normalized[:120] or "evidence"
