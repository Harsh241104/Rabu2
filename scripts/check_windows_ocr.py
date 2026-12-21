"""Exercise the installed Windows OCR engine on local synthetic rows only."""

from PySide6.QtCore import QBuffer, QIODevice
from PySide6.QtGui import QFont, QGuiApplication, QImage, QPainter

from rabu.privacy.windows_ocr import mask_cloud_image


def sample(lines: list[str]) -> bytes:
    image = QImage(1100, 460, QImage.Format.Format_RGB32)
    image.fill(0xFFFFFFFF)
    painter = QPainter(image)
    font = QFont("Segoe UI")
    font.setPixelSize(34)
    painter.setFont(font)
    for i, text in enumerate(lines):
        painter.drawText(40, 65 + i * 90, text)
    painter.end()
    buffer = QBuffer()
    buffer.open(QIODevice.OpenModeFlag.WriteOnly)
    if not image.save(buffer, "PNG"):
        raise RuntimeError("Could not create OCR sample")
    return bytes(buffer.data())


def check(lines: list[str], sensitive: set[int]) -> None:
    data = sample(lines)
    original = QImage.fromData(data)
    masked = QImage.fromData(mask_cloud_image(data))
    for i in range(len(lines)):
        top = i * 90
        if i not in sensitive:
            if original.copy(0, top, 1100, 90) != masked.copy(0, top, 1100, 90):
                raise RuntimeError(f"Ordinary row {i} changed")
            continue
        ink = [
            y
            for y in range(top, top + 90)
            if any(original.pixelColor(x, y).value() < 128 for x in range(40, 600))
        ]
        if not ink or any(masked.pixelColor(x, y).value() for y in ink for x in range(1100)):
            raise RuntimeError(f"Incomplete masking on row {i}")
    print(f"Masked {len(sensitive)} rows, preserved {len(lines) - len(sensitive)}")


if __name__ == "__main__":
    app = QGuiApplication(["ocr-check", "-platform", "windows"])
    check(
        [
            "Lesson number three",
            "Password: DEMO ONLY",
            "API key: EXAMPLE ONLY",
            "Student ID: 000000",
            "End of lesson",
        ],
        {1, 2, 3},
    )
    check(
        [
            "Student ID: 12345678",
            "Candidate ID: 12345678",
            "Registration Number: 12345678",
            "Student ID: 000000",
            "End of lesson",
        ],
        {0, 1, 2, 3},
    )
    try:
        mask_cloud_image(sample([]))
    except ValueError:
        print("Blank image rejected")
    else:
        raise RuntimeError("Blank image accepted")
