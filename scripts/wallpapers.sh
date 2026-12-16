#!/bin/bash
# Fondos de pantalla, guardados como Release de GitHub para no engordar el repo.
# Uso: scripts/wallpapers.sh download | upload   (upload requiere gh con sesión)
set -euo pipefail

REPO=AleReb/uconsole-hyprland-dotfiles
TAG=wallpapers
DIR=${XDG_DATA_HOME:-$HOME/.local/share}/wallpapers
DEFAULT=wall2.png
# Solo se publican fondos con licencia comprobada. Estos tres son los oficiales
# de Hyprland (BSD-3-Clause, github.com/hyprwm/Hyprland, assets/install).
FREE=(wall0.png wall1.png wall2.png)

tmp=$(mktemp -d "${TMPDIR:-/var/tmp}/uconsole-wallpapers.XXXXXX")
trap 'rm -rf -- "$tmp"' EXIT
cd "$tmp"

case "${1:-}" in
    download)
        url="https://github.com/$REPO/releases/download/$TAG"
        curl -fL --retry 3 -O "$url/wallpapers.tar" -O "$url/wallpapers.tar.sha256"
        sha256sum -c wallpapers.tar.sha256
        mkdir -p "$DIR"
        # Los fondos que ya existen no se reemplazan.
        tar -xf wallpapers.tar -C "$DIR" --skip-old-files
        current="${XDG_CACHE_HOME:-$HOME/.cache}/uconsole/wallpaper"
        if [ ! -s "$current" ] && [ -f "$DIR/$DEFAULT" ]; then
            mkdir -p "$(dirname -- "$current")"
            printf '%s\n' "$DIR/$DEFAULT" > "$current"
        fi
        printf 'Fondos instalados en %s\n' "$DIR"
        ;;
    upload)
        curl -fsSL -o LICENSE.hyprland https://raw.githubusercontent.com/hyprwm/Hyprland/main/LICENSE
        tar -cf wallpapers.tar --owner=0 --group=0 -C "$DIR" "${FREE[@]}" -C "$tmp" LICENSE.hyprland
        sha256sum wallpapers.tar > wallpapers.tar.sha256
        gh release view "$TAG" -R "$REPO" >/dev/null 2>&1 ||
            gh release create "$TAG" -R "$REPO" --title "Wallpapers" \
                --notes "Fondos oficiales de Hyprland (BSD-3-Clause). Se instalan con scripts/wallpapers.sh download."
        gh release upload "$TAG" -R "$REPO" --clobber wallpapers.tar wallpapers.tar.sha256
        ;;
    *)
        printf 'Uso: %s download|upload\n' "$0" >&2
        exit 2
        ;;
esac
