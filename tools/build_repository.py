#!/usr/bin/env python3
"""Build a Kodi add-on repository from ZIP packages in packages/."""
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
from xml.etree import ElementTree as ET
import hashlib
import shutil
import sys

ROOT = Path(__file__).resolve().parent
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
    return root, manifest_path, parent, addon_id, version

def write_repo_package(repo_manifest, version):
    out_dir = SITE / "repository.cinema"
    out_dir.mkdir(parents=True, exist_ok=True)
    zip_path = out_dir / f"repository.cinema-{version}.zip"
    with ZipFile(zip_path, "w", ZIP_DEFLATED) as archive:
        archive.writestr("repository.cinema/addon.xml", repo_manifest)
    shutil.copy2(zip_path, SITE / zip_path.name)

def main():
    if SITE.exists():
        shutil.rmtree(SITE)
    SITE.mkdir(parents=True)

    repo_root = ET.parse(REPOSITORY_XML).getroot()
    repo_version = repo_root.attrib["version"]
    repo_manifest = ET.tostring(repo_root, encoding="utf-8", xml_declaration=True)
    manifests = [repo_manifest]
    visible = []

    packages = sorted(PACKAGES.glob("*.zip"))
    if not packages:
        raise SystemExit("No add-on ZIPs found. Upload the skin ZIP to packages/ first.")

    for package in packages:
        with ZipFile(package) as archive:
            root, manifest_path, prefix, addon_id, version = read_addon_manifest(archive)
            if addon_id == "repository.cinema":
                raise ValueError("Do not put the repository ZIP in packages/; it is generated automatically.")
            target_dir = SITE / addon_id
            target_dir.mkdir(parents=True, exist_ok=True)
            target_zip = target_dir / f"{addon_id}-{version}.zip"
            shutil.copy2(package, target_zip)

            for source, destination in (
                (f"{prefix}/resources/icon.png", target_dir / "icon.png"),
                (f"{prefix}/resources/fanart.jpg", target_dir / "fanart.jpg"),
                (f"{prefix}/changelog.txt", target_dir / f"changelog-{version}.txt"),
            ):
                try:
                    data = archive.read(source)
                except KeyError:
                    continue
                destination.write_bytes(data)

            manifests.append(ET.tostring(root, encoding="utf-8"))
            required = []
            for item in root.findall("./requires/import"):
                dep = item.attrib.get("addon")
                if dep:
                    required.append(dep)
            visible.append((addon_id, root.attrib.get("name", addon_id), version, required))

    write_repo_package(repo_manifest, repo_version)

    master = b'<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\\n<addons>\\n'
    master += b"\\n".join(manifests)
    master += b"\\n</addons>\\n"
    (SITE / "addons.xml").write_bytes(master)
    (SITE / "addons.xml.md5").write_text(hashlib.md5(master).hexdigest(), encoding="ascii")

    rows = []
    for addon_id, name, version, deps in visible:
        dep_text = ", ".join(deps) if deps else "Nenhuma dependência externa declarada"
        rows.append(f"<li><strong>{name}</strong> — {addon_id} ({version})<br><small>Dependências: {dep_text}</small></li>")
    (SITE / "index.html").write_text(
        "<!doctype html><html lang='pt-BR'><meta charset='utf-8'>"
        "<title>Cinema Repository</title><body><h1>Cinema Repository</h1>"
        "<p>Repositório de complementos para Kodi. Instale o ZIP repository.cinema-"
        + repo_version + ".zip no Kodi.</p><ul>" + "".join(rows) + "</ul></body></html>",
        encoding="utf-8"
    )
    print(f"Published {len(visible)} add-on(s): " + ", ".join(x[0] for x in visible))

if __name__ == "__main__":
    main()
