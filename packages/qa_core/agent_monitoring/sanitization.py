"""Secret-like content detection shared by monitoring input and evidence."""

from __future__ import annotations

import re

SECRET_PATTERNS = (
    re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
    re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
    re.compile(r"\bgh[pousr]_[A-Za-z0-9_]{20,}\b"),
    re.compile(r"\bsk-[A-Za-z0-9_-]{20,}\b"),
    re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{10,}\b"),
    re.compile(r"(?i)\bauthorization\s*:\s*bearer\s+[A-Za-z0-9._~+/-]{12,}"),
    re.compile(r"(?i)\b(?:password|secret|access[_-]?token)\b\s*[:=]\s*['\"]?[^\s'\"]{8,}"),
)
_SENSITIVE_KEY_NAMES = {
    "access_key",
    "access_token",
    "api_key",
    "authorization",
    "client_secret",
    "password",
    "private_key",
    "refresh_token",
    "secret",
}


def contains_secret_like_content(text: str) -> bool:
    """Return True when content resembles credentials or private key material."""

    return any(pattern.search(text) for pattern in SECRET_PATTERNS)


def is_sensitive_key_name(name: str) -> bool:
    """Return True for metadata keys that should never carry monitoring data."""

    return name.strip().lower() in _SENSITIVE_KEY_NAMES
