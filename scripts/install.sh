#!/bin/bash
# Restaura el escritorio: configuración, scripts, menús, servicios de usuario y keyd.
set -euo pipefail

usage() {
    cat <<'USAGE'
Uso: scripts/install.sh [opciones]
  --hardware    Instala las reglas udev de este uConsole (Bluetooth MediaTek
                desactivado, UB500 sin ahorro USB, NVMe SN740 en PS2, carga 2,1 A).
                La regla de carga depende de las baterías: revísala en otro equipo.
  --cpu-policy  Instala los límites de CPU opcionales (no usados actualmente).
  --no-system   No toca /etc ni usa sudo.
USAGE
}

hardware=0 cpu_policy=0 system=1
for arg in "$@"; do
    case "$arg" in
        --hardware) hardware=1 ;;
        --cpu-policy) cpu_policy=1 ;;
        --no-system) system=0 ;;
        -h|--help) usage; exit 0 ;;
        *) usage >&2; exit 2 ;;
    esac
done
if [ "$system" = 0 ] && [ $((hardware + cpu_policy)) -gt 0 ]; then
    printf '%s\n' '--no-system no se puede combinar con --hardware ni --cpu-policy.' >&2
    exit 2
fi

ROOT=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
DATA=${XDG_DATA_HOME:-$HOME/.local/share}
STATE=${XDG_STATE_HOME:-$HOME/.local/state}
STAMP=$(date +%Y%m%d-%H%M%S)
BACKUP="$HOME/.config/cfg_backups/uconsole-dotfiles-$STAMP"
mkdir -p "$BACKUP"

# put ORIGEN DESTINO: respalda lo que cambia, sustituye @HOME@ y reemplaza de
# forma atómica, también si el programa está en ejecución.
put() {
    local tmp="$2.uconsole-new"
    mkdir -p "$(dirname -- "$2")"
    cp -p -- "$1" "$tmp"
    if grep -qI . "$tmp"; then
        sed -i "s|@HOME@|$HOME|g" "$tmp"
    fi
    if [ -e "$2" ] && ! cmp -s "$tmp" "$2"; then
        mkdir -p "$BACKUP/$(dirname -- "${2#"$HOME"/}")"
        cp -pL -- "$2" "$BACKUP/${2#"$HOME"/}"
    fi
    mv -f -- "$tmp" "$2"
}

put_tree() {
    local file
    while IFS= read -r -d '' file; do
        put "$file" "$2/${file#"$1"/}"
    done < <(find "$1" -type f -not -path '*/__pycache__/*' -print0)
}

for dir in "$ROOT"/config/*/; do
    dir=${dir%/}
    case "${dir##*/}" in
        applications) put_tree "$dir" "$DATA/applications" ;;
        *) put_tree "$dir" "$HOME/.config/${dir##*/}" ;;
    esac
done
for file in brightness_osd.sh volume_osd.sh mimeapps.list; do
    put "$ROOT/config/$file" "$HOME/.config/$file"
done
put_tree "$ROOT/bin" "$HOME/.local/bin"
put_tree "$ROOT/lib" "$HOME/.local/lib"
put_tree "$ROOT/icons" "$DATA/icons"
put_tree "$ROOT/visualizer" "$DATA/uconsole-visualizer"
mkdir -p "$DATA/wallpapers" "$HOME/.cache/hypr"

# Conservar la calibración de batería si el equipo ya tiene una.
for file in "$ROOT"/state/uconsole-battery/*; do
    target="$STATE/uconsole-battery/${file##*/}"
    [ -e "$target" ] || put "$file" "$target"
done

# Hyprland inicia estos programas; enmascararlos evita que arranquen dos veces.
units="$HOME/.config/systemd/user"
mkdir -p "$units/default.target.wants"
for name in waybar hypridle hyprpaper hyprpolkitagent; do
    if [ -f "$units/$name.service" ] && [ ! -L "$units/$name.service" ]; then
        cp -p "$units/$name.service" "$BACKUP/"
    fi
    ln -sfn /dev/null "$units/$name.service"
