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
    candidates = [n for n in archive.namelist() if n.endswith("/addon.xml") or n == "addon.xml"]
    if len(candidates) != 1:
        raise ValueError(f"{archive.filename}: expected exactly one addon.xml, found {len(candidates)}")
    manifest_path = candidates[0]
    root = ET.fromstring(archive.read(manifest_path))
    addon_id = root.attrib.get("id", "")
    version = root.attrib.get("version", "")
    if not addon_id or not version:
        raise ValueError(f"{archive.filename}: addon.xml is missing id/version")
    parent = manifest_path.rsplit("/", 1)[0] if "/" in manifest_path else ""
    if parent != addon_id:
        raise ValueError(f"{archive.filename}: top folder must be '{addon_id}/', got '{parent}/'")
    return root, parent, addon_id, version

def main():
    if SITE.exists():
        shutil.rmtree(SITE)
    SITE.mkdir(parents=True)

    repo_root = ET.parse(REPOSITORY_XML).getroot()
    repo_version = repo_root.attrib["version"]
    repo_manifest = ET.tostring(repo_root, encoding="utf-8", xml_declaration=True)
    manifests = [repo_manifest]
    published = []

    for package in sorted(PACKAGES.glob("*.zip")):
        with ZipFile(package) as archive:
            root, prefix, addon_id, version = read_addon_manifest(archive)
            if addon_id == "repository.cinema":
                raise ValueError("The repository ZIP is generated automatically; do not put it in packages/.")
            target_dir = SITE / addon_id
            target_dir.mkdir(parents=True, exist_ok=True)
            shutil.copy2(package, target_dir / f"{addon_id}-{version}.zip")

            for source, dest in (
                (f"{prefix}/resources/icon.png", target_dir / "icon.png"),
                (f"{prefix}/resources/fanart.jpg", target_dir / "fanart.jpg"),
                (f"{prefix}/changelog.txt", target_dir / f"changelog-{version}.txt"),
            ):
                try:
                    (target_dir / dest.name).write_bytes(archive.read(source))
                except KeyError:
                    pass

            manifests.append(ET.tostring(root, encoding="utf-8"))
            dependencies = [item.attrib["addon"] for item in root.findall("./requires/import") if item.attrib.get("addon")]
            published.append((addon_id, root.attrib.get("name", addon_id), version, dependencies))

    repo_dir = SITE / "repository.cinema"
    repo_dir.mkdir(parents=True, exist_ok=True)
    repo_zip = repo_dir / f"repository.cinema-{repo_version}.zip"
    with ZipFile(repo_zip, "w", ZIP_DEFLATED) as archive:
        archive.writestr("repository.cinema/addon.xml", repo_manifest)
    shutil.copy2(repo_zip, SITE / repo_zip.name)

    master = b'<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<addons>\n'
    master += b"\n".join(manifests)
    master += b"\n</addons>\n"
    (SITE / "addons.xml").write_bytes(master)
    (SITE / "addons.xml.md5").write_text(hashlib.md5(master).hexdigest(), encoding="ascii")

    # GitHub Pages has no automatic directory index. Show the ZIP link plainly.
    html = (
        '<!doctype html><html><head><meta charset="utf-8">'
        '<title>Index of /Cinema/</title></head><body>'
        f'<a href="repository.cinema-{repo_version}.zip">'
        f'repository.cinema-{repo_version}.zip</a>'
        '</body></html>'
    )
    (SITE / "index.html").write_text(html, encoding="utf-8")
    print("Add-ons publicados:", ", ".join(item[0] for item in published) if published else "(nenhum; repositório inicial)")

if __name__ == "__main__":
    main()
