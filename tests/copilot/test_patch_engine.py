import os
from dataclasses import replace
from pathlib import Path

import pytest
from PySide6.QtWidgets import QFileDialog, QMessageBox, QWidget

from rabu.features.copilot.dialog import PatchDialog
from rabu.features.copilot.patch_engine import PatchEngine

DIFF = """--- a/test.py
+++ b/test.py
@@ -1 +1 @@
-x=1
+x=2
"""


@pytest.fixture
def target(tmp_path):
    path = tmp_path / "test.py"
    path.write_bytes(b"x=1\r\n")
    return path


def test_explicit_approval_backup_rollback(target):
    with pytest.raises(PermissionError):
        PatchEngine(target.parent, target)
    engine = PatchEngine(target.parent, target, enabled=True)
    preview = engine.preview(DIFF)
    assert preview.after == "x=2\r\n"
    with pytest.raises(PermissionError):
        engine.apply(preview)
    with pytest.raises(PermissionError):
        engine.apply(replace(preview, after="x=4"), confirmed=True)
    assert not (target.parent / ".data").exists()
    backup = engine.apply(preview, confirmed=True)
    assert backup.parent == target.parent / ".data/backups"
    assert backup.read_bytes() == b"x=1\r\n"
    assert target.read_bytes() == b"x=2\r\n"
    with pytest.raises(PermissionError):
        engine.apply(preview, confirmed=True)
    engine.rollback()
    assert target.read_bytes() == backup.read_bytes()


@pytest.mark.parametrize(
    "name",
    [
        "../test.py",
        ".data/test.py",
        ".DATA/test.py",
        ".git/config",
        "test.py:stream",
        "sub/../test.py",
    ],
)
def test_block_unsafe_paths(target, name):
    with pytest.raises(ValueError):
        PatchEngine(target.parent, Path(name), enabled=True)


@pytest.mark.parametrize(
    "patch",
    [
        DIFF.replace("x=2", "x="),
        DIFF.replace("test.py", "other.py"),
        DIFF.replace("x=1", "x=0"),
        DIFF * 2,
        DIFF + "a" * 65537,
        DIFF.replace("-1 ", "-1,2 "),
    ],
)
def test_reject_invalid_proposal(target, patch):
    engine = PatchEngine(target.parent, target, enabled=True)
    with pytest.raises(ValueError):
        engine.preview(patch)
    assert target.read_bytes() == b"x=1\r\n"


def test_stale_and_no_execution(target, monkeypatch):
    monkeypatch.chdir(target.parent)
    engine = PatchEngine(target.parent, target, enabled=True)
    preview = engine.preview(DIFF.replace("x=2", "open('executed','w')"))
    assert not Path("executed").exists()
    target.write_bytes(b"x=3")
    with pytest.raises(ValueError):
        engine.apply(preview, confirmed=True)
    assert target.read_bytes() == b"x=3"


def test_atomic_fail_and_rollback_guard(target, monkeypatch):
    engine = PatchEngine(target.parent, target, enabled=True)
    preview = engine.preview(DIFF)
    with monkeypatch.context() as m:

        def fail(*args):
            raise OSError

        m.setattr(os, "replace", fail)
        with pytest.raises(OSError):
            engine.apply(preview, confirmed=True)
    assert target.read_bytes() == b"x=1\r\n"
    backup = engine.apply(engine.preview(DIFF), confirmed=True)
    target.write_bytes(b"newer")
    with pytest.raises(ValueError):
        engine.rollback()
    assert target.read_bytes() == b"newer"
    target.write_bytes(b"x=2\r\n")
    backup.write_bytes(b"modified")
    with pytest.raises(ValueError):
        engine.rollback()


