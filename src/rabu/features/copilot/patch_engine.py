"""Session-local, explicitly confirmed single-file text edits."""

import os
import re
import stat
from difflib import unified_diff
from hashlib import sha256
from pathlib import Path
from tempfile import NamedTemporaryFile
from uuid import uuid4

from rabu.domain.models import PatchPreview
from rabu.verification.python_checks import verify_python_source

__all__ = ["PatchEngine", "PatchPreview"]

_LIMIT = 256 * 1024
_HUNK = re.compile(r"@@ -(\d{1,6})(?:,(\d{1,6}))? \+(\d{1,6})(?:,(\d{1,6}))? @@(?: .*)?")


def _check_node(path: Path) -> None:
    info = path.lstat()
    if (
        stat.S_ISLNK(info.st_mode)
        or getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
    ):
        raise ValueError("Links and junctions are not allowed")


def _identity(info: os.stat_result) -> tuple[int, int]:
    return info.st_dev, info.st_ino


def _digest(data: bytes) -> str:
    return sha256(data).hexdigest()[:32]


def _read(path: Path) -> bytes:
    _check_node(path)
    info = path.stat()
    if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
        raise ValueError("Select one ordinary file")
    with path.open("rb") as f:
        opened = os.fstat(f.fileno())
        if _identity(opened) != _identity(info) or opened.st_nlink != 1:
            raise ValueError("File changed while opening")
        raw = f.read(_LIMIT + 1)
    if len(raw) > _LIMIT or b"\x00" in raw:
        raise ValueError("File exceeds text limits")
    return raw


def _atomic(path: Path, data: bytes) -> None:
    staging = None
    try:
        with NamedTemporaryFile(dir=path.parent, delete=False) as fp:
            staging = Path(fp.name)
            fp.write(data)
            fp.flush()
            os.fsync(fp.fileno())
        os.replace(staging, path)
    finally:
        if staging is not None:
            staging.unlink(missing_ok=True)


def _apply_hunks(source: str, diff: str, name: str) -> str:
    if len(diff.encode()) > 65536 or "\x00" in diff:
        raise ValueError("Invalid patch size or encoding")
    lines = diff.replace("\r\n", "\n").removesuffix("\n").split("\n")
    if len(lines) > 1000 or len(lines) < 4 or "\r" in "".join(lines):
        raise ValueError("Expected a bounded unified diff")
    if lines[:2] not in ([f"--- a/{name}", f"+++ b/{name}"], [f"--- {name}", f"+++ {name}"]):
        raise ValueError("Both headers must name the approved file")
    eol = "\r\n" if "\r\n" in source else "\n"
    normalized = source.replace(eol, "\n")
    if "\r" in normalized or (eol == "\r\n" and "\n" in source.replace(eol, "")):
        raise ValueError("Mixed line endings")
    old = normalized.removesuffix("\n").split("\n") if source else []
    output: list[str] = []
    cursor = 0
    i = 2
    while i < len(lines):
        match = _HUNK.fullmatch(lines[i])
        if not match:
            raise ValueError("Missing hunk header")
        a, n, b, m = (int(v or 1) for v in match.groups())
        start = a - 1 if n else a
        if not cursor <= start <= len(old):
            raise ValueError("Invalid or overlapping hunks")
        output.extend(old[cursor:start])
        cursor = start
        size = len(output)
        if size != (b - 1 if m else b):
            raise ValueError("Invalid output position")
        i += 1
        while i < len(lines) and not lines[i].startswith("@@"):
            line = lines[i]
            if not line or line[0] not in " +-":
                raise ValueError("Unsupported diff syntax")
            if line[0] != "+":
                if cursor >= len(old) or old[cursor] != line[1:]:
                    raise ValueError("Context mismatch")
                cursor += 1
            if line[0] != "-":
                output.append(line[1:])
            i += 1
        if cursor - start != n or len(output) - size != m:
            raise ValueError("Incorrect hunk size")
    output.extend(old[cursor:])
    result = eol.join(output) + (eol if output and (not source or source.endswith("\n")) else "")
    if result == source or len(result.encode()) > _LIMIT:
        raise ValueError("Empty or oversized change")
    return result


