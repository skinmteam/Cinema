#!/usr/bin/env python3
"""Build a Kodi add-on repository from ZIP packages in packages/."""
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
from xml.etree import ElementTree as ET
import hashlib
import shutil

ROOT = Path(__file__).resolve().parents[1]
PACKAGES = ROOT / "packages"
SITE = ROOT / "site"
REPOSITORY_XML = ROOT / "repository.cinema" / "addon.xml"


def read_addon_manifest(archive):
    candidates = [
        name for name in archive.namelist()
        if name.endswith("/addon.xml") or name == "addon.xml"
    ]
    if len(candidates) != 1:
        raise ValueError(
            f"{archive.filename}: expected exactly one addon.xml, found {len(candidates)}"
        )

    manifest_path = candidates[0]
    root = ET.fromstring(archive.read(manifest_path))
    addon_id = root.attrib.get("id", "")
    version = root.attrib.get("version", "")
    if not addon_id or not version:
        raise ValueError(f"{archive.filename}: addon.xml is missing id/version")

    parent = manifest_path.rsplit("/", 1)[0] if "/" in manifest_path else ""
    if parent != addon_id:
        raise ValueError(
            f"{archive.filename}: top folder must be '{addon_id}/', got '{parent}/'"
        )

    if root.find("./extension[@point='xbmc.gui.skin']") is not None:
        addon_type = "skin"
    else:
        addon_type = "addon"

    return root, parent, addon_id, version, addon_type


def version_key(version):
    try:
        parts = tuple(int(part) for part in version.split("."))
    except ValueError as error:
        raise ValueError(f"Add-on version must be numeric semantic version: {version}") from error
    if len(parts) != 3:
        raise ValueError(f"Add-on version must be major.minor.patch: {version}")
    return parts


def latest_packages():
    selected = {}
    for package in sorted(PACKAGES.glob("*.zip")):
        with ZipFile(package) as archive:
            _, _, addon_id, version, _ = read_addon_manifest(archive)
        current = selected.get(addon_id)
        if current is None or version_key(version) > version_key(current[1]):
            selected[addon_id] = (package, version)
        elif version_key(version) == version_key(current[1]) and package != current[0]:
            raise ValueError(
                f"Multiple ZIPs for {addon_id} have version {version}; keep only one package."
            )
    return [item[0] for item in selected.values()]


def main():
    if SITE.exists():
        shutil.rmtree(SITE)
    SITE.mkdir(parents=True)

    repo_root = ET.parse(REPOSITORY_XML).getroot()
    repo_version = repo_root.attrib["version"]

    # The standalone repository manifest keeps its declaration.
    repo_manifest = ET.tostring(
        repo_root, encoding="utf-8", xml_declaration=True
    )
    # Embedded add-on entries must NOT contain XML declarations.
    catalog_entries = [
        ET.tostring(repo_root, encoding="utf-8", xml_declaration=False)
    ]
    published = []

    packages = latest_packages()
    for package in packages:
        with ZipFile(package) as archive:
            root, prefix, addon_id, version, addon_type = read_addon_manifest(archive)

            if addon_id == "repository.cinema":
                raise ValueError(
                    "The repository ZIP is generated automatically; "
                    "do not put it in packages/."
                )

            target_dir = SITE / addon_id
            target_dir.mkdir(parents=True, exist_ok=True)
            shutil.copy2(package, target_dir / f"{addon_id}-{version}.zip")

            for source, destination in (
                (f"{prefix}/resources/icon.png", target_dir / "icon.png"),
                (f"{prefix}/resources/fanart.jpg", target_dir / "fanart.jpg"),
                (f"{prefix}/changelog.txt", target_dir / f"changelog-{version}.txt"),
            ):
                try:
                    (target_dir / destination.name).write_bytes(archive.read(source))
                except KeyError:
                    pass

            catalog_entries.append(
                ET.tostring(root, encoding="utf-8", xml_declaration=False)
            )
            dependencies = [
                item.attrib["addon"]
                for item in root.findall("./requires/import")
                if item.attrib.get("addon")
            ]
            published.append((addon_id, version, addon_type, dependencies))

    repo_dir = SITE / "repository.cinema"
    repo_dir.mkdir(parents=True, exist_ok=True)
    repo_zip = repo_dir / f"repository.cinema-{repo_version}.zip"
    with ZipFile(repo_zip, "w", ZIP_DEFLATED) as archive:
        archive.writestr("repository.cinema/addon.xml", repo_manifest)
    shutil.copy2(repo_zip, SITE / repo_zip.name)

    master = (
        b'<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
        b"<addons>\n"
        + b"\n".join(catalog_entries)
        + b"\n</addons>\n"
    )

    parsed_master = ET.fromstring(master)
    if parsed_master.tag != "addons":
        raise ValueError("Generated addons.xml has an invalid root element.")

    skin_entries = [item for item in published if item[2] == "skin"]
    if packages and not skin_entries:
        raise ValueError(
            "No skin add-on found: expected an xbmc.gui.skin extension."
        )

    (SITE / "addons.xml").write_bytes(master)
    (SITE / "addons.xml.md5").write_text(
        hashlib.md5(master).hexdigest(), encoding="ascii"
    )

    source_icon = ROOT / "icon.svg"
    if source_icon.exists():
        shutil.copy2(source_icon, SITE / "icon.svg")

    (SITE / "index.html").write_text(
        '<!doctype html><html><head><meta charset="utf-8">'
        '<title>Index of /Cinema/</title></head><body>'
        f'<a href="repository.cinema-{repo_version}.zip">'
        f'repository.cinema-{repo_version}.zip</a>'
        '</body></html>',
        encoding="utf-8",
    )

    print(
        "Add-ons publicados:",
        ", ".join(
            f"{addon_id} {version} ({kind})"
            for addon_id, version, kind, _ in published
        ) if published else "(nenhum; repositório inicial)",
    )
    print(f"addons.xml válido; skins no catálogo: {len(skin_entries)}")


if __name__ == "__main__":
    main()
