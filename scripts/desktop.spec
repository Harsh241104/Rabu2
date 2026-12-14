# Local Windows desktop build. Include only the two deterministic demo fixtures.
import sys
from pathlib import Path
from importlib.metadata import version

root = Path(SPECPATH).parent
desktop = root / "src/rabu/desktop"
notices = Path(workpath) / "THIRD-PARTY.txt"
notices.parent.mkdir(parents=True, exist_ok=True)
notices.write_text(
    "Rabu uses the following dynamically linked libraries.\n"
    f"Qt / PySide6 {version('PySide6')} and Shiboken {version('shiboken6')}\n"
    "Copyright The Qt Company Ltd and other contributors.\n"
    "LGPL version 3. See LGPL-3.0-only.txt and GPL-3.0-only.txt.\n"
    "Library replacement and reverse engineering for debugging library modifications are permitted.\n"
    "https://download.qt.io/official_releases/qt/\n"
    "https://code.qt.io/cgit/pyside/pyside-setup.git/\n"
    f"CPython {sys.version.split()[0]} - see LICENSE.txt.\n"
    f"PyInstaller {version('pyinstaller')} bootloader with distribution exception.\n"
    "https://pyinstaller.org/en/stable/license.html\n", encoding="utf-8"
)
data = [
    (str(root / "demo/fixtures" / name), "demo/fixtures")
    for name in ("bug_case.json", "workflow_case.json")
]
data += [(str(desktop / name), "rabu/desktop") for name in ("companion.png", "snore.wav")]
data += [
    (str(desktop / "golden/*-176.webp"), "rabu/desktop/golden"),
    (str(root / "scripts/qt-licenses/*.txt"), "licenses"),
    (str(Path(sys.base_prefix) / "LICENSE.txt"), "licenses"),
    (str(notices), "licenses"),
]
a = Analysis([str(desktop.parent / "desktop_entry.py")], pathex=[str(root / "src")], datas=data)
# QtWidgets pulls optional PDF and virtual keyboard plug-ins into the bundle.
# Neither is used by the desktop tutor.
unused = {"qpdf.dll", "qt6pdf.dll", "qtvirtualkeyboardplugin.dll", "qt6virtualkeyboard.dll"}
a.binaries = [item for item in a.binaries if Path(item[0]).name.lower() not in unused]
pyz = PYZ(a.pure)
exe = EXE(pyz, a.scripts, [], exclude_binaries=True, name="Rabu", console=False, upx=False)
coll = COLLECT(exe, a.binaries, a.datas, name="Rabu", upx=False)
