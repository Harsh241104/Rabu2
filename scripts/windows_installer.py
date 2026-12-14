"""Generate a per-user WiX 3 installer from an already verified Rabu ZIP."""

import argparse
import hashlib
import uuid
import zipfile
from pathlib import Path
from xml.etree.ElementTree import Element, ElementTree
from xml.etree.ElementTree import SubElement as add

from scripts.verify_archive import verify

UPGRADE = "3FA6B294-E845-40B0-863D-5EDC893A7A2C"


def identifier(path: str) -> str:
    return "I" + hashlib.sha256(path.casefold().encode()).hexdigest()[:32]


def component(parent: Element, feature: Element, key: str) -> Element:
    cid = identifier("component/" + key)
    add(feature, "ComponentRef", Id=cid)
    guid = uuid.uuid5(uuid.UUID(UPGRADE), key.casefold())
    return add(parent, "Component", Id=cid, Guid=str(guid))


def generate(folder: Path, version: str) -> Element:
    major, minor, build = map(int, version.split("."))
    if not (0 <= major <= 255 and 0 <= minor <= 255 and 0 <= build <= 65535):
        raise ValueError("Invalid Windows Installer version")
    root = Element("Wix", xmlns="http://schemas.microsoft.com/wix/2006/wi")
    product = add(
        root,
        "Product",
        Id="*",
        Name="Rabu",
        Language="1033",
        Manufacturer="Rabu",
        Version=version,
        UpgradeCode=UPGRADE,
    )
    add(
        product,
        "Package",
        InstallerVersion="500",
        Compressed="yes",
        InstallScope="perUser",
        InstallPrivileges="limited",
        Platform="x64",
    )
    add(
        product,
        "MajorUpgrade",
        DowngradeErrorMessage="A newer Rabu is already installed.",
        Schedule="afterInstallInitialize",
    )
    add(product, "MediaTemplate", EmbedCab="yes")
    feature = add(product, "Feature", Id="Companion", Title="Rabu", Level="1")
    target = add(product, "Directory", Id="TARGETDIR", Name="SourceDir")
    local = add(target, "Directory", Id="LocalAppDataFolder")
    programs = add(local, "Directory", Id="UserPrograms", Name="Programs")
    install = add(programs, "Directory", Id="INSTALLFOLDER", Name="Rabu")
    profile = add(local, "Directory", Id="RABUPROFILE", Name="Rabu")
    # Only the application tree is managed. Keep user files on uninstall.
    add(component(profile, feature, "profile"), "CreateFolder")
    dirs = {folder: install}
    for path in sorted(folder.rglob("*")):
        key = path.relative_to(folder).as_posix()
        if path.is_dir():
            dirs[path] = add(dirs[path.parent], "Directory", Id=identifier(key), Name=path.name)
        else:
            item = component(dirs[path.parent], feature, key)
            add(item, "File", Id=identifier(key), Source=str(path), KeyPath="yes")
    menu = add(target, "Directory", Id="ProgramMenuFolder")
    shortcuts = component(menu, feature, "start-menu")
    for name, args in (("Rabu", ""), ("Rabu Offline Demo", "--demo-mode")):
        shortcut = add(
            shortcuts,
            "Shortcut",
            Id=identifier(name),
            Name=name,
            Target="[INSTALLFOLDER]Rabu.exe",
            WorkingDirectory="RABUPROFILE",
        )
        if args:
            shortcut.set("Arguments", args)
    add(
        shortcuts,
        "RegistryValue",
        Root="HKCU",
        Key=r"Software\Rabu\Installer",
        Name="Shortcuts",
        Type="integer",
        Value="1",
        KeyPath="yes",
    )
    return root


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("archive", type=Path)
    parser.add_argument("work", type=Path)
    parser.add_argument("version")
    args = parser.parse_args()
    digest = verify(args.archive, Path(__file__).resolve().parents[1])
    if args.archive.with_suffix(".zip.sha256").read_text().split()[0] != digest:
        raise ValueError("Release checksum mismatch")
    args.work.mkdir(parents=True, exist_ok=False)
    with zipfile.ZipFile(args.archive) as z:
        names = {name.casefold() for name in z.namelist()}
        for notice in ("LGPL-3.0-only.txt", "GPL-3.0-only.txt", "LICENSE.txt", "THIRD-PARTY.txt"):
            if "rabu/_internal/licenses/" + notice.casefold() not in names:
                raise ValueError("Missing distribution notices")
        if any(
            "virtualkeyboard" in name or name.endswith(("qpdf.dll", "qt6pdf.dll")) for name in names
        ):
            raise ValueError("Unexpected optional Qt component")
        z.extractall(args.work)
    tree = generate(args.work.resolve() / "Rabu", args.version)
    ElementTree(tree).write(args.work / "Rabu.wxs", encoding="utf-8", xml_declaration=True)


if __name__ == "__main__":
    main()
