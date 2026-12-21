"""Best-effort masking of sensitive text lines with the offline Windows OCR engine."""

import json
import os
import subprocess
from pathlib import Path

from rabu.features.settings.config import helper_environment

# Only the static script appears in the command line. Image data travels via stdin.
_OCR = r"""
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Runtime.WindowsRuntime
$engine = [Windows.Media.Ocr.OcrEngine,Windows.Foundation,ContentType=WindowsRuntime]::TryCreateFromUserProfileLanguages()
if (!$engine) { throw 'OCR unavailable' }
$asTask = [System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object {
    $_.Name -eq 'AsTask' -and $_.IsGenericMethod -and $_.GetParameters().Count -eq 1 -and
    $_.GetGenericArguments().Count -eq 1
} | Select-Object -First 1
function Wait-RabuOperation($operation, $type) {
    $asTask.MakeGenericMethod($type).Invoke($null, @($operation)).GetAwaiter().GetResult()
}
$stream = [Windows.Storage.Streams.InMemoryRandomAccessStream,Windows.Storage.Streams,ContentType=WindowsRuntime]::new()
$output = [System.IO.WindowsRuntimeStreamExtensions]::AsStreamForWrite($stream)
[Console]::OpenStandardInput().CopyTo($output)
$output.Flush()
$stream.Seek(0)
$decoder = Wait-RabuOperation ([Windows.Graphics.Imaging.BitmapDecoder,Windows.Graphics.Imaging,ContentType=WindowsRuntime]::CreateAsync($stream)) ([Windows.Graphics.Imaging.BitmapDecoder])
$bitmap = Wait-RabuOperation ($decoder.GetSoftwareBitmapAsync()) ([Windows.Graphics.Imaging.SoftwareBitmap,Windows.Graphics.Imaging,ContentType=WindowsRuntime])
$result = Wait-RabuOperation ($engine.RecognizeAsync($bitmap)) ([Windows.Media.Ocr.OcrResult,Windows.Foundation,ContentType=WindowsRuntime])
if (!$result -or [string]::IsNullOrWhiteSpace($result.Text)) { throw 'OCR found no readable text' }
$bands = @()
foreach ($line in $result.Lines) {
    $compact = $line.Text -replace '\s',''
    if ($compact -match 'privatekey') { throw 'Private key material' }
    # Windows OCR sometimes drops the I in ID or reads it as an apostrophe.
    # Bound the shortened label to avoid hiding ordinary words like studentDetails.
    $shortId = $compact -match "(?:student|candidate|registration)[-_]?['\u2018\u2019|]?d(?=$|[:=#\d-])"
    if ($shortId -or $compact -match '(?:student|candidate)[-_]?[i1l]d|registration[-_]?([i1l]d|number)|password|passwd|pwd[:=]|apikey|api[-_]key|token|secret|bearer|authorization|connectionstring|sk[-_]|gh[pousr]_|github_pat_|xox[baprs]-|AIza|AKIA|://[^/]+:[^/]+@') {
        foreach ($word in $line.Words) {
            $box = $word.BoundingRect
            $bands += ,@([int]$box.Y, [int]$box.Height)
        }
    }
}
ConvertTo-Json -InputObject $bands -Compress
"""


def mask_cloud_image(data: bytes) -> bytes:
    """Re-encode pixels without metadata and obscure full rows containing likely secrets."""
    from PySide6.QtCore import QBuffer, QIODevice
    from PySide6.QtGui import QColor, QImage, QImageWriter, QPainter

    image = QImage.fromData(data)
    if image.isNull():
        raise ValueError("Cannot check the selected image for sensitive text")
    powershell = Path(os.environ["SystemRoot"]) / "System32/WindowsPowerShell/v1.0/powershell.exe"
    try:
        result = subprocess.run(
            [str(powershell), "-NoProfile", "-NonInteractive", "-Command", _OCR],
            input=data,
            env=helper_environment(),
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            timeout=12,
            check=True,
            creationflags=subprocess.CREATE_NO_WINDOW,
        )
        bands = json.loads(result.stdout)
        if not isinstance(bands, list) or any(
            not isinstance(band, list)
            or len(band) != 2
            or any(type(v) is not int for v in band)
            or not 0 <= band[0] < image.height()
            or not 0 < band[1] <= image.height()
            for band in bands
        ):
            raise TypeError
    except (OSError, subprocess.SubprocessError, ValueError, TypeError):
        raise ValueError(
            "Cloud analysis stopped. Windows OCR failed or found no text. Crop to readable text or use a local provider."
        ) from None

    clean = QImage(image.size(), QImage.Format.Format_RGB32)
    clean.fill(0xFFFFFFFF)
    painter = QPainter(clean)
    try:
        painter.drawImage(0, 0, image)
        for top, height in bands:
            painter.fillRect(0, top - 6, image.width(), height + 12, QColor("black"))
    finally:
        painter.end()
    buffer = QBuffer()
    buffer.open(QIODevice.OpenModeFlag.WriteOnly)
    if not QImageWriter(buffer, b"PNG").write(clean):
        raise ValueError("Unable to prepare masked image")
    return bytes(buffer.data().data())
