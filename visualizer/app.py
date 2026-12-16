#!/usr/bin/env python3
"""CAVA + Pygame music visualizer with clickable scene arrows."""

import argparse
import json
import os
from pathlib import Path

import pygame

from audio import AudioBars, FRAME_RATE
from scenes import SCENES
from themes import load_palette, mix


SETTINGS = Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config")) / "uconsole" / "visualizer.json"
CONTROLS_TIMEOUT = 10.0


def load_selection():
    try:
        name = json.loads(SETTINGS.read_text()).get("scene")
        return next(i for i, (label, _) in enumerate(SCENES) if label == name)
    except (OSError, ValueError, TypeError, StopIteration, AttributeError):
        return 0


def save_selection(index):
    try:
        SETTINGS.parent.mkdir(parents=True, exist_ok=True)
        SETTINGS.write_text(json.dumps({"scene": SCENES[index][0]}, ensure_ascii=False) + "\n")
    except OSError:
        pass


def button(surface, rect, arrow, palette, hover):
    pygame.draw.rect(surface, mix(palette["bg2"], palette["accent1"], .18 if hover else .07), rect, border_radius=10)
    pygame.draw.rect(surface, palette["accent1"] if hover else palette["accent2"], rect, 2, border_radius=10)
    cx, cy = rect.center
    direction = -1 if arrow == "left" else 1
    points = [(cx - direction * 9, cy - 11), (cx + direction * 5, cy), (cx - direction * 9, cy + 11)]
    pygame.draw.lines(surface, palette["fg"], False, points, 4)


def draw_controls(surface, font, palette, index, mouse, error, visible):
    width, height = surface.get_size()
    if error:
        warning = font.render(error[:64], True, palette["warn"])
        surface.blit(warning, warning.get_rect(center=(width // 2, 26)))
    if not visible:
        return
    left, right = arrow_rects(width, height)
    button(surface, left, "left", palette, left.collidepoint(mouse))
    button(surface, right, "right", palette, right.collidepoint(mouse))
    label = font.render(SCENES[index][0], True, palette["fg"])
    label_box = label.get_rect(center=(width // 2, height - 30))
    backing = label_box.inflate(24, 12)
    pygame.draw.rect(surface, palette["bg2"], backing, border_radius=9)
    surface.blit(label, label_box)


def arrow_rects(width, height):
    size = 44
    gap = max(10, min(24, width // 25))
    top = height // 2 - size // 2
    return (pygame.Rect(gap, top, size, size),
            pygame.Rect(width - gap - size, top, size, size))


def controls_visible(pointer_inside, last_mouse_motion, elapsed):
    return (pointer_inside and last_mouse_motion is not None
            and elapsed - last_mouse_motion < CONTROLS_TIMEOUT)


def main():
    parser = argparse.ArgumentParser(description="Visualizador modular de música con CAVA")
    parser.add_argument("--demo", action="store_true", help="Mostrar una señal simulada sin CAVA")
    parser.add_argument("--frames", type=int, default=0, help="Salir tras N fotogramas (para pruebas)")
    parser.add_argument("--screenshot", type=Path, help="Guardar el último fotograma")
    args = parser.parse_args()

    # Only initialize what is used; pygame.init() also probes audio devices.
    pygame.display.init()
    pygame.font.init()
    pygame.display.set_caption("uConsole Music Visualizer")
    screen = pygame.display.set_mode((800, 480), pygame.RESIZABLE)
    clock = pygame.time.Clock()
    font = pygame.font.Font(None, 25)
    palette = load_palette()
    selected = load_selection()
    state = {}
    source = AudioBars(demo=args.demo)
    frame = 0
    running = True
    minimized = False
    pointer_inside = False
    last_mouse_motion = None
    elapsed = 0.0
    try:
        while running:
            delta = clock.tick(FRAME_RATE) / 1000.0
            elapsed += delta
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                elif event.type == pygame.WINDOWMINIMIZED:
                    minimized = True
                elif event.type == pygame.WINDOWRESTORED:
                    minimized = False
                elif event.type in (pygame.WINDOWENTER, pygame.MOUSEMOTION):
                    pointer_inside = True
                    last_mouse_motion = elapsed
                elif event.type == pygame.WINDOWLEAVE:
                    pointer_inside = False
                elif event.type == pygame.KEYDOWN:
                    if event.key in (pygame.K_ESCAPE, pygame.K_q):
                        running = False
                    elif event.key in (pygame.K_LEFT, pygame.K_RIGHT):
                        selected = (selected + (-1 if event.key == pygame.K_LEFT else 1)) % len(SCENES)
                        state = {}
                        save_selection(selected)
                    elif event.key == pygame.K_r:
                        palette = load_palette()
                        state = {}
                elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    was_visible = controls_visible(pointer_inside, last_mouse_motion, elapsed)
                    pointer_inside = True
                    last_mouse_motion = elapsed
                    width, height = screen.get_size()
                    left, right = arrow_rects(width, height)
                    if was_visible and (left.collidepoint(event.pos) or right.collidepoint(event.pos)):
                        selected = (selected + (-1 if left.collidepoint(event.pos) else 1)) % len(SCENES)
                        state = {}
                        save_selection(selected)
            if not running:
                break
            bars = source.read(elapsed)
            if not minimized or args.frames:
                screen.fill(palette["bg"])
                state["time"] = elapsed
                SCENES[selected][1](screen, bars, palette, state)
                draw_controls(screen, font, palette, selected, pygame.mouse.get_pos(), source.error,
                              controls_visible(pointer_inside, last_mouse_motion, elapsed))
                pygame.display.flip()
            frame += 1
            if args.frames and frame >= args.frames:
                running = False
        if args.screenshot:
            pygame.image.save(screen, str(args.screenshot))
    finally:
        source.close()
        pygame.font.quit()
        pygame.display.quit()


if __name__ == "__main__":
    main()
