"""Offline release checks use synthetic ZIP entries and public demo assets."""

from pathlib import Path
from zipfile import ZipFile

import pytest

from scripts.verify_archive import verify, verify_build_output
from scripts.windows_installer import generate

ROOT = Path(__file__).resolve().parents[2]


def test_build_verifier_only_reads_expected_output(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    candidate(tmp_path / "other.zip")
    with pytest.raises(FileNotFoundError):
        verify_build_output()
    expected = tmp_path / "Rabu-Windows.zip"
    candidate(expected)
    assert verify_build_output() == verify(expected, ROOT)
    assert not expected.with_suffix(".zip.sha256").exists()


def test_per_user_installer_preserves_profile_and_upgrade_identity(tmp_path):
    (tmp_path / "Rabu.exe").write_bytes(b"fixture")
    first = generate(tmp_path, "0.1.1")
    second = generate(tmp_path, "0.1.2")
    assert first.find(".//Package").get("InstallScope") == "perUser"
    assert first.find(".//Product").get("UpgradeCode") == second.find(".//Product").get(
        "UpgradeCode"
    )
    assert first.find(".//MajorUpgrade") is not None
    assert [c.get("Guid") for c in first.iter("Component")] == [
        c.get("Guid") for c in second.iter("Component")
    ]
    assert {s.get("Arguments") for s in first.iter("Shortcut")} == {None, "--demo-mode"}
    assert all(s.get("WorkingDirectory") == "RABUPROFILE" for s in first.iter("Shortcut"))
    assert first.find(".//Directory[@Id='RABUPROFILE']//File") is None


@pytest.mark.parametrize("version", ["1.2", "1.2.65536", "256.0.1", "0.-1.0"])
def test_invalid_windows_version(tmp_path, version):
    with pytest.raises(ValueError):
        generate(tmp_path, version)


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
        "Rabu/_internal/.ENV.local",
        "Rabu/identity.PFX",
        "Rabu/identity.p12",
        "Rabu/history.sqlite3-wal",
        "Rabu/rabu.EXE",
    ],
)
def test_block_unexpected_entries(tmp_path, extra):
    path = tmp_path / "test.zip"
    candidate(path, extra)
    with pytest.raises(ValueError, match="Unexpected archive entry"):
        verify(path, ROOT)
