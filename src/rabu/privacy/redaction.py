"""Local best-effort secret redaction before provider submission."""

from __future__ import annotations

import re


_SECRET_PATTERNS = (
    re.compile(r"(?i)(api[_-]?key|token|password|secret)(\s*[:=]\s*)[^\s,;]+"),
    re.compile(r"\b(?:sk|ghp|xox[baprs])_[A-Za-z0-9_-]{10,}\b"),
)


def redact_text(value: str) -> str:
    redacted = value
    for pattern in _SECRET_PATTERNS:
        redacted = pattern.sub(
            lambda match: (
                f"{match.group(1)}[REDACTED]"
                if match.lastindex and match.lastindex > 1
                else "[REDACTED]"
            ),
            redacted,
        )
    return redacted


def redact_bytes(value: bytes) -> bytes:
    return redact_text(value.decode("utf-8", errors="replace")).encode("utf-8")
