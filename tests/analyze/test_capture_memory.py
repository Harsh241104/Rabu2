"""Synthetic, isolated Windows capture benchmark.

Run `python tests/analyze/test_capture_memory.py` for all sizes. Pytest uses
only a small smoke case. No desktop, real OCR, model, network or saved images.
"""

from __future__ import annotations

import ctypes
import json
import os
import subprocess
import sys
from base64 import b64encode
from pathlib import Path
from time import perf_counter
from types import SimpleNamespace
from unittest.mock import patch


def _memory() -> tuple[int, int]:
    """Return current and lifetime peak working set, including Qt allocations."""
    from ctypes import wintypes

    class Counters(ctypes.Structure):
        _fields_ = [
            ("cb", wintypes.DWORD),
            ("faults", wintypes.DWORD),
            ("peak", ctypes.c_size_t),
            ("current", ctypes.c_size_t),
            ("other", ctypes.c_size_t * 6),
        ]

    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.GetCurrentProcess.restype = wintypes.HANDLE
    info = kernel.K32GetProcessMemoryInfo
    info.argtypes = [wintypes.HANDLE, ctypes.POINTER(Counters), wintypes.DWORD]
    counters = Counters()
    counters.cb = ctypes.sizeof(counters)
    if not info(kernel.GetCurrentProcess(), ctypes.byref(counters), counters.cb):
        raise ctypes.WinError(ctypes.get_last_error())
    return counters.current, counters.peak


def _run(width: int, height: int) -> dict:
    from PySide6.QtGui import QColor, QGuiApplication, QImage, QPainter, QPixmap

    from rabu.application.service import AnalysisService
    from rabu.desktop import capture
    from rabu.privacy import windows_ocr

    app = QGuiApplication.instance() or QGuiApplication([])
    assert app.platformName() == "offscreen"

    class SyntheticDisplay:
        def grabWindow(self, handle):
            assert handle == 0
            canvas = QPixmap(width, height)
            canvas.fill(QColor("#e4edf5"))
            with QPainter(canvas) as painter:
                for y in range(0, height, 32):
                    painter.fillRect(0, y, width, 24, QColor("#334459"))
                    painter.fillRect(8, y, width // 5 + y % 64, 6, QColor("#7ddfca"))
            return canvas

    metrics = {"size": f"{width}x{height}"}
    adapter = capture.FullScreenCapture()
    adapter.screen = SyntheticDisplay()

    def mask(png):
        metrics["input_bytes"] = len(png)
        start = perf_counter()
        result = windows_ocr.mask_cloud_image(png)
        metrics["mask_ms"] = round(1000 * (perf_counter() - start), 1)
        metrics["mask_peak_mib"] = round(_memory()[1] / 2**20, 2)
        return result

    class FakeProvider:
        requires_cloud_mask = True

        def analyze(self, request):
            masked = request.screenshot
            payload = json.dumps({"image": b64encode(masked).decode("ascii")}).encode()
            metrics["payload_bytes"] = len(payload)
            metrics["peak_mib"] = round(_memory()[1] / 2**20, 2)
            metrics["total_ms"] = round(1000 * (perf_counter() - started), 1)
            # Verify pixels only after measuring the transport high-water mark.
            output = QImage.fromData(masked)
            assert (output.width(), output.height()) == (width, height)
            assert output.pixelColor(0, 16) == QColor("black")
            assert output.pixelColor(width - 1, 16) == QColor("black")
            assert output.pixelColor(0, 32) == QColor("#334459")
            return SimpleNamespace(validate=lambda: None)

    analysis = AnalysisService(FakeProvider(), mask_image=mask)
    fake_ocr = SimpleNamespace(stdout=b"[[12,8]]")
    with (
        patch.object(capture, "extensions_icon", return_value=None),
        patch.object(windows_ocr.subprocess, "run", return_value=fake_ocr) as ocr,
    ):
        current, peak = _memory()
        metrics["baseline_mib"] = round(current / 2**20, 2)
        metrics["baseline_peak_mib"] = round(peak / 2**20, 2)
        started = perf_counter()
        analysis.prepare(adapter, None)
        metrics["encode_ms"] = round(1000 * (perf_counter() - started), 1)
        metrics["encode_peak_mib"] = round(_memory()[1] / 2**20, 2)
        analysis.finish(None)
        ocr.assert_called_once()
    return metrics


def _isolated(width: int, height: int) -> dict:
    source = Path(__file__).resolve().parents[2] / "src"
    result = subprocess.run(
        [sys.executable, str(Path(__file__).resolve()), str(width), str(height)],
        env={**os.environ, "QT_QPA_PLATFORM": "offscreen", "PYTHONPATH": str(source)},
        capture_output=True,
        text=True,
        timeout=60,
        check=True,
    )
    return json.loads(result.stdout)


def test_synthetic_pipeline():
    if sys.platform != "win32":
        import pytest

        pytest.skip("Uses the Windows process working set counters")
    metrics = _isolated(320, 180)
    assert metrics["peak_mib"] >= metrics["encode_peak_mib"] > 0
    assert metrics["payload_bytes"] > 0


if __name__ == "__main__":
    if len(sys.argv) == 3:
        print(json.dumps(_run(int(sys.argv[1]), int(sys.argv[2]))))
    else:
        for w, h in [(1920, 1080), (2560, 1440), (3840, 2160)]:
            print(json.dumps(_isolated(w, h)), flush=True)
