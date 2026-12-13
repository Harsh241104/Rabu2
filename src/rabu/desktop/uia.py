"""Optional, one-shot Windows UI Automation context for Analyze."""

from __future__ import annotations

from typing import Any

from rabu.privacy.redaction import redact_text


def snapshot_interactive_controls() -> tuple[dict[str, Any], ...]:
    """Return compact visible control metadata, or an empty tuple when unavailable.

    This function is intentionally a snapshot: callers invoke it only from an
    explicit Analyze action. It never polls, captures pixels, or returns values
    such as passwords or control text that looks like a secret.
    """
    try:
        import uiautomation as auto  # type: ignore[import-not-found]
    except ImportError:
        return ()
    try:
        root = auto.GetRootControl()
        controls = root.GetChildren()
    except Exception:  # noqa: BLE001 - optional UIA must never block Analyze.
        return ()
    result: list[dict[str, Any]] = []
    for control in controls:
        try:
            rect = control.BoundingRectangle
            if (
                not control.IsOffscreen
                and control.IsEnabled
                and rect.width() > 0
                and rect.height() > 0
            ):
                result.append(
                    {
                        "name": redact_text(str(control.Name))[:120],
                        "control_type": redact_text(str(control.ControlTypeName))[:80],
                        "rect": {
                            "left": int(rect.left),
                            "top": int(rect.top),
                            "width": int(rect.width()),
                            "height": int(rect.height()),
                        },
                    }
                )
        except Exception:  # noqa: BLE001, S112 - individual controls can disappear during a snapshot.
            continue
    return tuple(result[:200])