class PatchEngine:
    """One explicit opt-in, one approved file, one outstanding preview."""

    def __init__(self, workspace: Path, approved_file: Path, *, enabled: bool = False):
        if enabled is not True:
            raise PermissionError("Co-Pilot is disabled")
        self.root = workspace.absolute()
        self._root_id = _identity(self.root.lstat())
        self.relative = (
            approved_file.relative_to(self.root) if approved_file.is_absolute() else approved_file
        )
        if self.root.anchor.startswith("\\\\") or not self.relative.parts or self.relative.anchor:
            raise ValueError("Choose a local workspace file")
        for part in (*self.root.parts[1:], *self.relative.parts):
            if (
                part.casefold()
                in (".data", ".git", "..", ".ssh", ".aws", ".venv", "id_rsa", "id_ed25519")
                or part.casefold().startswith(".env")
                or part.casefold().endswith((".pem", ".pfx", ".key", ".p12"))
                or part.endswith((" ", "."))
                or ":" in part
                or getattr(os.path, "isreserved", lambda name: Path(name).is_reserved())(part)
            ):
                raise ValueError("Protected path")
        self._preview: PatchPreview | None = None
        self._undo: tuple[Path, bytes, bytes] | None = None
        self._approved_id = _identity(self._target().lstat())
        self._key = _digest(self.relative.as_posix().casefold().encode())

    def _target(self) -> Path:
        path = self.root / self.relative
        for parent in reversed(path.parents):
            _check_node(parent)
        _check_node(path)
        if _identity(self.root.lstat()) != self._root_id:
            raise ValueError("Workspace changed")
        if path.resolve(strict=True) != path or self.root.resolve(strict=True) != self.root:
            raise ValueError("Ambiguous file path")
        return path

    def _approved(self) -> Path:
        path = self._target()
        if _identity(path.lstat()) != self._approved_id:
            raise ValueError("Reapprove the replaced file")
        return path

    def preview(self, diff: str) -> PatchPreview:
        self._preview = None
        path = self._approved()
        before = _read(path).decode("utf-8")
        name = self.relative.as_posix()
        after = _apply_hunks(before, diff, name)
        if path.suffix.lower() in (".py", ".pyw", ".pyi") and not verify_python_source(after).valid:
            raise ValueError("Invalid Python syntax")
        self._preview = PatchPreview(name, diff, before, after)
        return self._preview

    def _backups(self, *, create: bool) -> Path:
        path = self.root
        for part in (".data", "backups"):
            path = path / part
            if create:
                path.mkdir(exist_ok=True)
            _check_node(path)
            if path.resolve(strict=True) != path:
                raise ValueError("Invalid backup directory")
        return path

    def snapshots(self) -> list[Path]:
        """List backups for this exact workspace-relative path only."""
        self._approved()
        try:
            folder = self._backups(create=False)
        except FileNotFoundError:
            return []
        allowed = re.compile(
            re.escape(self._key) + r"\.[0-9a-f]{32}\.[0-9a-f]{32}\.[0-9a-f]{8}\.bak"
        )
        files = [p for p in folder.glob(self._key + ".*.bak") if allowed.fullmatch(p.name)]
        for path in files:
            _check_node(path)
        return sorted(files, key=lambda p: p.lstat().st_mtime_ns, reverse=True)

    def _snapshot_bytes(self, backup: Path) -> bytes:
        if backup not in self.snapshots():
            raise ValueError("Unrecognized snapshot")
        before = _read(backup)
        if _digest(before) != backup.name.split(".")[2]:
            raise ValueError("Changed backup")
        return before

    def restore_diff(self, backup: Path) -> str:
        """Generate a bounded reverse proposal. Normal preview and apply are still required."""
        self._preview = None
        before = self._snapshot_bytes(backup)
        current = _read(self._approved())
        if _digest(current) != backup.name.split(".")[1]:
            raise ValueError("Target no longer matches the patched version")
        name = self.relative.as_posix()
        source = current.decode("utf-8")
        original = before.decode("utf-8")

        def lines(text: str) -> list[str]:
            return text.replace("\r\n", "\n").removesuffix("\n").split("\n") if text else []

        patch = (
            "\n".join(
                unified_diff(lines(source), lines(original), "a/" + name, "b/" + name, lineterm="")
            )
            + "\n"
        )
        if _apply_hunks(source, patch, name) != original:
            raise ValueError("This snapshot requires manual comparison")
        return patch

    def remove_snapshot(self, backup: Path, *, confirmed: bool = False) -> None:
        if confirmed is not True or (self._undo and backup == self._undo[0]):
            raise PermissionError("Keep the active rollback snapshot")
        self._snapshot_bytes(backup)
        backup.unlink()

    def apply(self, preview: PatchPreview, *, confirmed: bool = False) -> Path:
        if confirmed is not True or preview is not self._preview or self._preview is None:
            raise PermissionError("Confirm the current preview")
        self._preview = None
        before, after = preview.before.encode(), preview.after.encode()
        path = self._approved()
        if _read(path) != before:
            raise ValueError("File changed since preview")
        backup = (
            self._backups(create=True)
            / f"{self._key}.{_digest(after)}.{_digest(before)}.{uuid4().hex[:8]}.bak"
        )
        if backup.exists() or backup.is_symlink():
            raise ValueError("Snapshot already exists")
        _atomic(backup, before)
        if _read(self._approved()) != before or _read(backup) != before:
            raise ValueError("File changed during backup")
        _atomic(path, after)
        self._approved_id = _identity(path.lstat())
        self._undo = (backup, before, after)
        return backup

    def rollback(self) -> None:
        if self._undo is None:
            raise PermissionError("No confirmed patch to undo")
        backup, before, after = self._undo
        path = self._approved()
        if (
            self._backups(create=False) != backup.parent
            or _read(backup) != before
            or _read(path) != after
        ):
            raise ValueError("Backup or current file changed")
        _atomic(path, before)
        self._approved_id = _identity(path.lstat())
        self._undo = None
        self._preview = None
