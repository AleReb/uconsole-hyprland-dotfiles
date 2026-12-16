"""Read uConsole colors when present, otherwise use a portable palette."""

import os
from pathlib import Path


DEFAULT = {
    "BG": "1a1b26", "BG2": "16161e", "FG": "c0caf5",
    "ACCENT1": "7aa2f7", "ACCENT2": "bb9af7", "WARN": "e0af68",
}


def load_palette(path=None):
    path = Path(path or os.environ.get("UCONSOLE_THEME_FILE", Path.home() / ".config/uconsole/theme.env"))
    values = DEFAULT.copy()
    try:
        for line in path.read_text().splitlines():
            if "=" not in line or line.lstrip().startswith("#"):
                continue
            name, color = line.split("=", 1)
            name = name.strip().removeprefix("UCONSOLE_")
            color = color.strip().strip("\"'").lstrip("#")
            if name in values and len(color) == 6 and all(c in "0123456789abcdefABCDEF" for c in color):
                values[name] = color
    except OSError:
        pass
    return {name.lower(): tuple(bytes.fromhex(color)) for name, color in values.items()}


def mix(first, second, amount):
    amount = max(0.0, min(1.0, amount))
    return tuple(round(a * (1 - amount) + b * amount) for a, b in zip(first, second))