done
ln -sfn "$units/uconsole-download-guard.service" \
    "$units/default.target.wants/uconsole-download-guard.service"
systemctl --user daemon-reload 2>/dev/null || true

if [ "$system" = 1 ]; then
    if [ -e /etc/keyd/default.conf ] && ! cmp -s "$ROOT/keyd/default.conf" /etc/keyd/default.conf; then
        sudo cp -a /etc/keyd/default.conf "/etc/keyd/default.conf.backup.$STAMP"
    fi
    sudo install -D -m 0644 "$ROOT/keyd/default.conf" /etc/keyd/default.conf
    sudo systemctl enable keyd
    sudo systemctl restart keyd

    # Límite de carga (Super + U). Por defecto detiene la carga en 80 %.
    sudo install -m 0755 "$ROOT/system/uconsole-charge-limit" /usr/local/sbin/uconsole-charge-limit
    sudo install -m 0644 "$ROOT/system/uconsole-charge-limit.service" \
        /etc/systemd/system/uconsole-charge-limit.service
    # Ayudante que guarda Super + U sin contraseña; sólo acepta valores validados.
    sudo install -m 0755 "$ROOT/system/uconsole-battery-apply" /usr/local/sbin/uconsole-battery-apply
    sudo install -m 0644 "$ROOT/system/polkit/uconsole.battery-apply.policy" \
        /usr/share/polkit-1/actions/uconsole.battery-apply.policy
    if [ ! -e /etc/uconsole/charge-limit.json ]; then
        sudo install -D -m 0644 /dev/stdin /etc/uconsole/charge-limit.json \
            <<<'{"percent": 80, "enabled": true}'
    fi
    sudo systemctl daemon-reload
    sudo systemctl enable uconsole-charge-limit.service
    sudo systemctl restart uconsole-charge-limit.service
fi

if [ "$hardware" = 1 ]; then
    for file in "$ROOT"/system/udev/*.rules; do
        target="/etc/udev/rules.d/${file##*/}"
        if cmp -s "$file" "$target"; then
            continue
        fi
        if [ -e "$target" ]; then
            sudo cp -p "$target" "$BACKUP/"
        fi
        sudo install -m 0644 "$file" "$target"
    done
    sudo udevadm control --reload
    printf 'Reglas udev instaladas; se aplican al reiniciar.\n'
fi

if [ "$cpu_policy" = 1 ]; then
    for name in uconsole-cpu-boot-cap uconsole-cpu-power; do
        sudo install -m 0755 "$ROOT/system/$name" "/usr/local/sbin/$name"
        sudo install -m 0644 "$ROOT/system/$name.service" "/etc/systemd/system/$name.service"
    done
    sudo systemctl daemon-reload
    sudo systemctl enable uconsole-cpu-boot-cap.service uconsole-cpu-power.service
fi

# Arranque directo en TTY1, igual que en el equipo de origen. Se respeta
# cualquier inicio existente (directo o con cuenta atrás) para no duplicarlo.
if ! grep -qE 'start-hyprland|uconsole-tty-autostart' "$HOME/.profile" 2>/dev/null; then
    if [ -e "$HOME/.profile" ]; then
        cp -p "$HOME/.profile" "$BACKUP/profile"
    fi
    cat >> "$HOME/.profile" <<'PROFILE'

# Start Hyprland on the local console. When it exits, keep this shell open.
if [ "$(tty)" = /dev/tty1 ] && [ -z "${WAYLAND_DISPLAY:-}" ] && [ -z "${DISPLAY:-}" ]; then
    "$HOME/.local/bin/start-hyprland"
fi
PROFILE
fi

printf 'Instalado. Copia de lo reemplazado: %s\n' "$BACKUP"
printf 'Inicia sesión en TTY1 para abrir Hyprland.\n'
