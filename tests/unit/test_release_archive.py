"""Offline release checks use synthetic ZIP entries and public demo assets."""

from pathlib import Path
from zipfile import ZipFile

import pytest

from scripts.verify_archive import verify

ROOT = Path(__file__).resolve().parents[2]


def candidate(path, extra=None, corrupt=False):
    with ZipFile(path, "w") as z:
        z.writestr("Rabu/Rabu.exe", b"stub")
        z.writestr("Rabu/_internal/PySide6/plugins/imageformats/qwebp.dll", b"stub")
        desktop = ROOT / "src/rabu/desktop"
        for f in [
            *desktop.glob("golden/*-176.webp"),
            desktop / "snore.wav",
            desktop / "companion.png",
            *ROOT.glob("demo/fixtures/*_case.json"),
        ]:
            rel = f.relative_to(ROOT).as_posix().removeprefix("src/")
            z.writestr(
                "Rabu/_internal/" + rel,
                b"wrong" if corrupt and f.name == "snore.wav" else f.read_bytes(),
            )
        if extra:
            z.writestr(extra, b"synthetic")


def test_package_assets(tmp_path):
    path = tmp_path / "test.zip"
    candidate(path)
    assert len(verify(path, ROOT)) == 64
    candidate(path, corrupt=True)
    with pytest.raises(ValueError, match="Wrong packaged asset"):
        verify(path, ROOT)


@pytest.mark.parametrize(
    "extra",
    [
        "Rabu/.data/key",
        "Rabu/../escape",
        "Rabu/world.blend",
        "Rabu/user.sqlite3",
        "Rabu/.env",
        "Rabu/rabu.EXE",
    ],
)
def test_block_unexpected_entries(tmp_path, extra):
    path = tmp_path / "test.zip"
    candidate(path, extra)
    with pytest.raises(ValueError, match="Unexpected archive entry"):
        verify(path, ROOT)
