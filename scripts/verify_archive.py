"""Validate the exact Windows package before isolated demo execution."""

import hashlib
import zipfile
from pathlib import Path


def verify(archive: Path, source: Path) -> str:
    base = "Rabu/_internal/"
    required = {"Rabu/Rabu.exe", base + "PySide6/plugins/imageformats/qwebp.dll"}
    inputs = [source / "demo/fixtures" / f"{k}_case.json" for k in ("bug", "workflow")]
    desktop = source / "src/rabu/desktop"
    sheets = sorted((desktop / "golden").glob("*-176.webp"))
    if len(sheets) != 17:
        raise ValueError("Incomplete Golden avatar")
    inputs.extend([desktop / "companion.png", desktop / "snore.wav", *sheets])
    with archive.open("rb") as stream, zipfile.ZipFile(stream) as z:
        seen = set()
        for info in z.infolist():
            name = info.filename.replace(chr(92), "/")
            parts = name.lower().rstrip("/").split("/")
            if (
                not name.startswith("Rabu/")
                or ":" in name
                or name.casefold() in seen
                or any(
                    p in ("", "..", ".", "rabu3d", ".git", ".codex", ".agents", "__pycache__")
                    or p.startswith((".env", ".data", "blender"))
                    or p.endswith((" ", "."))
                    for p in parts
                )
                or Path(parts[-1]).suffix
                in {
                    ".sqlite",
                    ".sqlite3",
                    ".db",
                    ".blend",
                    ".glb",
                    ".bak",
                    ".pem",
                    ".key",
                    ".ini",
                    ".pfx",
                    ".p12",
                }
                or parts[-1].endswith(("-wal", "-shm", "-journal"))
                or (info.external_attr >> 16) & 0o170000 == 0o120000
            ):
                raise ValueError("Unexpected archive entry")
            seen.add(name.casefold())
        if required.difference(z.namelist()) or z.testzip() is not None:
            raise ValueError("Missing runtime files or damaged ZIP")
        for item in inputs:
            rel = item.relative_to(source).as_posix().removeprefix("src/")
            if z.read(base + rel) != item.read_bytes():
                raise ValueError(f"Wrong packaged asset {rel}")
        stream.seek(0)
        return hashlib.file_digest(stream, "sha256").hexdigest()


def verify_build_output() -> str:
    """Check the fixed release filename inside the current build directory."""
    folder = Path.cwd().resolve()
    archive = folder / "Rabu-Windows.zip"
    if archive.is_symlink() or archive.resolve().parent != folder:
        raise ValueError("Release archive must be inside the build directory")
    return verify(archive, Path(__file__).resolve().parents[1])


if __name__ == "__main__":
    print(verify_build_output())
