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

    rows = []
    for addon_id, name, version, dependencies in published:
        deps = ", ".join(dependencies) if dependencies else "nenhuma"
        rows.append(f"<article class='addon'><h2>{name}</h2><p><code>{addon_id}</code> · versão {version}</p><p class='deps'>Dependências: {deps}</p></article>")
    if not rows:
        rows.append("<article class='addon'><h2>Skin ainda não publicada</h2><p>O instalador do repositório já está disponível. A skin aparecerá aqui e no Kodi assim que o ZIP for adicionado ao pacote de publicação.</p></article>")
    html = """<!doctype html>
<html lang="pt-BR">
<head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Cinema Repository · Kodi</title>
<style>
:root{color-scheme:dark;background:#07111f;color:#eef6ff;font:16px system-ui,sans-serif}
*{box-sizing:border-box}body{margin:0;background:radial-gradient(ellipse at top,#12365b 0,#07111f 60%);min-height:100vh}
main{max-width:850px;margin:auto;padding:clamp(22px,5vw,56px) 20px}
header{padding:28px 0 22px}.muted{color:#9eb5cc}
h1{font-size:clamp(32px,6vw,52px);margin:8px 0;color:#fff}
h2{margin:0 0 10px;font-size:22px}p{line-height:1.65}
.brand{color:#54c8ff;font-weight:700;letter-spacing:.12em;text-transform:uppercase}
.panel{border:1px solid #244766;background:#0c1e31;border-radius:20px;padding:24px;margin:18px 0}
.btn{display:inline-block;margin:12px 0 0;padding:14px 22px;border-radius:12px;background:#16a8e0;color:#041321;font-weight:800;text-decoration:none}
code{color:#8fddff}.steps{padding-left:22px;line-height:1.9}.addon{border-top:1px solid #244766;padding:18px 0}.deps{color:#9eb5cc;font-size:14px}
footer{padding:24px 0;color:#8ca4bc;font-size:13px}
</style>
</head>
<body><main>
<header><div class="brand">Cinema · Kodi Add-on Repository</div><h1>Suas skins no Kodi.</h1>
<p class="muted">Repositório de complementos com instalação e atualização pelo próprio Kodi.</p>
<a class="btn" href="repository.cinema-\${repo_version}.zip">Baixar ZIP do repositório</a></header>
<section class="panel"><h2>Como instalar</h2>
<ol class="steps"><li>No Kodi, abra <b>Configurações → Gestor de arquivos → Adicionar origem</b>.</li>
<li>Informe <code>https://skinmteam.github.io/Cinema/</code> e nomeie como <b>Cinema</b>.</li>
<li>Vá a <b>Add-ons → Instalar a partir de um arquivo ZIP</b> e escolha o ZIP baixado.</li>
<li>Abra <b>Instalar do repositório → Cinema Repository → Aparência e comportamento → Skins</b>.</li></ol></section>
<section class="panel"><h2>Catálogo</h2>\${"".join(rows)}</section>
<section class="panel"><h2>Atualizações</h2><p>Quando uma nova versão do complemento for publicada no catálogo, o Kodi poderá oferecer a atualização conforme as configurações de atualização de add-ons.</p></section>
<footer>Projeto Cinema Repository · skinmteam · <a href="https://github.com/skinmteam/Cinema" style="color:#8fddff">Código-fonte no GitHub</a></footer>
</main></body></html>"""
    (SITE / "index.html").write_text(html, encoding="utf-8")
    print("Add-ons publicados:", ", ".join(item[0] for item in published) if published else "(nenhum; repositório inicial)")

if __name__ == "__main__":
    main()
