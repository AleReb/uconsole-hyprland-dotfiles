#!/bin/sh
# Instalación completa. Las opciones se pasan a scripts/install.sh (ver --help).
set -eu

ROOT="$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd)"

case " $* " in
    *" -h "*|*" --help "*) exec "$ROOT/scripts/install.sh" --help ;;
    *" --no-system "*)
        printf 'Para --no-system usa scripts/install.sh: esta instalación completa necesita sudo.\n' >&2
        exit 2 ;;
esac

"$ROOT/scripts/packages-debian.sh"
"$ROOT/scripts/install-jetbrainsmono-nerd-font.sh"
"$ROOT/scripts/build-aquamarine-uconsole.sh"
"$ROOT/scripts/install.sh" "$@"
"$ROOT/scripts/wallpapers.sh" download ||
    printf 'No se pudieron descargar los fondos; repite luego: scripts/wallpapers.sh download\n' >&2
