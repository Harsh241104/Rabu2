"""Validate the exact Windows package before isolated demo execution."""

import hashlib
import sys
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
    with zipfile.ZipFile(archive) as z:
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
                in {".sqlite", ".sqlite3", ".db", ".blend", ".glb", ".bak", ".pem", ".key", ".ini"}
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
    with archive.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


if __name__ == "__main__":
    path = Path(sys.argv[1])
    digest = verify(path, Path(__file__).resolve().parents[1])
    path.with_suffix(".zip.sha256").write_text(f"{digest}  {path.name}\n", encoding="ascii")
    print(digest)
