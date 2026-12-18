# uConsole Hyprland Dotfiles

Portable Debian 13 / Raspberry Pi CM5 Hyprland setup for the ClockworkPi uConsole.

## Included

- Hyprland configuration tuned for the rotated uConsole display.
- Omarchy-inspired Waybar, vertical on the left by default and movable to any edge, with power button, workspaces, date/time, a DST-safe calendar tooltip, temperature, CPU, GPU, volume, battery, and tray. A globally rounded pill interface remains selectable.
- Menus for power, screen idle/suspend times (separate battery and plugged-in profiles, switched automatically), battery warning/suspend/charge limit, bar position, theme, font, UI style, wallpaper, and Bluetooth.
- NetworkManager and Blueman tray icons for WiFi and Bluetooth status/changes.
- Wofi launcher, Foot terminal, Dunst notifications, modular CAVA/Pygame music visualizer with twelve selectable modes, and independent theme, font, and global UI style selectors.
- Tokyo Night, Catppuccin Mocha, Gruvbox Dark, Nord, Dracula, and the previous local palettes.
- JetBrainsMono Nerd Font for the interface and terminal, with selectable local fallbacks.
- `keyd` remaps:
  - `open = leftmeta`, used as `Super`.
  - `unknown` as a dedicated wallpaper key.
- Static wallpapers through `swaybg`.
- Animated GIF wallpapers through bundled ARM64 `mpvpaper`, with a capped decoder.
- Persistent GIF optimization helpers for faster boot wallpaper loading.
- Hyprland launch wrappers that keep DSI active and support HDMI hotplug without restarting the session.
- Optional early-boot and AC/battery CPU frequency policy for USB-backed startup stability (`--cpu-policy`).
- AXP battery status with voltage, power flow, and time estimate in Waybar.
- Charge limit for the AXP228 (80, 85, 90 or 95 %, or off), see below.
- PipeWire volume keys with optional software boost up to 200%.

## Charge limit

The AXP228 has no percentage threshold, only a charger on/off bit. The
`uconsole-charge-limit` system service turns the charger off when the chip
reports the chosen limit and back on 5 points below it. Waybar then shows
`LIM`. The setting is in `/etc/uconsole/charge-limit.json` and `Super + U`
changes it. Saving goes through `uconsole-battery-apply`, a root helper that
polkit allows without a password for the active local session; it only accepts
the menu's values.

When the service stops, it leaves the charger on. While the uConsole is off or
suspended the service does not run, so it charges to 100 %.

## Music visualizer

Press **Super + Shift + C** to open it. Move the pointer over the window to
reveal the left/right arrows, then click to switch between CAVA original,
Anillo radial, Horizonte, Aurora, Winamp moderno, Cascada, Mandala,
Terreno de alambre, Pulso, Túnel espectral, Espiral eléctrica, and Nebulosa. The
controls hide after ten seconds without mouse movement, even in fullscreen.
The keyboard arrow keys also work. Run `uconsole-cava --original` for the exact
original CAVA terminal window. The selected view is remembered,
and its colors follow the current uConsole theme. Press `R` to reload colors
after changing the theme. Press `Esc` to close.

The renderer uses CAVA's raw output with 64 bands at 30 FPS. Its portable
modules and instructions for adding another view are in
[`visualizer/README.md`](visualizer/README.md).

## Quick Install

On a clean uConsole running Debian 13:

```sh
git clone https://github.com/AleReb/uconsole-hyprland-dotfiles.git
cd ~/uconsole-hyprland-dotfiles
./install.sh
```

On the original uConsole, add `--hardware` to restore its udev rules too:

```sh
./install.sh --hardware
```

Those rules keep the MediaTek `0e8d:7961` Bluetooth disabled (its Wi-Fi keeps
working), disable USB power saving for the UB500, set the WD SN740 to PS2, and
set the battery charge current to 2.1 A. **The charge current depends on the
installed cells: review `system/udev/99-uconsole-charging.rules` before using
it on another device.**