def test_dialog_opt_in_and_undo(qtbot, target, monkeypatch):
    monkeypatch.chdir(target.parent)
    parent = QWidget()
    qtbot.addWidget(parent)
    dialog = PatchDialog(parent)
    assert not dialog.choose.isEnabled() and not dialog.write.isEnabled()
    monkeypatch.setattr(QFileDialog, "getOpenFileName", lambda *a, **kw: (str(target), ""))
    monkeypatch.setattr(QMessageBox, "warning", lambda *a: pytest.fail("Unexpected dialog warning"))
    dialog.toggle.click()
    dialog.choose.click()
    dialog.diff.setPlainText(DIFF)
    dialog.review.click()
    assert dialog.after.toPlainText() == "x=2\n"
    dialog.diff.clear()
    assert not dialog.write.isEnabled()
    dialog.diff.setPlainText(DIFF)
    dialog.review.click()
    monkeypatch.setattr(QMessageBox, "question", lambda *a: QMessageBox.StandardButton.No)
    dialog.write.click()
    assert target.read_bytes() == b"x=1\r\n"
    monkeypatch.setattr(QMessageBox, "question", lambda *a: QMessageBox.StandardButton.Yes)
    dialog.write.click()
    assert target.read_bytes() == b"x=2\r\n"
    dialog.undo.click()
    assert target.read_bytes() == b"x=1\r\n"
    assert not dialog.toggle.isChecked()


def test_reject_link_and_mixed_endings(target, tmp_path):
    link = tmp_path / "alias.py"
    os.link(target, link)
    with pytest.raises(ValueError):
        PatchEngine(tmp_path, link, enabled=True).preview(DIFF.replace("test.py", "alias.py"))
    link.unlink()
    target.write_bytes(b"x=1\r\ny=2\n")
    with pytest.raises(ValueError, match="Mixed"):
        PatchEngine(tmp_path, target, enabled=True).preview(DIFF)


def test_multiple_hunks_preserve_context(target):
    target.write_bytes(b"x=1\ny=2\nz=3\n")
    engine = PatchEngine(target.parent, target, enabled=True)
    preview = engine.preview(DIFF + "@@ -3 +3 @@\n-z=3\n+z=4\n")
    assert preview.after == "x=2\ny=2\nz=4\n"


def test_reopen_restore_and_manage_snapshots(target):
    engine = PatchEngine(target.parent, target, enabled=True)
    backup = engine.apply(engine.preview(DIFF), confirmed=True)
    with pytest.raises(PermissionError):
        engine.remove_snapshot(backup, confirmed=True)
    fresh = PatchEngine(target.parent, target, enabled=True)
    assert fresh.snapshots() == [backup]
    patch = fresh.restore_diff(backup)
    preview = fresh.preview(patch)
    assert preview.after == "x=1\r\n"
    assert target.read_bytes() == b"x=2\r\n"
    with pytest.raises(PermissionError):
        fresh.apply(preview)
    fresh.apply(preview, confirmed=True)
    assert target.read_bytes() == b"x=1\r\n"
    with pytest.raises(ValueError):
        fresh.restore_diff(backup)
    with pytest.raises(PermissionError):
        fresh.remove_snapshot(backup)
    fresh.remove_snapshot(backup, confirmed=True)
    assert not backup.exists() and len(fresh.snapshots()) == 1


def test_refuse_protected_and_stale_file(target):
    with pytest.raises(ValueError):
        PatchEngine(target.parent, Path(".env.local"), enabled=True)
    engine = PatchEngine(target.parent, target, enabled=True)
    preview = engine.preview(DIFF)
    new = target.with_name("other.py")
    new.write_bytes(target.read_bytes())
    os.replace(new, target)
    with pytest.raises(ValueError):
        engine.apply(preview, confirmed=True)
    assert not (target.parent / ".data").exists()


def test_reopen_backup_ui_and_revoke_on_close(target, qtbot, monkeypatch):
    monkeypatch.chdir(target.parent)
    engine = PatchEngine(target.parent, target, enabled=True)
    engine.apply(engine.preview(DIFF), confirmed=True)
    parent = QWidget()
    qtbot.addWidget(parent)
    dialog = PatchDialog(parent)
    monkeypatch.setattr(QFileDialog, "getOpenFileName", lambda *a, **kw: (str(target), ""))
    monkeypatch.setattr(QMessageBox, "warning", lambda *a: pytest.fail("Unexpected warning"))
    dialog.toggle.click()
    dialog.choose.click()
    assert dialog.snapshots.count() == 1
    dialog.restore.click()
    assert dialog.write.isEnabled() and dialog.after.toPlainText() == "x=1\n"
    monkeypatch.setattr(QMessageBox, "question", lambda *a: QMessageBox.StandardButton.Yes)
    dialog.write.click()
    assert target.read_bytes() == b"x=1\r\n"
    dialog.reject()
    assert dialog.engine is None and not dialog.toggle.isChecked()
    assert not dialog.diff.toPlainText()
