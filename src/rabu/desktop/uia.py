"""Optional, one-shot Windows UI Automation context for Analyze."""

from __future__ import annotations

import re
from time import monotonic
from typing import Any

from rabu.domain.models import HighlightTarget
from rabu.privacy.redaction import redact_text


def _physical_bounds() -> tuple[int, int] | None:
    from PySide6.QtGui import QGuiApplication

    if not QGuiApplication.instance():
        return None
    display = QGuiApplication.primaryScreen()
    if display is None:
        return None
    ratio = display.devicePixelRatio()
    return round(display.size().width() * ratio), round(display.size().height() * ratio)


def snapshot_interactive_controls() -> tuple[dict[str, Any], ...]:
    """Read primary-display button labels once. Never read editable values."""
    bounds = _physical_bounds()
    if not bounds:
        return ()
    try:
        import uiautomation as auto  # type: ignore[import-not-found]
    except ImportError:
        return _buttons(bounds)
    deadline = monotonic() + 0.25
    try:
        pending = list(auto.GetRootControl().GetChildren()[:30])
    except Exception:  # noqa: BLE001
        return ()
    result: list[dict[str, Any]] = []
    for control in pending:
        if monotonic() > deadline or len(result) >= 80:
            break
        try:
            if control.IsOffscreen or not control.IsEnabled or control.IsPassword:
                continue
            kind = str(control.ControlTypeName)
            if kind in ("EditControl", "DocumentControl"):
                continue
            if kind in (
                "ButtonControl",
                "MenuItemControl",
                "TabItemControl",
                "CheckBoxControl",
                "HyperlinkControl",
            ):
                rect = control.BoundingRectangle
                item = _item(
                    str(control.Name),
                    kind,
                    rect.left,
                    rect.top,
                    rect.width(),
                    rect.height(),
                    bounds,
                )
                if item:
                    result.append(item)
            elif len(pending) < 240:
                pending.extend(control.GetChildren()[: 240 - len(pending)])
        except Exception:  # noqa: BLE001, S112 - a control may disappear
            continue
    return tuple(result)


def _item(
    name: str, kind: str, x: int, y: int, w: int, h: int, bounds: tuple[int, int]
) -> dict[str, Any] | None:
    width, height = bounds
    if not (0 <= x < x + w <= width and 0 <= y < y + h <= height):
        return None
    if (
        not 2 <= len(name.strip()) <= 72
        or redact_text(name) != name
        or "@" in name
        or re.search(r"\d{6,}", name)
    ):
        return None
    return {
        "name": name.strip(),
        "control_type": kind,
        "rect": {"left": x, "top": y, "width": w, "height": h},
    }


def _buttons(bounds: tuple[int, int]) -> tuple[dict[str, Any], ...]:
    """Optional Windows fallback for visible standard buttons without third-party UIA."""
    import ctypes as c
    import sys

    if sys.platform != "win32":
        return ()
    from ctypes import wintypes as w

    user = c.WinDLL("user32", use_last_error=True)
    result: list[dict[str, Any]] = []
    deadline = monotonic() + 0.15
    callback = c.WINFUNCTYPE(w.BOOL, w.HWND, w.LPARAM)

    def visit(handle: int, unused: int) -> bool:
        if monotonic() > deadline or len(result) >= 80:
            return False
        hwnd = w.HWND(handle)
        cls = c.create_unicode_buffer(64)
        if not user.IsWindowVisible(hwnd) or not user.IsWindowEnabled(hwnd):
            return True
        user.GetClassNameW(hwnd, cls, len(cls))
        if cls.value.casefold() != "button":
            return True
        rect = w.RECT()
        name = c.create_unicode_buffer(74)
        if user.GetWindowRect(hwnd, c.byref(rect)) and user.GetWindowTextW(hwnd, name, len(name)):
            item = _item(
                name.value.replace("&", ""),
                "ButtonControl",
                rect.left,
                rect.top,
                rect.right - rect.left,
                rect.bottom - rect.top,
                bounds,
            )
            if item:
                result.append(item)
        return True

    child_callback = callback(visit)

    def visit_window(handle: int, unused: int) -> bool:
        if monotonic() > deadline or len(result) >= 80:
            return False
        hwnd = w.HWND(handle)
        if user.IsWindowVisible(hwnd) and not user.IsIconic(hwnd):
            user.EnumChildWindows(hwnd, child_callback, 0)
        return True

    user.EnumWindows(callback(visit_window), 0)
    return tuple(result)


def match_control(
    instruction: str, controls: tuple[dict[str, Any], ...], bounds: tuple[int, int]
) -> HighlightTarget | None:
    """Use a unique longest whole label. Ambiguous labels keep the vision fallback."""
    words = " ".join(re.findall(r"\w+", instruction.casefold()))
    width, height = bounds
    matches = []
    for item in controls:
        name = " ".join(re.findall(r"\w+", item["name"].casefold()))
        if len(name) < 3 or f" {name} " not in f" {words} ":
            continue
        rect = item["rect"]
        x, y, w, h = (rect[k] for k in ("left", "top", "width", "height"))
        if not _item(item["name"], item["control_type"], x, y, w, h, bounds):
            continue
        left, top = 1000 * x // width, 1000 * y // height
        target = HighlightTarget(left, top, max(1, 1000 * w // width), max(1, 1000 * h // height))
        matches.append((len(name), target))
    matches.sort(key=lambda pair: pair[0], reverse=True)
    if not matches or len(matches) > 1 and matches[0][0] == matches[1][0]:
        return None
    return matches[0][1]


def inspect_label(label: str) -> bool:
    """Consume a new explicit local Analyze approval. Do not record the metadata."""
    from rabu.privacy.consent import ConsentManager

    manager = ConsentManager()
    manager.consume(manager.approve_analyze())
    expected = label.strip().casefold()
    if not expected or len(expected) > 72 or redact_text(expected) != expected:
        return False
    return sum(1 for c in snapshot_interactive_controls() if c["name"].casefold() == expected) == 1