The installer replaces the desktop configuration and saves every file it
changes under `~/.config/cfg_backups/`. It does not enable a display manager or
change the default boot target. Logging in on TTY1 starts Hyprland directly;
leaving Hyprland returns to the shell. An existing `start-hyprland` or
`uconsole-tty-autostart` line in `~/.profile` is kept as it is.

The CPU frequency policy is no longer installed by default. `--cpu-policy`
restores it: 1.8 GHz during early boot, then 2.4 GHz on battery and 3 GHz on
external power.

### Not included

- Google Chrome and VS Code, which `Super + B` and `Super + C` open; they are not Debian packages.
- Cloudflare One Client, saved Wi-Fi networks, and the Remmina connection.
- Game launchers, and the kernel with suspend support, which is in
  [uconsole-cm5-suspend](https://github.com/AleReb/uconsole-cm5-suspend).
- TTY1 autologin, which is set with `raspi-config`.

### Wallpapers

The full installer also downloads the three official Hyprland wallpapers
(BSD-3-Clause) from the
[`wallpapers` release](https://github.com/AleReb/uconsole-hyprland-dotfiles/releases/tag/wallpapers).
Existing files are kept. To download them alone:

```sh
./scripts/wallpapers.sh download
```

Other wallpapers are not published because their licenses are unknown. Back up
`~/.local/share/wallpapers` separately. `wallpapers.sh upload` only publishes
the files in its `FREE` list; add one there once its license is confirmed.

## Saving the current configuration

After changing menus, scripts, or themes on the device, copy the live
configuration into this repository and publish it:

```sh
./scripts/sync-from-live.sh
git diff
git add -A && git commit -m "Update live configuration" && git push
```

The home directory is stored as `@HOME@` and replaced during installation, so
the files work under any user name. A new configuration file outside the
existing `uconsole*` scripts must be added to the list in
`scripts/sync-from-live.sh`.

## NVMe PCIe speed: usage experience

On this CM5 uConsole with a WD SN740 NVMe drive, PCIe Gen 2 x1 was kept after
testing Gen 1 x1 and Gen 2 x1 on 2026-10-01. A 512 MiB direct sequential read
measured 237 MB/s at Gen 1 (2.5 GT/s) and 473 MB/s at Gen 2 (5.0 GT/s).
With the display brightness at 1/9, no charger connected, and the system idle,
the AXP battery sensor reported about 7.0 W for the whole device in both cases.
The small difference between readings was not measurable as a reliable power
saving or cost. Gen 2 provided almost twice the read speed with no observable
change in idle battery draw, so it remains the preferred setting here.

The effective setting on this machine is `dtparam=pciex1_gen=2` in
`/boot/firmware/config.txt`. Gen 3 was not tested: the [CM5 datasheet](https://datasheets.raspberrypi.com/cm5/cm5-datasheet.pdf)
describes that mode as unsupported and potentially unreliable.

The full installer enables Debian `trixie-backports` when needed, installs the
JetBrainsMono Nerd Font release pinned by
`scripts/install-jetbrainsmono-nerd-font.sh`, installs the
Aquamarine build dependencies, checks out the exact Aquamarine 0.11.0 revision,
applies the uConsole patch, and installs the result under
`~/.local/opt/aquamarine-0.11-uconsole/`. It does not replace the Debian
library. Running the installer again is safe: the existing patched source must
descend from that revision, the complete patch is recognized, and the library
is rebuilt incrementally.

The normal graphical launch uses two local wrappers:

```text
~/.local/bin/start-hyprland
~/.local/bin/Hyprland
```

`~/.local/bin/start-hyprland` delegates to `/usr/bin/start-hyprland` with `--path ~/.local/bin/Hyprland`. `~/.local/bin/Hyprland` resolves both KMS cards and writes `~/.cache/hypr/uconsole-monitors.conf`. When the isolated Aquamarine fix is available, it opens DSI and HDMI at startup even if the HDMI connector is currently unplugged. That makes later connect/disconnect events work without restarting Hyprland. Both cards share the single V3D render node. If the fix is unavailable, the wrapper keeps the previous single-output recovery paths instead of leaving both screens black. Keep this wrapper startup-only: do not add `DRI_PRIME` or `WLR_RENDER_DRM_DEVICE`; those paths caused high CPU on this uConsole profile.

HDMI connect/disconnect is checked by `uconsole-display-autoswitch`. On HDMI
disconnect it waits for the single-DSI profile, then reapplies the current
wallpaper. In the
patched `dual` mode it never closes Hyprland. After a topology change it
refreshes Waybar so its layer surfaces follow Kanshi's layout; on reconnection
it first restores a lightweight poster on HDMI and loads the animated GIF in
the background. Session restart remains only as a recovery fallback when the
patched multi-card backend is unavailable. `Super + Shift + H` reports or
applies that fallback manually.

Output mode, scale, rotation, and logical position are applied by `kanshi`
from `~/.config/kanshi/config`. The wrapper's monitor rules remain as a safe
startup fallback; once the session is ready, Kanshi applies the saved profile
and reapplies it when the connected output set changes. After editing the
profile while Kanshi is running, reload it with `pkill -HUP -x kanshi`.

For a read-only display report from either Hyprland or Xorg, run:

```sh
uconsole-display-debug LABEL
```

Reports are saved under `~/display-debug/`. The command records DRM/KMS,
Hyprland or XRandR state, display-related kernel messages, and wallpaper load;
it does not change outputs or configuration.

## DSI + HDMI Fix

The complete explanation, diagnosis, rebuild procedure, and recovery steps are
in [`docs/DSI_HDMI_DUAL.md`](docs/DSI_HDMI_DUAL.md). The exact Aquamarine patch
and its build script are also included in this repository.

The packaged Hyprland 0.55.2 uses Aquamarine 0.11.0. On the CM5 uConsole,
DSI and HDMI are separate KMS cards but there is only one V3D `renderD` node.
The local experimental launcher loads an isolated Aquamarine 0.11.0 build with
upstream commit `f44fecf` backported. The first physical CM5 test showed that
the generic fallback still left both KMS devices without an attached renderer.
The isolated build therefore also accepts `AQ_RENDER_NODE`, and the uConsole
launcher explicitly assigns its sole `/dev/dri/renderD128` node to both KMS
devices. It also keeps a userspace reference count for a shared `EGLDisplay`
when Mesa/V3D lacks `EGL_KHR_display_reference`; otherwise unplugging HDMI
terminates the display still used by DSI. These overrides exist only in the
isolated library.

The Debian library and `/usr/bin/Hyprland` are not replaced. The validated fix
is integrated into the normal `~/.local/bin/Hyprland` launcher whenever the
split-KMS topology is available. Check the isolated test path from any session
with:

```sh
uconsole-hyprland-mgpu check
```

For a recoverable physical test, connect HDMI, leave Hyprland for a TTY, and
run:

```sh
uconsole-hyprland-mgpu test
```

The test starts through the packaged `start-hyprland` watchdog, configures DSI
at `transform 3`, scale `1.0`, and HDMI to its right. It closes itself after 90
seconds, returning to the TTY even if both screens are black. The successful
physical test on 2026-07-21 showed both displays simultaneously. A later
connect/disconnect/connect cycle kept Hyprland and DSI alive, restored HDMI,
and reapplied the animated `swww` wallpaper only to that output. The test
command remains available as a recoverable diagnostic.

If packages are already installed and you only want to copy dotfiles:

```sh
./scripts/install.sh
```

That shorter command intentionally does not compile Aquamarine. To rebuild
only the isolated display fix, run:

```sh
./scripts/build-aquamarine-uconsole.sh
```

## Main Shortcuts

- `Super + H`: local keybinding help.
- `Super + K`: power menu; then `A` power off, `R` reboot, `S` suspend, `T` exit to terminal.
- `Super + I`: screen-off and suspend times, for battery and plugged in.
- `Super + U`: battery: low-battery warning and suspend, and charge limit.
- `Super + Ctrl + B`: bar position (left, right, top, bottom).
- `Ctrl + D`: application launcher (alias).
- `Super + Enter`: terminal.
- `Super + T`: terminal alias.
- `Super + D`: application launcher.
- `Super + E`: file manager.
- `Super + B`: browser.
- `Super + C`: editor.
- `Super + Shift + H`: report/apply the display fallback; patched hotplug does not restart Hyprland.
- `Super + W` or `Super + Shift + W`: wallpaper picker.
- `Super + Shift + .`: next wallpaper.
- `Super + Shift + ,`: previous wallpaper.
- `Super + Shift + T`: theme picker.
- `Super + Shift + F`: font picker.
- `Super + Shift + L`: global UI style picker.
- `Super + Shift + B`: restart Waybar.
- `Super + Alt + arrows`: resize active window.
- `Print`: region screenshot to clipboard.
- Wallpaper key: wallpaper picker.
- `Shift + wallpaper key`: next wallpaper.
- `Ctrl + wallpaper key`: previous wallpaper.

Most duplicate aliases were removed from the base config. `Super + T` remains as a terminal alias for the uConsole layout.

## Date And Calendar

Waybar shows date and time in the center:

```text
14 Jun  18:30
```

Hover the clock to see the monthly calendar tooltip. Click the clock to open a
larger `yad` calendar window. The tooltip is generated by
`uconsole-clock-calendar` instead of Waybar's internal month renderer, avoiding
the invalid-midnight failure caused by Chilean daylight-saving transitions.

Tooltip styling and the larger `yad` calendar font are kept in:

```text
config/waybar/style.css
config/gtk-3.0/gtk.css
```

## Wallpapers

Store wallpapers in either directory:

```text
~/.local/share/wallpapers
~/Pictures/Wallpapers
```

Supported animated formats:

```text
.gif
```

The wallpaper script is:

```text
~/.local/bin/uconsole-wallpaper
```

`Super+Shift+W` opens a visual selector: each entry shows a 170×96 thumbnail
next to its filename. Thumbnails are cached under `~/.cache/uconsole/` and are
regenerated only when the wallpaper file changes. To create them in advance:

```sh
uconsole-wallpaper thumbnails
```

Prepare and validate every GIF in advance (poster, thumbnail, and playback
cache) with a report of failures:

```sh
uconsole-wallpaper-prepare
```

The report is saved at `~/.cache/uconsole/wallpaper-prepare-report.tsv`; source
GIFs are never modified.

For imported `usman-*` video wallpapers, create low-load 1280x720/12 FPS
versions in place and remove the known higher-FPS/resolution variants:

```sh
uconsole-wallpaper-optimize-videos --delete-redundant
```

GIF files are converted once to a high-quality cached MP4 (12 FPS, up to 1600 px
wide, CRF 18) and
played by `mpvpaper` pinned to CPU 3, nice 15, and capped at 35% of one core.
Static images use `swaybg`; MP4 and WebM are also supported directly.

The first conversion of a large GIF can be slow. The script automatically
creates a persistent first-frame poster when needed, keeps it visible with
`swaybg` while the MP4 is generated and the player starts, then removes it only
after the animated wallpaper is ready. This also applies after unlocking, so
there is no black background during restoration.

When locking, `uconsole-lock` extracts the current GIF's first frame to
`~/.cache/uconsole/lock-wallpaper.png`, stops the animated player while the
lock is visible, and restores the wallpaper on unlock. Press `Super+\`` to test the
same lock path used by the 10-minute idle timer.

Pre-optimize all GIF wallpapers:

```sh
./scripts/optimize-wallpaper-gifs.sh
```

This creates sidecar files next to each original GIF:

```text
name.swww.png
name.swww.gif
```

The picker still shows only the original GIF. The sidecar files are hidden from the picker and used automatically when they are newer than the original.

Useful environment overrides:

```sh
UCONSOLE_WALLPAPER_FPS=10 uconsole-wallpaper set ~/Pictures/Wallpapers/file.gif
UCONSOLE_WALLPAPER_LIMIT=25 uconsole-wallpaper set ~/Pictures/Wallpapers/file.gif
UCONSOLE_WALLPAPER_WIDTH=1920 UCONSOLE_WALLPAPER_CRF=16 uconsole-wallpaper set ~/Pictures/Wallpapers/file.gif
```

## Bundled Binaries

The repo includes ARM64 binaries for convenience:

```text
bin/swww
bin/swww-daemon
bin/mpvpaper
bin/mpvpaper-holder
```

Rebuild `swww` locally:

```sh
sudo apt install -y rustup liblz4-dev libwayland-dev libxkbcommon-dev pkg-config build-essential
./scripts/build-swww.sh
```

Third-party notes are in `docs/THIRD_PARTY.md`.

## Themes

Available local themes:

```sh
uconsole-theme list
uconsole-theme classic
uconsole-theme tokyo-night
uconsole-theme catppuccin-mocha
uconsole-theme gruvbox-dark
uconsole-theme nord
uconsole-theme dracula
uconsole-theme rose
uconsole-theme green
uconsole-theme graphite
```

From Hyprland:

```text
Super + Shift + T
```

The theme script updates Hyprland window borders, Waybar, GTK
tooltip/calendar styling, Wofi, Foot, and Dunst. Themes do not overwrite the
selected font or global UI style. Already-open terminals may need to be reopened
to pick up all colors.

Tokyo Night uses the classic Hyprland combination of gaps, blur, shadows, and
gradient borders. Shape and rounding are controlled independently by the UI
style picker.

## Fonts

JetBrainsMono Nerd Font is installed in the user profile by the full installer.
Install or refresh it independently with:

```sh
./scripts/install-jetbrainsmono-nerd-font.sh
```

List or apply fonts without changing the color theme:

```sh
uconsole-font list
uconsole-font jetbrains
uconsole-font classic
uconsole-font dejavu
uconsole-font liberation
uconsole-font noto
```

Open the font picker with `Super + Shift + F`. The `classic` option restores
the previous Nunito Sans and DejaVu Sans Mono combination.

## UI Styles

The global interface shape is independent from the color theme and font:

```sh
uconsole-ui-style list
uconsole-ui-style omarchy
uconsole-ui-style pills
```

`omarchy` uses a continuous rectangular header, square Hyprland windows, square
Wofi controls, tooltips, calendars, and notifications. `pills` restores the
floating rounded bar modules and rounded interface throughout the desktop.
Open the UI style picker with `Super + Shift + L`.

## Audio

Volume keys use PipeWire through `wpctl`. Volume up allows software boost up to 200%:

```text
wpctl set-volume -l 2.0 @DEFAULT_AUDIO_SINK@ 5%+
```

Audio above 100% can distort, especially on the built-in uConsole speakers. The extra range is mainly useful for quiet sources.

## Bluetooth

Bluetooth is handled by Blueman. Hyprland starts `blueman-applet`, and Waybar only shows the tray icon next to the WiFi tray icon. Use the Blueman icon to pair, trust, connect, disconnect, or remove devices.

## Notes

This is not a full HyDE install. It is a small Debian/uConsole-focused Hyprland setup inspired by HyDE styling, without Arch-only HyDE scripts.

Review large third-party dotfile installers before running them, because they can overwrite:

- `~/.config/hypr`
- `~/.config/waybar`
- `~/.config/gtk-3.0`
- `~/.config/dunst`
- `~/.local/bin/uconsole-*`
- `/etc/keyd/default.conf`

## Disclaimer

This project is provided as-is, without warranty of any kind. It modifies
system configuration, installs software, and includes experimental display and
power-management behavior intended for the ClockworkPi uConsole. Review the
scripts and back up your current configuration before installation. You are
responsible for any data loss, hardware damage, system instability, or other
consequences resulting from its use. Test recovery procedures before relying on
this setup for important work.

## License

This project is licensed under the MIT License. See [`LICENSE`](LICENSE) for
the full license text. Third-party components and bundled binaries remain under
their respective licenses; see [`docs/THIRD_PARTY.md`](docs/THIRD_PARTY.md).
