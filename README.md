# Cinema Repository para Kodi

Este repositório publica complementos do Kodi. O primeiro pacote será a skin **Vesper Sterling**.

## Onde a skin aparece no Kodi

Depois de instalar o ZIP `repository.cinema`, abra:

**Add-ons → Instalar do repositório → Cinema Repository → Aparência e comportamento (Look and feel) → Skins → Vesper Sterling.**

A classificação é feita pelo próprio Kodi: o manifesto da skin declara a extensão `xbmc.gui.skin`. O repositório não inventa nem força a categoria.

## Skin recebida

- Nome: Vesper Sterling
- ID: `skin.vespersterling`
- Versão recebida: `0.9.0`
- Compatibilidade declarada: `xbmc.gui 5.17.0` (Kodi 21 Omega)
- Dependência externa declarada: `plugin.video.themoviedb.helper` (TMDb Helper)

O Kodi resolve as dependências declaradas em `addon.xml` a partir dos repositórios habilitados. O TMDb Helper está disponível no repositório oficial Kodi para Omega, por isso não é necessário manter uma cópia desatualizada dentro do Cinema.

## Como publicar e atualizar

O workflow em `.github/workflows/package.yml` cria o catálogo `addons.xml`, o checksum e os ZIPs no formato esperado pelo Kodi sempre que um novo pacote for enviado para `packages/`.

O ZIP da Vesper Sterling precisa estar em `packages/skin.vespersterling-0.9.0-Kodi21.zip` no GitHub para que o workflow consiga publicá-lo. Também é necessário habilitar GitHub Pages com origem **GitHub Actions** em Settings → Pages.

URL do repositório: https://skinmteam.github.io/Cinema/
