#!/bin/bash
# Copia al repositorio la configuración en uso de este uConsole.
# La carpeta personal se guarda como @HOME@; scripts/install.sh la sustituye.
# Uso: ./scripts/sync-from-live.sh && git diff
set -euo pipefail

ROOT=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
DATA=${XDG_DATA_HOME:-$HOME/.local/share}

# capture ORIGEN DESTINO: conserva permisos y quita la ruta personal del texto.
capture() {
    if [ ! -e "$1" ]; then
        printf 'Omitido (no existe): %s\n' "$1" >&2
        return
    fi
    mkdir -p "$(dirname -- "$ROOT/$2")"
    cp -pL -- "$1" "$ROOT/$2"
    if grep -qI . "$ROOT/$2"; then
        sed -i "s|$HOME|@HOME@|g" "$ROOT/$2"
    fi
}

for path in hypr/{hyprland,hypridle,hyprlock,hyprpaper}.conf \
    waybar/{config,style.css,menu.css,power-menu.css} wofi/{config,style.css} \
    foot/foot.ini kitty/kitty.conf dunst/dunstrc gtk-3.0/gtk.css kanshi/config \
    cava/config uconsole/{theme.env,bar.json,visualizer.json,idle.json} mimeapps.list \
    wireplumber/wireplumber.conf.d/{51-bluetooth-ldac,53-uconsole-headphones}.conf \
    brightness_osd.sh volume_osd.sh; do
    capture "$HOME/.config/$path" "config/$path"
done

for name in uconsole-audio-watch uconsole-battery-fast-log uconsole-download-guard warp-taskbar; do
    capture "$HOME/.config/systemd/user/$name.service" "config/systemd/user/$name.service"
done
for path in blueman-manager.service.d/local-fixes.conf warp-taskbar.service.d/50-uconsole-renderer.conf; do
    capture "$HOME/.config/systemd/user/$path" "config/systemd/user/$path"
done

for name in uconsole-bar uconsole-idle-menu uconsole-reiniciar-wifi blueman-manager \
    vaciar-papelera google-chrome; do
    capture "$DATA/applications/$name.desktop" "config/applications/$name.desktop"
done
capture "$DATA/icons/uconsole/google-chrome.png" icons/uconsole/google-chrome.png

# Todos los scripts uconsole*, salvo copias antiguas y lanzadores de juegos.
for file in "$HOME"/.local/bin/uconsole*; do
    name=${file##*/}
    case "$name" in
        *.bak*|*.before*|*.anterior|*.backup*) continue ;;
        uconsole-castlevania-test|uconsole-dark-queen-of-mortholme|uconsole-rainworld-*|\
        uconsole-road-dust|uconsole-windows-game|uconsole-cuphead-pad-bridge) continue ;;
    esac
    capture "$file" "bin/$name"
done
for name in Hyprland Hyprland-mgpu start-hyprland blueman-manager \
    mpvpaper mpvpaper-holder swww swww-daemon; do
    capture "$HOME/.local/bin/$name" "bin/$name"
done

for path in uconsole/wifi-tooltip.c uconsole/wifi-tooltip.so uconsole-bluetooth/manager.py; do
    capture "$HOME/.local/lib/$path" "lib/$path"
done
for name in app.py audio.py scenes.py themes.py cava.conf README.md; do
    capture "$DATA/uconsole-visualizer/$name" "visualizer/$name"
done

# Referencias con las que la barra calcula porcentaje y autonomía.
state=${XDG_STATE_HOME:-$HOME/.local/state}/uconsole-battery
for name in discharge-voltage-reference.json standard-energy-reference.json; do
    capture "$state/$name" "state/uconsole-battery/$name"
done
log=$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1])).get("calibration_log",""))' \
    "$state/standard-energy-reference.json" 2>/dev/null || true)
if [ -n "$log" ]; then
    capture "$state/$log" "state/uconsole-battery/$log"
fi

capture /etc/keyd/default.conf keyd/default.conf
# Límite de carga y ayudante de Super + U (se instalan siempre, salvo --no-system).
for name in uconsole-charge-limit uconsole-battery-apply; do
    capture "/usr/local/sbin/$name" "system/$name"
done
capture /etc/systemd/system/uconsole-charge-limit.service system/uconsole-charge-limit.service
capture /usr/share/polkit-1/actions/uconsole.battery-apply.policy \
    system/polkit/uconsole.battery-apply.policy
for name in 80-mediatek-bluetooth-off 81-tplink-ub500-no-autosuspend \
    99-nvme-power 99-uconsole-charging; do
    capture "/etc/udev/rules.d/$name.rules" "system/udev/$name.rules"
done

printf 'Captura terminada. Revisa con: git -C %s status\n' "$ROOT"
