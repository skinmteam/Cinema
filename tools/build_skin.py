#!/usr/bin/env python3
"""Validate and package Cinema Kodi skin."""
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
from xml.etree import ElementTree as ET
import re

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "source" / "skin.cinema"
PACKAGES = ROOT / "packages"

def main():
    addon = ET.parse(SOURCE / "addon.xml").getroot()
    addon_id, version = addon.attrib.get("id"), addon.attrib.get("version")
    if addon_id != "skin.cinema":
        raise SystemExit(f"Unexpected addon id: {addon_id}")
    if not version or not re.fullmatch(r"\d+\.\d+\.\d+", version):
        raise SystemExit(f"Invalid version: {version}")
    xml_files = sorted(SOURCE.rglob("*.xml"))
    for path in xml_files:
        try:
            ET.parse(path)
        except ET.ParseError as error:
            raise SystemExit(f"Invalid XML {path.relative_to(ROOT)}: {error}") from error
    PACKAGES.mkdir(exist_ok=True)
    output = PACKAGES / f"{addon_id}-{version}-Kodi.zip"
    with ZipFile(output, "w", ZIP_DEFLATED) as archive:
        for path in sorted(SOURCE.rglob("*")):
            if path.is_file():
                archive.write(path, path.relative_to(ROOT / "source"))
    with ZipFile(output) as archive:
        names = archive.namelist()
        if f"{addon_id}/addon.xml" not in names:
            raise SystemExit("ZIP root structure is invalid")
        if len([name for name in names if name.endswith("/addon.xml")]) != 1:
            raise SystemExit("ZIP must contain exactly one addon.xml")
    print(f"Built {output.name}; XML files checked: {len(xml_files)}")
if __name__ == "__main__":
    main()
