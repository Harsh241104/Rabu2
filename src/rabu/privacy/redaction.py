"""Local best-effort secret redaction before provider submission."""

from __future__ import annotations

import re

_SECRET_PATTERNS = (
    re.compile(
        r"(?is)-----BEGIN [^-\n]*PRIVATE KEY-----.*?(?:-----END [^-\n]*PRIVATE KEY-----|\Z)"
    ),
    re.compile(
        r"""(?ix)["']?\b(?:[\w-]+[_-])?(?:api[ _-]?key|access[ _-]?token|refresh[ _-]?token|client[ _-]?secret|password|passwd|pwd|secret|token|student[ _-]?id|candidate[ _-]?id|registration[ _-]?(?:id|number))\b["']?\s*[:=]\s*(?:"[^"\n]*"|'[^'\n]*'|[^\s,;]+)"""
    ),
    re.compile(
        r"(?i)\b(?:bearer\s+|authorization\s*[:=]|connection\s*string\s*[:=]|-----BEGIN [^-]*PRIVATE KEY).*"
    ),
    re.compile(r"(?i)\b(?:sk[-_]|github_pat_|gh[pousr]_|xox[baprs]-|AIza|AKIA)[a-z0-9_-]{10,}"),
    re.compile(r"(?i)\w+://[^\s/]+:[^\s/]+@[^\s]+"),
    re.compile(
        r"""(?i)(?:api[_-]?key|token|password|secret)\s*[:=]\s*(?:"[^"\n]*"|'[^'\n]*'|[^\s,;]+)"""
    ),
)


def redact_text(value: str) -> str:
    redacted = value
    for pattern in _SECRET_PATTERNS:
        redacted = pattern.sub("[REDACTED]", redacted)
    return redacted


def redact_bytes(value: bytes) -> bytes:
    """Redact textual inputs without corrupting binary screenshot formats."""
    if value.startswith((b"\x89PNG\r\n\x1a\n", b"\xff\xd8\xff", b"BM", b"GIF87a", b"GIF89a")) or (
        value.startswith(b"RIFF") and value[8:12] == b"WEBP"
    ):
        return value
    return redact_text(value.decode("utf-8", errors="replace")).encode("utf-8")
