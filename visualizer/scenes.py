"""Reusable scenes: add a draw(surface, bars, palette, state) function to SCENES."""

import math
import random

import pygame

from themes import mix


def point(cx, cy, radius, angle):
    return (round(cx + math.cos(angle) * radius), round(cy + math.sin(angle) * radius))


def bloom(surface, background):
    """Cheap downsampled glow for the three denser scenes."""
    width, height = surface.get_size()
    small = pygame.transform.smoothscale(surface, (max(1, width // 8), max(1, height // 8)))
    small.fill(background, special_flags=pygame.BLEND_RGB_SUB)
    glow = pygame.transform.smoothscale(small, (width, height))
    surface.blit(glow, (0, 0), special_flags=pygame.BLEND_RGB_ADD)


def classic(surface, bars, colors, state):
    """Simple terminal-like version of CAVA's mirrored default bars."""
    width, height = surface.get_size()
    count = len(bars)
    columns = list(reversed(bars[:count // 2])) + bars[:count // 2]
    margin = max(12, width // 40)
    step = (width - margin * 2) / len(columns)
    gap = max(2, round(step * .28))
    bottom = height - max(18, height // 20)
    for i, value in enumerate(columns):
        bar_height = max(2, round(value * height * .82))
        x = round(margin + i * step)
        pygame.draw.rect(surface, colors["fg"], (x, bottom - bar_height, max(1, round(step) - gap), bar_height))


def ring(surface, bars, colors, state):
    width, height = surface.get_size()
    cx, cy = width // 2, height // 2 - 8
    base = min(width, height) * .17
    reach = min(width, height) * .31
    pygame.draw.circle(surface, colors["bg2"], (cx, cy), round(base * 1.35))
    pygame.draw.circle(surface, colors["accent2"], (cx, cy), round(base), 2)
    for i, value in enumerate(bars):
        angle = -math.pi / 2 + i * math.tau / len(bars)
        start = point(cx, cy, base + 4, angle)
        end = point(cx, cy, base + 8 + value * reach, angle)
        pygame.draw.line(surface, mix(colors["accent1"], colors["accent2"], i / len(bars)), start, end, max(2, width // 250))


def horizon(surface, bars, colors, state):
    width, height = surface.get_size()
    center = height // 2
    margin = width * .055
    step = (width - 2 * margin) / (len(bars) - 1)
    upper = [(round(margin + i * step), round(center - 12 - v * height * .34)) for i, v in enumerate(bars)]
    lower = [(x, 2 * center - y) for x, y in upper]
    pygame.draw.line(surface, colors["accent2"], (round(margin), center), (round(width - margin), center), 1)
    pygame.draw.lines(surface, colors["accent1"], False, upper, 3)
    pygame.draw.lines(surface, colors["accent2"], False, lower, 3)
    for i in range(0, len(bars), 3):
        pygame.draw.line(surface, mix(colors["bg2"], colors["accent1"], .5), upper[i], lower[i], 1)


def aurora(surface, bars, colors, state):
    width, height = surface.get_size()
    step = width / (len(bars) - 1)
    for layer in range(5, -1, -1):
        points = [(0, height)]
        for i, value in enumerate(bars):
            amount = (value * .8 + bars[max(0, i - 2)] * .2)
            y = height * (.80 - layer * .065) - amount * height * (.38 + layer * .017)
            points.append((round(i * step), round(y)))
        points.append((width, height))
        shade = mix(colors["bg2"], colors["accent1"] if layer % 2 else colors["accent2"], .17 + layer * .09)
        pygame.draw.polygon(surface, shade, points)
    pygame.draw.line(surface, colors["accent2"], (0, height - 2), (width, height - 2), 2)


def winamp(surface, bars, colors, state):
    width, height = surface.get_size()
    pad = max(18, width // 25)
    cell_width = (width - 2 * pad) / len(bars)
    slots = 17
    gap = 2
    slot_height = max(2, round(height * .72 / slots) - gap)
    bottom = round(height * .83)
    for i, value in enumerate(bars):
        active = min(slots, round(value * slots * 1.7))
        x = round(pad + i * cell_width)
        w = max(1, round(cell_width) - 2)
        for row in range(active):
            color = colors["accent1"] if row < 11 else colors["warn"] if row < 15 else colors["accent2"]
            pygame.draw.rect(surface, color, (x, bottom - (row + 1) * (slot_height + gap), w, slot_height))


def waterfall(surface, bars, colors, state):
    width, height = surface.get_size()
    history = state.get("history")
    if history is None or history.get_size() != (width, height):
        history = pygame.Surface((width, height))
        history.fill(colors["bg"])
        state["history"] = history
    history.scroll(-2, 0)
    band_height = height / len(bars)
    for i, value in enumerate(bars):
        y = round((len(bars) - 1 - i) * band_height)
        color = mix(colors["bg2"], colors["accent2"] if i > len(bars) // 2 else colors["accent1"], min(1, value * 1.8))
        pygame.draw.rect(history, color, (width - 2, y, 2, math.ceil(band_height) + 1))
    surface.blit(history, (0, 0))


def mandala(surface, bars, colors, state):
    width, height = surface.get_size()
    cx, cy = width // 2, height // 2
    size = min(width, height)
    inner = size * .12
    reach = size * .33
    samples = bars[::2]
    sector = math.tau / 6
    rotation = state["time"] * .08
    pygame.draw.circle(surface, mix(colors["bg2"], colors["accent2"], .35), (cx, cy), round(inner), 2)
    for petal in range(6):
        points = []
        for i, value in enumerate(samples):
            angle = rotation + petal * sector + i * sector / (len(samples) - 1)
            radius = inner + 8 + value * reach
            points.append(point(cx, cy, radius, angle))
            if i % 4 == 0:
                pygame.draw.line(surface, mix(colors["bg2"], colors["accent1"], .48),
                                 point(cx, cy, inner, angle), points[-1], 1)
        pygame.draw.lines(surface, colors["accent1"] if petal % 2 else colors["accent2"],
                          False, points, 2)
    pygame.draw.circle(surface, colors["warn"], (cx, cy), max(3, round(4 + sum(bars[:8]) * 2)))


def wire_terrain(surface, bars, colors, state):
    width, height = surface.get_size()
    history = state.setdefault("rows", [])
    history.append(tuple(bars))
    if len(history) > 12:
        history.pop(0)
    drawn_rows = []
    for depth, row in enumerate(history):
        perspective = (depth + 1) / 12
        span = width * (.25 + perspective * .69)
        baseline = height * (.17 + perspective * .69)
        points = []
        for i, value in enumerate(row):
            x = width / 2 + (i / (len(row) - 1) - .5) * span
            y = baseline - value * height * (.09 + perspective * .24)
            points.append((round(x), round(y)))
        drawn_rows.append(points)
        color = mix(colors["bg2"], colors["accent1"] if depth % 2 else colors["accent2"],
                    .28 + perspective * .72)
        pygame.draw.lines(surface, color, False, points, 1 if depth < 7 else 2)
    for old, new in zip(drawn_rows, drawn_rows[1:]):
        for i in range(0, len(bars), 6):
            pygame.draw.line(surface, mix(colors["bg2"], colors["accent2"], .35), old[i], new[i], 1)


def pulse(surface, bars, colors, state):
    width, height = surface.get_size()
    cx, cy = width // 2, height // 2
    size = min(width, height)
    bass = sum(bars[:8]) / 8
    previous = state.get("previous_time", state["time"])
    dt = min(.08, max(0, state["time"] - previous))
    state["previous_time"] = state["time"]
    rings = state.setdefault("rings", [])
    if bass > .08 and state["time"] - state.get("last_ring", -1) >= .24:
        rings.append([size * .06, bass])
        state["last_ring"] = state["time"]
    radius_limit = math.hypot(width, height) / 2
    rings[:] = [ring for ring in rings if ring[0] < radius_limit][-16:]
    for index, ring in enumerate(rings):
        radius, strength = ring
        fade = 1 - radius / radius_limit
        color = mix(colors["bg2"], colors["accent1"] if index % 2 else colors["accent2"],
                    min(1, strength * 1.4) * fade)
        pygame.draw.circle(surface, color, (cx, cy), round(radius), max(1, round(1 + strength * 4)))
        ring[0] += dt * (80 + strength * 180)
    core = round(size * (.06 + bass * .06))
    pygame.draw.circle(surface, colors["accent2"], (cx, cy), core, 2)
    pygame.draw.circle(surface, colors["warn"], (cx, cy), max(3, round(core * .35)))


def spectral_tunnel(surface, bars, colors, state):
    """A rotating corridor of spectrum-shaped rings."""
    width, height = surface.get_size()
    cx, cy = width // 2, height // 2
    size = min(width, height)
    time = state["time"]
    rings = []
    for layer in range(15):
        depth = (layer / 15 + time * .28) % 1.0
        radius = size * (.025 + depth ** 1.65 * .78)
        angle_offset = time * .16 + depth * .55
        points = []
        for i, value in enumerate(bars):
            angle = i * math.tau / len(bars) + angle_offset
            points.append(point(cx, cy, radius * (1 + value * .25), angle))
        rings.append((depth, points))
    rings.sort(key=lambda entry: entry[0])
    previous = None
    for depth, points in rings:
        color = mix(colors["bg2"], colors["accent1"] if int(depth * 12) % 2 else colors["accent2"],
                    .27 + depth * .73)
        if previous is not None:
            for i in range(0, len(points), 8):
                pygame.draw.line(surface, mix(colors["bg2"], colors["accent1"], .30 + depth * .30),
                                 previous[i], points[i], 1)
        pygame.draw.lines(surface, color, True, points, 1 if depth < .5 else 2)
        previous = points
    pygame.draw.circle(surface, mix(colors["accent1"], colors["fg"], .65), (cx, cy),
                       max(2, round(3 + sum(bars[:8]) / 8 * 8)))
    bloom(surface, colors["bg"])


def electric_spiral(surface, bars, colors, state):
    """Two audio-modulated spirals with a short vector echo."""
    width, height = surface.get_size()
    cx, cy = width // 2, height // 2
    size = min(width, height)
    arms = []
    samples = 150
    for arm in range(2):
        points = []
        for i in range(samples):
            progress = i / (samples - 1)
            value = bars[min(len(bars) - 1, int(progress * len(bars)))]
            angle = progress * math.tau * 3.6 + arm * math.pi + state["time"] * .66
            radius = size * (.025 + progress * .47 + value * .085)
            points.append(point(cx, cy, radius, angle))
        arms.append(points)
    echoes = state.setdefault("echoes", [])
    echoes.append(arms)
    if len(echoes) > 5:
        echoes.pop(0)
    for age, old_arms in enumerate(echoes):
        strength = (age + 1) / len(echoes)
        for arm, points in enumerate(old_arms):
            base = colors["accent1"] if arm == 0 else colors["accent2"]
            color = mix(colors["bg2"], base, .15 + strength * .85)
            if age == len(echoes) - 1:
                pygame.draw.lines(surface, mix(colors["bg2"], base, .36), False, points, 8)
            pygame.draw.lines(surface, color, False, points, 2 if age < len(echoes) - 1 else 3)
    pygame.draw.circle(surface, colors["warn"], (cx, cy), max(3, round(4 + bars[0] * 10)))
    bloom(surface, colors["bg"])


def nebula(surface, bars, colors, state):
    """Audio-driven star cloud, bounded to 280 particles."""
    width, height = surface.get_size()
    cx, cy = width // 2, height // 2
    limit = math.hypot(width, height) * .58
    rng = state.setdefault("rng", random.Random(812))
    particles = state.setdefault("particles", [])
    previous = state.get("previous_time", state["time"])
    dt = min(.08, max(0, state["time"] - previous))
    state["previous_time"] = state["time"]
    bass = sum(bars[:len(bars) // 8]) / (len(bars) // 8)
    energy = sum(bars) / len(bars)
    if energy > .035:
        for _ in range(3 + round(energy * 13)):
            if len(particles) >= 280:
                break
            band = rng.randrange(len(bars))
            angle = rng.random() * math.tau
            radius = rng.random() * 13
            speed = 55 + bars[band] * 280 + bass * 70
            drift = rng.uniform(-.35, .35)
            particles.append([angle, radius, speed, drift, band, bars[band]])
    active = []
    for particle in particles:
        angle, radius, speed, drift, band, strength = particle
        angle += drift * dt
        radius += speed * dt
        if radius > limit:
            continue
        particle[0], particle[1] = angle, radius
        color = (colors["accent1"] if band < len(bars) // 2 else colors["accent2"])
        if strength > .45:
            color = mix(color, colors["warn"], (strength - .45) * 1.6)
        head = point(cx, cy, radius, angle)
        tail = point(cx, cy, max(0, radius - 6 - strength * 32), angle - drift * .08)
        pygame.draw.line(surface, mix(colors["bg2"], color, .42), tail, head, 6)
        pygame.draw.line(surface, color, tail, head, 2)
        pygame.draw.circle(surface, mix(color, colors["fg"], .45), head, max(1, round(1 + strength * 3)))
        active.append(particle)
    state["particles"] = active
    pygame.draw.circle(surface, mix(colors["accent1"], colors["warn"], bass), (cx, cy),
                       max(4, round(6 + bass * 18)), 2)
    bloom(surface, colors["bg"])


SCENES = [
    ("CAVA original", classic),
    ("Anillo radial", ring),
    ("Horizonte", horizon),
    ("Aurora", aurora),
    ("Winamp moderno", winamp),
    ("Cascada", waterfall),
    ("Mandala", mandala),
    ("Terreno de alambre", wire_terrain),
    ("Pulso", pulse),
    ("Túnel espectral", spectral_tunnel),
    ("Espiral eléctrica", electric_spiral),
    ("Nebulosa", nebula),
]
