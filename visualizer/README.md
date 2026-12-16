# Music visualizer

A small Linux visualizer using CAVA for audio analysis and Pygame/SDL2 for drawing.
It runs at 30 FPS with 64 frequency bands, and changes scenes without starting a
new CAVA process. The clickable arrows and view name appear when the pointer is
over the window and disappear after ten seconds without mouse movement, including
in fullscreen. Moving the mouse reveals them again. Keyboard left/right arrows
also work. Escape or Q closes the
window; R reloads the color theme. The first view imitates CAVA's original
terminal bars. On uConsole, `uconsole-cava --original` opens the actual terminal
version. Hyprland provides the same 0.88 window opacity as Foot. Twelve scenes
are included. The newest ones are Túnel espectral, Espiral eléctrica, and
Nebulosa.

## Run elsewhere

Install `cava`, `python3`, and `python3-pygame` (Debian package names). Then run:

```sh
python3 app.py
```

`python3 app.py --demo` runs without an audio source. Colors use
`~/.config/uconsole/theme.env` if available and otherwise fall back to a built-in
palette. Set `UCONSOLE_THEME_FILE` to read another theme file. The selected scene
is saved in `${XDG_CONFIG_HOME:-~/.config}/uconsole/visualizer.json`.

## Add a scene

Add a function in `scenes.py` with the signature
`draw(surface, bars, palette, state)`, then register it in `SCENES`. `bars` is a
list of 64 floats from 0 to 1. `palette` contains RGB tuples: `bg`, `bg2`,
`fg`, `accent1`, `accent2`, and `warn`. `state` is a per-scene dictionary; it
contains elapsed time in seconds under `time`. It is reset when switching
scenes, and can store surfaces or other animation state.

The CAVA input and theme file handling are isolated in `audio.py` and
`themes.py`. The main loop and arrow controls are in `app.py`. Change the CAVA
settings in `cava.conf` if you want different frequency coverage or smoothing.
