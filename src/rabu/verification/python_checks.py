"""Restricted Python verification helpers.

Generated code is parsed only; it is never executed automatically.
"""

from __future__ import annotations

import ast
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class PythonVerification:
    valid: bool
    message: str
    line: int | None = None


def verify_python_source(source: str) -> PythonVerification:
    """Check Python syntax without importing or executing the source."""
    try:
        ast.parse(source)
    except SyntaxError as exc:
        return PythonVerification(False, exc.msg, exc.lineno)
    return PythonVerification(True, "Python syntax is valid")
