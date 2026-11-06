"""Graphical interface (pygame): menu, lobby, board, results and walls.

This module only DRAWS things and reads the keyboard. It never takes a
decision for the snake.
"""

import json
import math
import os
import random

os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")
import pygame  # noqa: E402

from src.navigation import Back, Quit  # noqa: E402

# ---------------------------------------------------------------- themes
# Three art directions, switched with the T key. The module-level names
# below are the colors in use; apply_theme() replaces them.
THEMES = {
    # "Feu": a snake of molten lava on basalt, with animated flames.
    "feu": {
        "STYLE": "fire",
        "BG": (13, 8, 7), "PANEL": (26, 16, 13), "CARD": (48, 28, 21),
        "GRID": (31, 20, 17), "GRID_MAJOR": (92, 40, 18),
        "CELL": (22, 14, 12), "TEXT": (252, 238, 222),
        "MUTED": (180, 146, 126), "ACCENT": (251, 146, 60),
        "SNAKE_HEAD": (255, 236, 170), "SNAKE_BODY": (251, 146, 40),
        "SNAKE_TAIL": (150, 24, 12), "APPLE_GREEN": (74, 222, 128),
        "APPLE_RED": (220, 30, 45), "LEAF": (34, 197, 94),
        "WARN": (250, 204, 21), "ACCENT2": (255, 200, 60),
    },
    # "Classique": rounded blocks on a dark grid.
    "classique": {
        "STYLE": "blocks",
        "BG": (24, 26, 36), "PANEL": (34, 37, 51), "CARD": (44, 48, 66),
        "GRID": (52, 56, 76), "GRID_MAJOR": (70, 75, 98),
        "CELL": (38, 41, 56), "TEXT": (229, 231, 235),
        "MUTED": (148, 155, 175), "ACCENT": (96, 165, 250),
        "SNAKE_HEAD": (37, 99, 235), "SNAKE_BODY": (59, 130, 246),
        "SNAKE_TAIL": (147, 197, 253), "APPLE_GREEN": (34, 197, 94),
        "APPLE_RED": (239, 68, 68), "LEAF": (21, 128, 61),
        "WARN": (251, 191, 36), "ACCENT2": (96, 165, 250),
    },
    # "Néon": an arcade cabinet. Black board with violet lines, a snake
    # made of cyan neon tubes, glowing "+" and "-" tokens, scanlines.
    "neon": {
        "STYLE": "neon",
        "BG": (6, 3, 16), "PANEL": (14, 8, 32), "CARD": (32, 16, 64),
        "GRID": (36, 16, 62), "GRID_MAJOR": (92, 34, 140),
        "CELL": (8, 5, 20), "TEXT": (240, 236, 255),
        "MUTED": (150, 140, 200), "ACCENT": (0, 240, 255),
        "SNAKE_HEAD": (200, 255, 255), "SNAKE_BODY": (0, 230, 255),
        "SNAKE_TAIL": (130, 70, 255), "APPLE_GREEN": (57, 255, 120),
        "APPLE_RED": (255, 45, 100), "LEAF": (57, 255, 120),
        "WARN": (255, 230, 0), "ACCENT2": (255, 50, 200),
    },
}
THEME_LABELS = {"classique": "Classique", "feu": "Feu",
                "neon": "Néon / Arcade"}
THEME_NAMES = ("classique", "feu", "neon")    # the first one by default
# colors of a flame particle as it cools down: yellow, orange, red, ember
FLAME_COLORS = ((255, 226, 140), (255, 150, 40), (225, 70, 18), (120, 26, 8))
PALETTES = {
    "flame": FLAME_COLORS,
    "green": ((210, 255, 220), (110, 231, 160), (34, 170, 90), (14, 70, 40)),
    "red": ((255, 180, 200), (240, 60, 95), (170, 20, 50), (70, 6, 20)),
    "cyan": ((220, 255, 255), (0, 230, 255), (0, 110, 200), (20, 30, 90)),
    "ngreen": ((220, 255, 230), (57, 255, 120), (20, 140, 60), (5, 40, 20)),
    "nred": ((255, 210, 225), (255, 45, 100), (150, 15, 60), (50, 5, 25)),
}
# layers of the flames to pick up: outside, body, core
PICKUP_LAYERS = {
    "green": ((21, 128, 61), (74, 222, 128), (220, 255, 225)),
    "red": ((127, 16, 36), (225, 29, 72), (255, 190, 205)),
}
MENU_FLAME = ((180, 50, 10), (251, 146, 40), (255, 236, 170))

STYLE = "fire"
BG = PANEL = CARD = GRID = GRID_MAJOR = CELL = (0, 0, 0)
TEXT = MUTED = ACCENT = ACCENT2 = WARN = (0, 0, 0)
SNAKE_HEAD = SNAKE_BODY = SNAKE_TAIL = (0, 0, 0)
APPLE_GREEN = APPLE_RED = LEAF = (0, 0, 0)


def apply_theme(name):
    """Use the colors of a theme for every screen."""
    globals().update(THEMES[name])


apply_theme(THEME_NAMES[0])

SPEEDS = (1, 2, 4, 8, 15, 30, 60, 120, 0)   # moves per second, 0 = max
HUMAN_SPEEDS = (3, 4, 5, 6, 8, 10, 12, 15)   # "Jouer toi-même"
# keys of the player: arrows, ZQSD (AZERTY) and WASD (QWERTY)
KEY_DIRS = {
    pygame.K_UP: "UP", pygame.K_z: "UP", pygame.K_w: "UP",
    pygame.K_LEFT: "LEFT", pygame.K_q: "LEFT", pygame.K_a: "LEFT",
    pygame.K_DOWN: "DOWN", pygame.K_s: "DOWN",
    pygame.K_RIGHT: "RIGHT", pygame.K_d: "RIGHT",
}
# wall of games: (moves per game for each frame, frames per second)
WALL_SPEEDS = ((1, 2), (1, 5), (1, 10), (1, 30), (2, 30), (5, 30),
               (20, 30), (100, 30))
MARGIN = 24
CARD_W, CARD_H = 440, 480    # cards of the menu carousel
CARD_GAP = 420               # distance between two cards
# The window has a fixed size: the board is scaled inside a fixed square,
# whatever the board size.
WIN_W, WIN_H = 1024, 700
BOARD_AREA = WIN_H - 2 * MARGIN
PANEL_X = MARGIN + BOARD_AREA + MARGIN
PANEL_W = WIN_W - PANEL_X - MARGIN


def lerp(a, b, t):
    """Color between a (t = 0) and b (t = 1)."""
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


EVENTS = {
    "hit_wall": "a percuté un mur",
    "hit_self": "s'est mordu",
    "length_0": "longueur tombée à 0",
    "starved": "trop longtemps sans manger",
    "loop": "tourne en rond",
}


def speed_label(speed):
    return "max" if speed == 0 else "%d coups/s" % speed


def nearest_speed_index(speed):
    if speed == 0:
        return len(SPEEDS) - 1
    best = min(range(len(SPEEDS) - 1), key=lambda i: abs(SPEEDS[i] - speed))
    return best


def wrap(text, font, width):
    """Cut a text into lines that fit in `width` pixels."""
    lines, line = [], ""
    for word in text.split():
        test = (line + " " + word).strip()
        if font.size(test)[0] <= width:
            line = test
        else:
            if line:
                lines.append(line)
            line = word
    if line:
        lines.append(line)
    return lines


class Gui:
    def __init__(self, board_size, speed=8, step_by_step=False):
        pygame.init()
        pygame.display.set_caption("Learn2Slither")
        self.font_big = pygame.font.Font(None, 84)
        self.font_title = pygame.font.Font(None, 44)
        self.font = pygame.font.Font(None, 28)
        self.font_small = pygame.font.Font(None, 22)
        self.font_tiny = pygame.font.Font(None, 16)
        self.font_card = pygame.font.Font(None, 25)
        self.carousel = 0.0       # position of the menu carousel
        self.wall_i = 3           # speed of the wall of games
        self.human_i = 3          # speed of "Jouer toi-même"
        self.font_mono = pygame.font.SysFont("monospace", 15, bold=True)
        self.clock = pygame.time.Clock()
        self.speed_i = nearest_speed_index(speed)
        self.step_by_step = step_by_step
        self.paused = False
        self.clicks = []          # mouse clicks of the last _events() call
        self.mouse = (-1, -1)     # last mouse position
        self.theme = THEME_NAMES[0]
        self.sprites = {}         # cache of the flame sprites
        self.particles = []       # flames: [x, y, vx, vy, age, life, size]
        self.last_tick = 0
        self.burst = False        # sparks already thrown for this death
        self.toast = None         # (text, end time): name of the style
        # Everything is drawn on `screen` (WIN_W x WIN_H). _flip() then
        # scales it to the real window, which can be resized or put in
        # full screen (F11). Only standard pygame functions are used.
        self.screen = pygame.Surface((WIN_W, WIN_H))
        self.view = (0, 0, 1.0)   # position and scale of the drawing
        self.fullscreen = False
        info = pygame.display.Info()
        k = 1.0
        if info.current_w > 0 and info.current_h > 0:
            k = min(0.92 * info.current_w / WIN_W,
                    0.85 * info.current_h / WIN_H)
            # never enlarge by default: 1:1 pixels stay sharp
            k = max(0.5, min(1.0, k))
        self.windowed = (int(WIN_W * k), int(WIN_H * k))
        os.environ.setdefault("SDL_VIDEO_CENTERED", "1")
        pygame.display.set_icon(make_icon())
        self.window = pygame.display.set_mode(self.windowed,
                                              pygame.RESIZABLE)
        self.resize(board_size)

    def toggle_fullscreen(self):
        """F11: full screen <-> window."""
        try:
            if self.fullscreen:
                self.window = pygame.display.set_mode(self.windowed,
                                                      pygame.RESIZABLE)
            else:
                self.window = pygame.display.set_mode((0, 0),
                                                      pygame.FULLSCREEN)
            self.fullscreen = not self.fullscreen
        except pygame.error:        # not possible on this screen
            self.window = pygame.display.get_surface()

    def toggle_theme(self):
        """T key: switch between the art directions."""
        i = THEME_NAMES.index(self.theme)
        self.theme = THEME_NAMES[(i + 1) % len(THEME_NAMES)]
        apply_theme(self.theme)
        self.toast = ("Style : " + THEME_LABELS[self.theme],
                      pygame.time.get_ticks() + 1400)

    def _flip(self):
        """Show the frame (with the scanlines of the neon style and the
        name of the style just chosen)."""
        if STYLE == "neon":
            self._scanlines()
        if self.toast and pygame.time.get_ticks() < self.toast[1]:
            img = self.font.render(self.toast[0], True, TEXT)
            box = img.get_rect(center=(WIN_W // 2, WIN_H - 62))
            box = box.inflate(36, 18)
            pygame.draw.rect(self.screen, CARD, box, border_radius=12)
            pygame.draw.rect(self.screen, ACCENT, box, 2, border_radius=12)
            self.screen.blit(img, img.get_rect(center=box.center))
        window = pygame.display.get_surface()
        ww, wh = window.get_size()
        k = min(ww / WIN_W, wh / WIN_H)
        size = (max(1, int(WIN_W * k)), max(1, int(WIN_H * k)))
        x, y = (ww - size[0]) // 2, (wh - size[1]) // 2
        self.view = (x, y, k)
        if size == (WIN_W, WIN_H):
            window.blit(self.screen, (x, y))
        else:
            window.fill((0, 0, 0))
            window.blit(pygame.transform.smoothscale(self.screen, size),
                        (x, y))
        pygame.display.flip()

    def _to_drawing(self, pos):
        """Window coordinates (mouse) -> coordinates in the drawing."""
        x, y, k = self.view
        return (int((pos[0] - x) / k), int((pos[1] - y) / k))

    def _scanlines(self):
        """Lines of an old CRT screen (neon style)."""
        size = self.screen.get_size()
        key = ("scanlines", size)
        if key not in self.sprites:
            lines = pygame.Surface(size, pygame.SRCALPHA)
            for y in range(0, size[1], 3):
                pygame.draw.line(lines, (0, 0, 0, 60), (0, y), (size[0], y))
            self.sprites[key] = lines
        self.screen.blit(self.sprites[key], (0, 0))

    def configure(self, speed, step_by_step):
        """Speed and step mode used by the next game."""
        self.speed_i = nearest_speed_index(speed)
        self.step_by_step = step_by_step
        self.paused = False

    # ------------------------------------------------------------- helpers
    @property
    def speed(self):
        return SPEEDS[self.speed_i]

    def resize(self, board_size):
        """Fit a board of any size in the fixed board square.

        The window never changes: only the size of the cells does.
        """
        self.board_size = board_size
        self.cell = BOARD_AREA // board_size
        self.board_px = self.cell * board_size
        offset = (BOARD_AREA - self.board_px) // 2
        self.board_rect = pygame.Rect(MARGIN + offset, MARGIN + offset,
                                      self.board_px, self.board_px)
        self.particles = []

    def text(self, txt, font, color, pos, center=False, right=False):
        surf = font.render(str(txt), True, color)
        rect = surf.get_rect()
        if center:
            rect.center = pos
        elif right:
            rect.topright = pos
        else:
            rect.topleft = pos
        self.screen.blit(surf, rect)
        return rect

    def _events(self):
        """Common events. Returns the list of key codes pressed.

        Closing the window raises Quit, ESC raises Back (main menu).
        """
        keys = []
        self.clicks = []
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                raise Quit()
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    raise Back()
                if event.key == pygame.K_t:
                    self.toggle_theme()
                    continue
                if event.key == pygame.K_F11:
                    self.toggle_fullscreen()
                    continue
                keys.append(event.key)
            elif event.type == pygame.MOUSEMOTION:
                self.mouse = self._to_drawing(event.pos)
            elif (event.type == pygame.MOUSEBUTTONDOWN
                  and event.button == 1):
                self.mouse = self._to_drawing(event.pos)
                self.clicks.append(self.mouse)
        return keys

    def _game_keys(self, keys):
        """Keys usable while the snake is playing."""
        step = False
        for key in keys:
            if key in (pygame.K_PLUS, pygame.K_KP_PLUS, pygame.K_EQUALS,
                       pygame.K_UP):
                self.speed_i = min(len(SPEEDS) - 1, self.speed_i + 1)
            elif key in (pygame.K_MINUS, pygame.K_KP_MINUS, pygame.K_DOWN):
                self.speed_i = max(0, self.speed_i - 1)
            elif key == pygame.K_s:
                self.step_by_step = not self.step_by_step
            elif key == pygame.K_p:
                self.paused = not self.paused
            elif key in (pygame.K_SPACE, pygame.K_RETURN, pygame.K_RIGHT):
                step = True
        return step

    # ------------------------------------------------------------ the board
    def draw_board(self, board, dead=False):
        if STYLE == "fire":
            self._draw_board_fire(board, dead)
        elif STYLE == "neon":
            self._draw_board_neon(board, dead)
        else:
            self._draw_board_blocks(board, dead)

    # --- "Feu" art direction
    def _draw_board_fire(self, board, dead):
        r, c, n = self.board_rect, self.cell, board.size
        pygame.draw.rect(self.screen, GRID_MAJOR, r.inflate(10, 10),
                         border_radius=8)
        pygame.draw.rect(self.screen, ACCENT, r.inflate(4, 4), 1,
                         border_radius=6)
        for y in range(n):                       # basalt tiles
            for x in range(n):
                color = CELL if (x + y) % 2 else GRID
                pygame.draw.rect(self.screen, color,
                                 (r.x + x * c, r.y + y * c, c, c))
        dt = self._frame_time()
        for (x, y) in board.green:
            self._fire_pickup(x, y, "green", dt)
        for (x, y) in board.red:
            self._fire_pickup(x, y, "red", dt)
        self._emit(r.x + random.uniform(0, r.w), r.bottom - c * 0.2, c,
                   0.6 * dt, speed=0.5, scale=0.35)    # floating embers
        if board.snake:
            self._lava_snake(board, dead, dt)
        self._flames(dt)
        if board.snake:
            self._eyes(board)

    def _fire_pickup(self, x, y, kind, dt):
        """A flame to pick up (green = bonus, red = malus): it flickers,
        glows on the basalt and throws sparks of its own color."""
        r, c = self.board_rect, self.cell
        cx, cy = r.x + x * c + c // 2, r.y + y * c + c // 2
        t = pygame.time.get_ticks() / 1000
        phase = x * 1.7 + y * 2.3
        flicker = math.sin(t * 9 + phase) + 0.5 * math.sin(t * 15.3 + phase)
        glow = self._sprite(c * 0.8, 1, palette=kind,
                            power=round(0.26 + 0.05 * flicker, 2))
        self.screen.blit(glow, (cx - glow.get_width() // 2,
                                cy - glow.get_height() // 2 + c // 8),
                         special_flags=pygame.BLEND_ADD)
        bed = pygame.Rect(0, 0, int(c * 0.5), max(2, int(c * 0.12)))
        bed.center = (cx, int(cy + c * 0.33))
        pygame.draw.ellipse(self.screen, PICKUP_LAYERS[kind][0], bed)
        outline = (35, 4, 12) if kind == "red" else None
        self._draw_flame(cx, cy - c * 0.02, c * 0.72 * (1 + 0.06 * flicker),
                         c * 0.44, PICKUP_LAYERS[kind],
                         c * 0.06 * math.sin(t * 6 + phase), outline)
        rate = (9 if kind == "green" else 7) * dt
        self._emit(cx, cy - c * 0.2, c, rate, speed=0.7, scale=0.38,
                   spread=0.15, palette=kind)

    def _draw_flame(self, cx, cy, height, width, layers, sway, outline=None,
                    dest=None):
        """A flame shape: round bottom, pointed top that sways. Drawn in
        3 layers (outside, body, bright core)."""
        dest = dest or self.screen
        if outline:
            pygame.draw.polygon(dest, outline, self._flame_points(
                cx, cy, height * 1.12, width * 1.22, sway))
        for scale, color in zip((1.0, 0.68, 0.38), layers):
            pts = self._flame_points(cx, cy + height * (1 - scale) * 0.32,
                                     height * scale, width * scale,
                                     sway * scale)
            pygame.draw.polygon(dest, color, pts)

    @staticmethod
    def _flame_points(cx, cy, height, width, sway):
        """Outline of a flame centered on (cx, cy)."""
        rad = width / 2
        by = cy + height / 2 - rad              # center of the round bottom
        tip = (cx + sway, cy - height / 2)
        pts = [(cx + rad * math.cos(math.pi - k * math.pi / 12),
                by + rad * math.sin(math.pi - k * math.pi / 12))
               for k in range(13)]              # bottom: left -> right

        def curve(p0, p1, p2, u):
            return ((1 - u) ** 2 * p0[0] + 2 * (1 - u) * u * p1[0]
                    + u * u * p2[0],
                    (1 - u) ** 2 * p0[1] + 2 * (1 - u) * u * p1[1]
                    + u * u * p2[1])

        right = (cx + rad * 1.05 + sway * 0.3, by - height * 0.42)
        left = (cx - rad * 1.05 + sway * 0.3, by - height * 0.42)
        pts += [curve((cx + rad, by), right, tip, k / 8) for k in range(1, 9)]
        pts += [curve(tip, left, (cx - rad, by), k / 8) for k in range(1, 8)]
        return pts

    def _frame_time(self):
        """Seconds since the previous frame (to animate the flames)."""
        now = pygame.time.get_ticks()
        dt = min(0.05, (now - self.last_tick) / 1000) if self.last_tick else 0
        self.last_tick = now
        return dt

    def _emit(self, x, y, c, amount, speed=1.0, scale=1.0, spread=0.3,
              palette="flame", life=1.0):
        """Add flame particles at (x, y). `amount` can be fractional."""
        count = int(amount) + (random.random() < amount - int(amount))
        for _ in range(count):
            self.particles.append([
                x + random.uniform(-spread, spread) * c,
                y + random.uniform(-spread, spread) * c,
                random.uniform(-0.35, 0.35) * c,
                -random.uniform(0.5, 1.4) * c * speed,
                0.0, random.uniform(0.35, 0.7) * life,
                random.uniform(0.24, 0.46) * c * scale, palette])

    def _sprite(self, size, stage, power=1.0, palette="flame"):
        """A round glowing sprite, drawn with additive blending."""
        size = max(2, int(size))
        key = (size, stage, power, palette)
        if key not in self.sprites:
            surf = pygame.Surface((2 * size, 2 * size))    # black = no light
            color = PALETTES[palette][stage]
            for i in range(size, 0, -1):
                k = (1 - i / size) ** 1.4 * power
                pygame.draw.circle(surf, tuple(int(ch * k) for ch in color),
                                   (size, size), i)
            self.sprites[key] = surf
        return self.sprites[key]

    def _flames(self, dt):
        """Move, cool down and draw every flame particle."""
        alive = []
        for p in self.particles:
            p[4] += dt
            if p[4] >= p[5]:
                continue
            p[0] += p[2] * dt
            p[1] += p[3] * dt
            p[3] -= p[6] * 2.5 * dt             # hot air goes up faster
            t = p[4] / p[5]
            size = p[6] * (1 - 0.6 * t)
            sprite = self._sprite(size, min(3, int(t * 4)), palette=p[7])
            self.screen.blit(sprite, (p[0] - size, p[1] - size),
                             special_flags=pygame.BLEND_ADD)
            alive.append(p)
        self.particles = alive[-900:]

    def _lava_snake(self, board, dead, dt):
        """A thick body of molten lava with a bright core, glowing on the
        board, and flames escaping from it."""
        r, c = self.board_rect, self.cell
        pts = [(r.x + x * c + c // 2, r.y + y * c + c // 2)
               for (x, y) in board.snake]
        n = len(pts)
        for (px, py) in pts[::2]:                  # glow under the body
            glow = self._sprite(c * 0.9, 1, power=0.35)
            self.screen.blit(glow, (px - glow.get_width() // 2,
                                    py - glow.get_height() // 2),
                             special_flags=pygame.BLEND_ADD)

        def color(i):
            t = i / max(1, n - 1)
            if dead:
                return lerp((90, 40, 30), (40, 24, 20), t)     # ashes
            if t < 0.5:
                return lerp(SNAKE_HEAD, SNAKE_BODY, t * 2)
            return lerp(SNAKE_BODY, SNAKE_TAIL, (t - 0.5) * 2)

        def width(i):
            return max(3, int(c * (0.84 - 0.3 * i / max(1, n - 1))))

        for i in range(n - 1, 0, -1):
            pygame.draw.line(self.screen, color(i), pts[i], pts[i - 1],
                             width(i))
            pygame.draw.circle(self.screen, color(i), pts[i], width(i) // 2)
        if not dead:                              # molten core
            for i in range(n - 1, 0, -1):
                core = lerp(color(i), (255, 214, 102), 0.55)
                pygame.draw.line(self.screen, core, pts[i], pts[i - 1],
                                 max(1, width(i) // 3))
        head = (120, 50, 35) if dead else SNAKE_HEAD
        pygame.draw.circle(self.screen, head, pts[0], int(width(0) * 0.6))
        hx, hy = pts[0]
        if dead:
            if not self.burst:                    # sparks, once per death
                self._emit(hx, hy, c, 45, speed=1.8, spread=0.5)
                self.burst = True
            return
        self.burst = False
        self._emit(hx, hy - c * 0.25, c, 150 * dt, speed=1.4, scale=1.3)
        rate = 14 * min(1.0, 40 / n) * dt
        for (px, py) in pts[1:]:
            self._emit(px, py - c * 0.15, c, rate, scale=0.9)

    # --- "Néon" art direction
    def _draw_board_neon(self, board, dead):
        r, c, n = self.board_rect, self.cell, board.size
        dt = self._frame_time()
        pygame.draw.rect(self.screen, CELL, r)
        for i in range(1, n):
            pygame.draw.line(self.screen, GRID, (r.x + i * c, r.y),
                             (r.x + i * c, r.bottom - 1))
            pygame.draw.line(self.screen, GRID, (r.x, r.y + i * c),
                             (r.right - 1, r.y + i * c))
        self._neon_rect(r.inflate(10, 10), ACCENT2)
        for (x, y) in board.green:
            self._neon_token(x, y, "green")
        for (x, y) in board.red:
            self._neon_token(x, y, "red")
        if board.snake:
            self._neon_snake(board, dead)
        self._flames(dt)
        if board.snake:
            self._eyes(board)

    def _neon_rect(self, rect, color, dest=None):
        """A rectangle of neon light: a bright line and its glow."""
        dest = dest or self.screen
        for grow, k, width in ((10, 0.12, 4), (5, 0.3, 3), (0, 1.0, 2)):
            pygame.draw.rect(dest, lerp(BG, color, k),
                             rect.inflate(grow, grow), width,
                             border_radius=10 + grow // 2)

    def _neon_path(self, pts, colors, width, dest=None):
        """Neon tubes along a path: glow layers first, then the bright
        line and its white core, so that no segment hides another."""
        dest = dest or self.screen
        layers = ((2.4, 0.13), (1.6, 0.32), (1.0, 1.0), (0.35, -1))
        for scale, k in layers:
            w = max(1, int(width * scale))
            for i in range(len(pts) - 1):
                color = (lerp(colors[i], (255, 255, 255), 0.7) if k < 0
                         else lerp(BG, colors[i], k))
                pygame.draw.line(dest, color, pts[i], pts[i + 1], w)
                pygame.draw.circle(dest, color, pts[i], w // 2)
                pygame.draw.circle(dest, color, pts[i + 1], w // 2)

    def _neon_snake(self, board, dead):
        r, c = self.board_rect, self.cell
        pts = [(r.x + x * c + c // 2, r.y + y * c + c // 2)
               for (x, y) in board.snake]
        n = len(pts)
        colors = [(60, 70, 110) if dead else
                  lerp(SNAKE_BODY, SNAKE_TAIL, i / max(1, n - 1))
                  for i in range(n)]
        self._neon_path(pts, colors, max(2, int(c * 0.3)))
        hx, hy = pts[0]
        if not dead:
            glow = self._sprite(c * 0.9, 1, power=0.45, palette="cyan")
            self.screen.blit(glow, (hx - glow.get_width() // 2,
                                    hy - glow.get_height() // 2),
                             special_flags=pygame.BLEND_ADD)
        pygame.draw.circle(self.screen, (70, 80, 120) if dead
                           else SNAKE_HEAD, pts[0], int(c * 0.33))
        pygame.draw.circle(self.screen, ACCENT2, pts[0], int(c * 0.33), 2)
        if dead and not self.burst:                 # pixel sparks
            self._emit(hx, hy, c, 40, speed=1.6, spread=0.5,
                       palette="cyan", scale=0.6)
        self.burst = dead

    def _neon_token(self, x, y, kind):
        """Bonus "+" (green) or malus "-" (red), as glowing neon rings."""
        r, c = self.board_rect, self.cell
        cx, cy = r.x + x * c + c // 2, r.y + y * c + c // 2
        t = pygame.time.get_ticks() / 1000
        pulse = 0.5 + 0.5 * math.sin(t * 4 + x * 1.3 + y)
        glow = self._sprite(c * 0.7, 1, power=round(0.22 + 0.16 * pulse, 2),
                            palette="ngreen" if kind == "green" else "nred")
        self.screen.blit(glow, (cx - glow.get_width() // 2,
                                cy - glow.get_height() // 2),
                         special_flags=pygame.BLEND_ADD)
        self._token_shape(self.screen, cx, cy, c, kind)

    @staticmethod
    def _token_shape(dest, cx, cy, c, kind):
        color = APPLE_GREEN if kind == "green" else APPLE_RED
        rad = max(3, int(c * 0.27))
        for grow, k, width in ((5, 0.18, 3), (2, 0.42, 3), (0, 1.0, 2)):
            pygame.draw.circle(dest, lerp(BG, color, k), (cx, cy),
                               rad + grow, width)
        sym = max(2, int(rad * 0.55))
        bright = lerp(color, (255, 255, 255), 0.45)
        lw = max(2, c // 16)
        pygame.draw.line(dest, bright, (cx - sym, cy), (cx + sym, cy), lw)
        if kind == "green":
            pygame.draw.line(dest, bright, (cx, cy - sym), (cx, cy + sym),
                             lw)

    # --- "Classique" art direction
    def _draw_board_blocks(self, board, dead):
        r = self.board_rect
        pygame.draw.rect(self.screen, GRID, r.inflate(8, 8), border_radius=10)
        c = self.cell
        for y in range(board.size):
            for x in range(board.size):
                pygame.draw.rect(self.screen, CELL,
                                 (r.x + x * c + 1, r.y + y * c + 1,
                                  c - 2, c - 2), border_radius=4)
        for (x, y) in board.green:
            self._apple(x, y, APPLE_GREEN)
        for (x, y) in board.red:
            self._apple(x, y, APPLE_RED)
        n = len(board.snake)
        for i, (x, y) in enumerate(reversed(board.snake)):
            k = i / max(1, n - 1)
            color = tuple(int(SNAKE_TAIL[j] + (SNAKE_BODY[j] - SNAKE_TAIL[j])
                              * k) for j in range(3))
            if i == n - 1:
                color = APPLE_RED if dead else SNAKE_HEAD
            pygame.draw.rect(self.screen, color,
                             (r.x + x * c + 2, r.y + y * c + 2, c - 4, c - 4),
                             border_radius=max(3, c // 4))
        if board.snake:
            self._eyes(board)

    def _apple(self, x, y, color):
        r, c = self.board_rect, self.cell
        center = (r.x + x * c + c // 2, r.y + y * c + c // 2 + c // 16)
        pygame.draw.circle(self.screen, color, center, int(c * 0.36))
        pygame.draw.circle(self.screen, (255, 255, 255),
                           (center[0] - c // 8, center[1] - c // 8),
                           max(2, c // 14))
        pygame.draw.ellipse(self.screen, LEAF,
                            (center[0], center[1] - int(c * 0.5),
                             c // 4, c // 6))

    def _eyes(self, board):
        r, c = self.board_rect, self.cell
        hx, hy = board.head
        cx, cy = r.x + hx * c + c // 2, r.y + hy * c + c // 2
        dx, dy = {"UP": (0, -1), "DOWN": (0, 1), "LEFT": (-1, 0),
                  "RIGHT": (1, 0)}.get(board.last_action, (0, -1))
        ox, oy = -dy, dx            # perpendicular to the direction
        for side in (-1, 1):
            ex = cx + dx * c // 6 + side * ox * c // 5
            ey = cy + dy * c // 6 + side * oy * c // 5
            pygame.draw.circle(self.screen, (255, 255, 255), (ex, ey),
                               max(2, c // 9))
            pygame.draw.circle(self.screen, (15, 23, 42),
                               (ex + dx * 2, ey + dy * 2), max(1, c // 18))

    # ------------------------------------------------------------ side panel
    def draw_panel(self, info):
        x0, w = PANEL_X, PANEL_W
        h = self.screen.get_height()
        pygame.draw.rect(self.screen, PANEL, (x0, 16, w, h - 32),
                         border_radius=14)
        if STYLE != "blocks":
            pygame.draw.rect(self.screen, GRID_MAJOR, (x0, 16, w, h - 32), 1,
                             border_radius=14)
        x = x0 + 18
        y = 30
        self.text("Learn2Slither", self.font_title, ACCENT, (x, y))
        y += 44
        mode = "APPRENTISSAGE" if info["learn"] else "SANS APPRENTISSAGE"
        mode = info.get("mode", mode)
        self.text(mode, self.font_small,
                  APPLE_GREEN if info["learn"] else WARN, (x, y))
        y += 28
        rows = [
            ("Session", "%d / %d" % (info["session"], info["sessions"])),
            ("Longueur", info["length"]),
            ("Longueur max (session)", info["max_length"]),
            ("Meilleure longueur", info["best_length"]),
            ("Durée", info["duration"]),
            (info.get("action_label", "Action"), info["action"] or "-"),
            ("Epsilon", "%.3f" % info["epsilon"] if info["learn"] else "-"),
            ("Vitesse", info.get("speed_text", speed_label(self.speed))),
        ]
        for label, value in rows:
            self.text(label, self.font_small, MUTED, (x, y))
            self.text(value, self.font, TEXT, (x0 + w - 18, y - 3),
                      right=True)
            y += 28
        y += 6
        self.text("Vision du serpent", self.font_small, MUTED, (x, y))
        y += 22
        y = self._draw_vision(info.get("vision_text", ""), x, y,
                              h - 170 - y, w - 36)
        y = max(y + 10, h - 150)
        state = "PAS À PAS" if self.step_by_step else (
            "PAUSE" if self.paused else "EN COURS")
        state = info.get("state", state)
        self.text(state, self.font, WARN if state != "EN COURS" else ACCENT,
                  (x, y))
        y += 30
        help_lines = info.get("help", (
            "ESPACE : coup suivant   S : pas à pas",
            "P : pause    +/- : vitesse    T : thème",
            "F11 : plein écran    ÉCHAP : menu"))
        for line in help_lines:
            self.text(line, self.font_small, MUTED, (x, y))
            y += 20

    def _draw_vision(self, vision_text, x, y, max_h, max_w):
        """The vision cross, scaled to fit in max_w x max_h pixels."""
        lines = vision_text.split("\n") if vision_text else []
        if not lines:
            return y
        cols = max(len(line) for line in lines)
        step = max(3, min(16, max_h // len(lines), max_w // cols))
        size = max(2, step - 1)
        colors = {"G": APPLE_GREEN, "R": APPLE_RED, "H": SNAKE_HEAD,
                  "S": SNAKE_BODY, "W": MUTED, "0": GRID}
        for row, line in enumerate(lines):
            for col, ch in enumerate(line):
                if ch == " ":
                    continue
                pygame.draw.rect(self.screen, colors.get(ch, TEXT),
                                 (x + col * step, y + row * step,
                                  size, size), border_radius=3)
        return y + len(lines) * step

    def show(self, board, info, dead=False):
        self.screen.fill(BG)
        self.draw_board(board, dead)
        self.draw_panel(info)
        if dead:
            self._overlay("GAME OVER",
                          "%s  -  longueur %d (max %d)" % (
                              EVENTS.get(info["event"], info["event"]),
                              info["length"], info["max_length"]),
                          info.get("hint"))
        elif info.get("hint"):
            self._banner(info["hint"])
        self._flip()

    def _banner(self, text):
        """A message in the middle of the board (e.g. how to start)."""
        img = self.font.render(text, True, TEXT)
        box = img.get_rect(center=self.board_rect.center).inflate(40, 24)
        pygame.draw.rect(self.screen, CARD, box, border_radius=12)
        pygame.draw.rect(self.screen, ACCENT, box, 2, border_radius=12)
        self.screen.blit(img, img.get_rect(center=box.center))

    def _overlay(self, title, subtitle, hint=None):
        r = self.board_rect
        shade = pygame.Surface(r.size, pygame.SRCALPHA)
        shade.fill((10, 10, 20, 170))
        self.screen.blit(shade, r.topleft)
        self.text(title, self.font_big, TEXT, (r.centerx, r.centery - 20),
                  center=True)
        self.text(subtitle, self.font, MUTED, (r.centerx, r.centery + 30),
                  center=True)
        if hint:
            self.text(hint, self.font, ACCENT, (r.centerx, r.centery + 70),
                      center=True)

    # ------------------------------------------------------ human player
    @property
    def human_speed(self):
        return HUMAN_SPEEDS[self.human_i]

    def human_keys(self):
        """Read the keyboard during a game of the player. Returns the
        directions pressed, in order (+/- change the speed)."""
        directions = []
        for key in self._events():
            if key in KEY_DIRS:
                directions.append(KEY_DIRS[key])
            elif key in (pygame.K_PLUS, pygame.K_KP_PLUS, pygame.K_EQUALS):
                self.human_i = min(len(HUMAN_SPEEDS) - 1, self.human_i + 1)
            elif key in (pygame.K_MINUS, pygame.K_KP_MINUS):
                self.human_i = max(0, self.human_i - 1)
        return directions

    def human_wait(self, board, info, delay):
        """Show the board for `delay` ms. Returns the directions pressed
        meanwhile (delay = 0: wait for the first direction)."""
        pressed = []
        start = pygame.time.get_ticks()
        while True:
            pressed += self.human_keys()
            self.show(board, info)
            self.clock.tick(60)
            if delay == 0 and pressed:
                return pressed
            if delay and pygame.time.get_ticks() - start >= delay:
                return pressed

    def human_game_over(self, board, info):
        """GAME OVER of the player: ENTER to play again (ESC: menu)."""
        while True:
            keys = self._events()
            self.show(board, info, dead=True)
            self.clock.tick(30)
            if any(k in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE)
                   for k in keys):
                return

    # ------------------------------------------------------------- timing
    def wait_step(self, board, info):
        """Show the board, then wait (speed or key in step-by-step mode)."""
        self.show(board, info)
        if self.step_by_step or self.paused:
            while True:
                step = self._game_keys(self._events())
                if (step and (self.step_by_step or self.paused)) or (
                        not self.step_by_step and not self.paused):
                    return
                self.show(board, info)
                self.clock.tick(30)
        if self.speed == 0:
            self._game_keys(self._events())
            return
        delay = 1000 // self.speed
        start = pygame.time.get_ticks()
        while pygame.time.get_ticks() - start < delay:
            self._game_keys(self._events())
            if self.step_by_step or self.paused:
                return self.wait_step(board, info)
            if STYLE != "blocks":
                self.show(board, info)          # animations keep moving
            self.clock.tick(60)

    def game_over(self, board, info):
        """Short game over screen between two sessions."""
        self.show(board, info, dead=True)
        if self.speed == 0 and not self.step_by_step:
            return
        start = pygame.time.get_ticks()
        while True:
            step = self._game_keys(self._events())
            if self.step_by_step:
                if step:
                    return
            elif pygame.time.get_ticks() - start > 900 or step:
                return
            self.show(board, info, dead=True)
            self.clock.tick(30)

    # -------------------------------------------------------------- lobby
    def lobby(self, options):
        """Configuration screen. `options` is a dict, returned modified."""
        models = ["(nouveau modèle)"] + list_models()
        if options["load"] and options["load"] not in models:
            models.append(options["load"])
        model_i = models.index(options["load"]) if options["load"] else 0
        sessions_list = [1, 5, 10, 20, 50, 100, 1000, 10000]
        if options["sessions"] not in sessions_list:
            sessions_list = sorted(sessions_list + [options["sessions"]])
        save_list = ["non"] + ([options["save"]] if options["save"] else [])
        save_list.append("models/lobby.txt")
        save_i = 1 if options["save"] else 0
        fields = ["model", "sessions", "size", "speed", "learn", "step",
                  "save", "start"]
        sel = len(fields) - 1
        while True:
            values = {
                "model": models[model_i],
                "sessions": str(options["sessions"]),
                "size": "%d x %d" % (options["size"], options["size"]),
                "speed": speed_label(self.speed),
                "learn": "OUI" if options["learn"] else "NON (-dontlearn)",
                "step": "OUI" if self.step_by_step else "NON",
                "save": save_list[save_i],
                "start": "",
            }
            labels = {
                "model": "Modèle", "sessions": "Sessions",
                "size": "Taille du plateau", "speed": "Vitesse",
                "learn": "Apprentissage", "step": "Pas à pas",
                "save": "Sauvegarder dans", "start": "LANCER",
            }
            self._draw_lobby(fields, labels, values, sel, models[model_i])
            for key in self._events():
                delta = 0
                if key in (pygame.K_UP, pygame.K_w):
                    sel = (sel - 1) % len(fields)
                elif key in (pygame.K_DOWN, pygame.K_TAB):
                    sel = (sel + 1) % len(fields)
                elif key in (pygame.K_LEFT, pygame.K_a):
                    delta = -1
                elif key in (pygame.K_RIGHT, pygame.K_d):
                    delta = 1
                elif key in (pygame.K_RETURN, pygame.K_KP_ENTER,
                             pygame.K_SPACE):
                    if fields[sel] == "start" or key != pygame.K_SPACE:
                        options["load"] = (None if model_i == 0
                                           else models[model_i])
                        options["save"] = (None if save_i == 0
                                           else save_list[save_i])
                        options["speed"] = self.speed
                        options["step_by_step"] = self.step_by_step
                        return options
                    delta = 1
                if not delta:
                    continue
                f = fields[sel]
                if f == "model":
                    model_i = (model_i + delta) % len(models)
                elif f == "sessions":
                    i = sessions_list.index(options["sessions"]) + delta
                    i = max(0, min(len(sessions_list) - 1, i))
                    options["sessions"] = sessions_list[i]
                elif f == "size":
                    options["size"] = max(5, min(30, options["size"] + delta))
                    self.resize(options["size"])
                elif f == "speed":
                    self.speed_i = max(0, min(len(SPEEDS) - 1,
                                              self.speed_i + delta))
                elif f == "learn":
                    options["learn"] = not options["learn"]
                elif f == "step":
                    self.step_by_step = not self.step_by_step
                elif f == "save":
                    save_i = (save_i + delta) % len(save_list)
            self.clock.tick(30)

    def _draw_lobby(self, fields, labels, values, sel, model):
        self.screen.fill(BG)
        w, h = self.screen.get_size()
        self._title_snake(w // 2, 70)
        self.text("Learn2Slither", self.font_big, TEXT, (w // 2, 140),
                  center=True)
        self.text("un serpent qui apprend par renforcement (Q-learning)",
                  self.font, MUTED, (w // 2, 188), center=True)
        box = pygame.Rect(w // 2 - 300, 220, 600, 44 * len(fields) + 24)
        pygame.draw.rect(self.screen, PANEL, box, border_radius=16)
        y = box.y + 14
        for i, f in enumerate(fields):
            row = pygame.Rect(box.x + 12, y, box.w - 24, 38)
            if i == sel:
                pygame.draw.rect(self.screen, CARD, row, border_radius=10)
            if f == "start":
                color = APPLE_GREEN if i == sel else TEXT
                self.text("LANCER  (ENTRÉE)", self.font_title, color,
                          row.center, center=True)
            else:
                self.text(labels[f], self.font, MUTED,
                          (row.x + 16, row.y + 10))
                value = values[f]
                if i == sel:
                    value = "<  %s  >" % value
                self.text(value, self.font, TEXT,
                          (row.right - 16, row.y + 10), right=True)
            y += 44
        info = model_summary(model)
        if info:
            self.text(info, self.font_small, MUTED, (w // 2, box.bottom + 18),
                      center=True)
        self.text("HAUT/BAS : choisir    GAUCHE/DROITE : modifier    "
                  "ENTRÉE : lancer    T : thème    ÉCHAP : menu",
                  self.font_small, MUTED, (w // 2, h - 28), center=True)
        self._flip()

    def _title_snake(self, cx, cy, dt=0.0):
        c = 22
        cells = [(-3, 0), (-2, 0), (-1, 0), (0, 0), (1, 0), (1, -1)]
        if STYLE == "fire":
            pts = [(cx + x * c + c // 2, cy + y * c + c // 2)
                   for (x, y) in cells]
            for i in range(len(pts) - 1):
                color = lerp(SNAKE_TAIL, SNAKE_BODY, i / (len(pts) - 1))
                pygame.draw.line(self.screen, color, pts[i], pts[i + 1],
                                 c - 4)
                pygame.draw.circle(self.screen, color, pts[i], (c - 4) // 2)
            pygame.draw.circle(self.screen, SNAKE_HEAD, pts[-1], c // 2)
            self._emit(pts[-1][0], pts[-1][1] - 6, c, 60 * dt)
            for (px, py) in pts[:-1]:
                self._emit(px, py - 4, c, 8 * dt, scale=0.8)
        elif STYLE == "neon":
            pts = [(cx + x * c + c // 2, cy + y * c + c // 2)
                   for (x, y) in cells]
            colors = [lerp(SNAKE_TAIL, SNAKE_BODY, i / (len(pts) - 1))
                      for i in range(len(pts))]
            self._neon_path(pts, colors, 7)
            pygame.draw.circle(self.screen, SNAKE_HEAD, pts[-1], 9)
        else:
            for i, (x, y) in enumerate(cells):
                color = SNAKE_HEAD if i == len(cells) - 1 else SNAKE_BODY
                pygame.draw.rect(self.screen, color,
                                 (cx + x * c, cy + y * c, c - 3, c - 3),
                                 border_radius=6)
        green = (cx + 3 * c + c // 2, cy - c + c // 2)
        red = (cx - 5 * c + c // 2, cy + c // 2)
        if STYLE == "fire":
            sway = 2 * math.sin(pygame.time.get_ticks() / 150)
            self._draw_flame(green[0], green[1], c * 1.1, c * 0.7,
                             PICKUP_LAYERS["green"], sway)
            self._draw_flame(red[0], red[1], c * 1.1, c * 0.7,
                             PICKUP_LAYERS["red"], -sway, (35, 4, 12))
        elif STYLE == "neon":
            self._token_shape(self.screen, green[0], green[1], 30, "green")
            self._token_shape(self.screen, red[0], red[1], 30, "red")
        else:
            pygame.draw.circle(self.screen, APPLE_GREEN, green, c // 2 - 2)
            pygame.draw.circle(self.screen, APPLE_RED, red, c // 2 - 2)

    # ------------------------------------------------------------ results
    def results(self, results, options):
        """Final screen with statistics. Returns when the user leaves it."""
        while True:
            self._draw_results(results, options)
            try:
                keys = self._events()
            except Back:
                return
            if self.clicks or any(k in (pygame.K_RETURN, pygame.K_KP_ENTER,
                                        pygame.K_SPACE) for k in keys):
                return
            self.clock.tick(30)

    def _draw_results(self, results, options):
        self.screen.fill(BG)
        w, h = self.screen.get_size()
        self.text("Résultats", self.font_big, TEXT, (w // 2, 60), center=True)
        # final length of each session (what the evaluation grid checks)
        lengths = [r["length"] for r in results] or [0]
        n = max(1, len(results))
        best = max([r["max_length"] for r in results] or [0])
        duration = max([r["duration"] for r in results] or [0])
        ge10 = 100 * sum(x >= 10 for x in lengths) // n
        tiles = [
            ("Sessions", str(len(results))),
            ("Meilleure longueur", str(best)),
            ("Longueur moyenne", "%.1f" % (sum(lengths) / n)),
            ("Durée max", str(duration)),
            ("Longueur >= 10", "%d%%" % ge10),
        ]
        tw = (w - 2 * MARGIN - 4 * 12) // 5
        for i, (label, value) in enumerate(tiles):
            r = pygame.Rect(MARGIN + i * (tw + 12), 110, tw, 90)
            pygame.draw.rect(self.screen, PANEL, r, border_radius=12)
            self.text(value, self.font_title, ACCENT,
                      (r.centerx, r.y + 36), center=True)
            self.text(label, self.font_small, MUTED,
                      (r.centerx, r.y + 70), center=True)
        chart = pygame.Rect(MARGIN, 225, w - 2 * MARGIN, h - 225 - 70)
        self._chart(chart, lengths)
        mode = "apprentissage" if options["learn"] else "sans apprentissage"
        model = options["load"] or "nouveau modèle"
        size = options["size"]
        self.text("%s  |  %s  |  plateau %dx%d" % (model, mode, size, size),
                  self.font_small, MUTED, (w // 2, h - 52), center=True)
        self.text("ENTRÉE / ÉCHAP : retour au menu", self.font_small,
                  TEXT, (w // 2, h - 28), center=True)
        self._flip()

    def _chart(self, rect, values):
        pygame.draw.rect(self.screen, PANEL, rect, border_radius=12)
        self.text("Longueur finale par session", self.font_small, MUTED,
                  (rect.x + 14, rect.y + 10))
        area = pygame.Rect(rect.x + 44, rect.y + 36, rect.w - 60,
                           rect.h - 60)
        bars = values
        if len(values) > area.w // 3:              # too many: average groups
            k = -(-len(values) // (area.w // 3))
            bars = [sum(values[i:i + k]) / len(values[i:i + k])
                    for i in range(0, len(values), k)]
        top = max(max(bars), 10)
        for tick in (0, 10, top):
            ty = area.bottom - int(area.h * tick / top)
            pygame.draw.line(self.screen, GRID, (area.x, ty),
                             (area.right, ty))
            self.text("%d" % tick, self.font_small, MUTED,
                      (area.x - 8, ty - 7), right=True)
        bw = area.w / len(bars)
        for i, v in enumerate(bars):
            bh = int(area.h * v / top)
            color = APPLE_GREEN if v >= 10 else SNAKE_BODY
            pygame.draw.rect(self.screen, color,
                             (area.x + int(i * bw) + 1, area.bottom - bh,
                              max(1, int(bw) - 2), bh),
                             border_radius=2)

    # ---------------------------------------------------------- main menu
    def menu(self, entries, sel=1):
        """Main menu: a carousel of demos, like the game selection screen
        of an arcade cabinet. Returns the chosen entry.

        ESC or closing the window in the menu quits the program.
        """
        self.resize(10)
        self.carousel = float(sel)
        while True:
            hits = self._draw_carousel(entries, sel)
            try:
                keys = self._events()
            except Back:
                raise Quit()
            for click in self.clicks:
                for target, rect in hits:
                    if rect.collidepoint(click):
                        if target == "launch":
                            return entries[sel]
                        sel = (sel + target) % len(entries)
                        break
            for key in keys:
                if key in (pygame.K_LEFT, pygame.K_UP, pygame.K_a,
                           pygame.K_w):
                    sel = (sel - 1) % len(entries)
                elif key in (pygame.K_RIGHT, pygame.K_DOWN, pygame.K_d,
                             pygame.K_s, pygame.K_TAB):
                    sel = (sel + 1) % len(entries)
                elif key in (pygame.K_RETURN, pygame.K_KP_ENTER,
                             pygame.K_SPACE):
                    return entries[sel]
            self.clock.tick(60)

    def _draw_carousel(self, entries, sel):
        """Draw the menu. Returns the clickable zones: ("launch", rect) for
        the card in the middle, (delta, rect) for the others."""
        w, h = self.screen.get_size()
        n = len(entries)
        dt = self._frame_time()
        diff = (sel - self.carousel + n / 2) % n - n / 2   # shortest way
        self.carousel = (self.carousel + diff * min(1.0, dt * 12)) % n
        ticks = pygame.time.get_ticks()
        if STYLE == "fire":
            self.screen.blit(self._menu_background(w, h), (0, 0))
            self._emit(random.uniform(0, w), h + 8, 46, 170 * dt, speed=1.1,
                       scale=1.4, spread=0.2)                # fire curtain
            self._emit(random.uniform(0, w), h - 20, 30, 5 * dt, speed=1.8,
                       scale=0.22, life=3.5)                 # embers
        elif STYLE == "neon":
            self._neon_background(w, h, ticks / 1000)
        else:
            self.screen.fill(BG)
        title = "Learn2Slither"
        tw = self.font_big.size(title)[0]
        tpos = (w // 2 - tw // 2, 18)
        if STYLE == "fire":
            self._glow_title(title, tpos, (170, 70, 12), (255, 240, 214))
            self._emit(tpos[0] + random.uniform(0, tw), tpos[1] + 14, 30,
                       30 * dt, speed=0.9, scale=0.7)
        elif STYLE == "neon":
            self._glow_title(title, tpos, (180, 30, 150), (200, 255, 255))
        else:
            self.text(title, self.font_big, TEXT, tpos)
        hits = []
        cy = 100 + CARD_H // 2
        cards = []
        for i in range(n):
            d = (i - self.carousel + n / 2) % n - n / 2
            if abs(d) < 1.9:
                cards.append((abs(d), d, i))
        for dist, d, i in sorted(cards, reverse=True):    # middle on top
            card = self._card_surface(entries[i], i, n)
            k = min(1.0, dist)
            if k > 0.01:
                scale = 1 - 0.3 * k
                size = (int(CARD_W * scale), int(CARD_H * scale))
                card = pygame.transform.smoothscale(card, size)
                shade = int(255 * (1 - 0.55 * k))
                card.fill((shade, shade, shade, 255),
                          special_flags=pygame.BLEND_RGBA_MULT)
            rect = card.get_rect(center=(int(w / 2 + d * CARD_GAP),
                                         int(cy + 18 * k)))
            self.screen.blit(card, rect)
            hits.append(("launch" if i == sel else (i - sel), rect))
        middle = pygame.Rect(0, 0, CARD_W, CARD_H)
        middle.center = (w // 2, cy)
        if abs(diff) < 0.05:                              # card at rest
            pulse = 0.5 + 0.5 * math.sin(ticks / 260)
            pygame.draw.rect(self.screen, lerp(ACCENT, TEXT, pulse * 0.6),
                             middle.inflate(6, 6), 3, border_radius=21)
            if (ticks // 520) % 2:
                self.text("ENTRÉE : LANCER", self.font, ACCENT,
                          (middle.centerx, middle.bottom - 22), center=True)
            if STYLE == "fire":                           # torches
                for x in (middle.left + 18, middle.right - 18):
                    self._emit(x, middle.top + 4, 26, 40 * dt, scale=0.9,
                               spread=0.15)
        for side in (-1, 1):                              # arrows
            ax = w // 2 + side * (CARD_W // 2 + 36)
            ax += int(side * 4 * math.sin(ticks / 200))
            points = [(ax + side * 14, cy), (ax - side * 8, cy - 18),
                      (ax - side * 8, cy + 18)]
            pygame.draw.polygon(self.screen, ACCENT, points)
            hits.append((side, pygame.Rect(ax - 20, cy - 26, 40, 52)))
        pip_y = 100 + CARD_H + 26
        step = 22
        x0 = w // 2 - (n - 1) * step // 2
        for i in range(n):
            center = (x0 + i * step, pip_y)
            if i == sel:
                pygame.draw.circle(self.screen, ACCENT, center, 7)
            else:
                pygame.draw.circle(self.screen, GRID_MAJOR, center, 5)
            hits.append((i - sel, pygame.Rect(center[0] - 10, pip_y - 10,
                                              20, 20)))
        if STYLE != "blocks":
            self._flames(dt)
        self.text("GAUCHE/DROITE : choisir     ENTRÉE ou clic : lancer"
                  "     T : thème     F11 : plein écran     ÉCHAP : quitter",
                  self.font_small, TEXT, (w // 2, h - 26), center=True)
        self._flip()
        return hits

    def _card_surface(self, entry, index, count):
        """One card of the carousel (computed once per style)."""
        key = ("card", index, count, STYLE)
        if key in self.sprites:
            return self.sprites[key]
        surf = pygame.Surface((CARD_W, CARD_H), pygame.SRCALPHA)
        box = surf.get_rect()
        pygame.draw.rect(surf, PANEL, box, border_radius=18)
        pygame.draw.rect(surf, GRID_MAJOR, box, 2, border_radius=18)
        if STYLE == "fire":
            pygame.draw.rect(surf, ACCENT, (28, 0, CARD_W - 56, 3))
        elif STYLE == "neon":
            self._neon_rect(box.inflate(-8, -8), ACCENT, dest=surf)

        def put(txt, font, color, pos, right=False):
            img = font.render(txt, True, color)
            r = img.get_rect(topright=pos) if right else img.get_rect(
                topleft=pos)
            surf.blit(img, r)

        put((entry["section"] or "Menu").upper(), self.font_small, ACCENT,
            (22, 18))
        put("%02d / %02d" % (index + 1, count), self.font_small, MUTED,
            (CARD_W - 22, 18), right=True)
        put(entry["title"], self.font_title, TEXT, (22, 42))
        art = pygame.Rect(22, 92, CARD_W - 44, 150)
        pygame.draw.rect(surf, CELL, art, border_radius=10)
        self._artwork(surf, art, entry, index)
        pygame.draw.rect(surf, GRID_MAJOR, art, 1, border_radius=10)
        y = 256
        for line in wrap(entry["text"], self.font_card, CARD_W - 44)[:4]:
            put(line, self.font_card, MUTED, (22, y))
            y += 21
        if entry["grid"]:
            y += 8
            put("CASE DE LA GRILLE", self.font_tiny, ACCENT, (22, y))
            y += 14
            for line in wrap(entry["grid"], self.font_card, CARD_W - 44)[:2]:
                put(line, self.font_card, TEXT, (22, y))
                y += 21
        if entry["command"]:
            y += 8
            lines = wrap(entry["command"], self.font_mono, CARD_W - 68)[:2]
            cmd = pygame.Rect(22, y, CARD_W - 44, 16 * len(lines) + 14)
            pygame.draw.rect(surf, BG, cmd, border_radius=8)
            for i, line in enumerate(lines):
                color = {"fire": (253, 186, 116), "neon": ACCENT}.get(
                    STYLE, APPLE_GREEN)
                put(line, self.font_mono, color, (34, y + 7 + 16 * i))
        self.sprites[key] = surf
        return surf

    def _artwork(self, surf, art, entry, index):
        """Small illustration of a card, like the cover of an arcade game."""
        kind = entry["kind"]
        rng = random.Random(index)
        if kind == "game":
            size = entry.get("options", {}).get("size", 10)
            rows = {8: 4, 15: 8}.get(size, 6)
            self._mini_board(surf, art.inflate(-16, -16), rows, rng)
        elif kind == "wall":
            for j in range(8):
                cell = pygame.Rect(0, 0, (art.w - 50) // 4, (art.h - 30) // 2)
                cell.topleft = (art.x + 10 + (j % 4) * (cell.w + 10),
                                art.y + 10 + (j // 4) * (cell.h + 10))
                self._mini_board(surf, cell, 4, rng, pickups=False)
        elif kind == "bench":
            values = (3.0, 3.0, 3.5, 4.8, 23.7, 48.7)
            bw = (art.w - 40) // len(values)
            for j, v in enumerate(values):
                bh = int((art.h - 30) * v / 48.7) + 4
                color = lerp(SNAKE_TAIL, SNAKE_HEAD, j / (len(values) - 1))
                pygame.draw.rect(surf, color, (art.x + 20 + j * bw + 4,
                                               art.bottom - 15 - bh,
                                               bw - 8, bh), border_radius=4)
        elif kind == "config":
            for j, pos in enumerate((0.3, 0.7, 0.5)):
                ly = art.y + 38 + j * 38
                pygame.draw.line(surf, GRID_MAJOR, (art.x + 40, ly),
                                 (art.right - 40, ly), 4)
                kx = int(art.x + 40 + (art.w - 80) * pos)
                pygame.draw.line(surf, ACCENT, (art.x + 40, ly), (kx, ly), 4)
                pygame.draw.circle(surf, SNAKE_HEAD, (kx, ly), 10)
        elif kind == "human":                          # a game controller
            cx, cy = art.center
            body = lerp(CARD, TEXT, 0.25)
            pygame.draw.rect(surf, body, (cx - 85, cy - 32, 170, 64),
                             border_radius=30)
            pygame.draw.circle(surf, body, (cx - 62, cy + 28), 28)
            pygame.draw.circle(surf, body, (cx + 62, cy + 28), 28)
            pad = lerp(BG, CARD, 0.5)
            pygame.draw.rect(surf, pad, (cx - 78, cy - 7, 44, 14),
                             border_radius=3)
            pygame.draw.rect(surf, pad, (cx - 63, cy - 22, 14, 44),
                             border_radius=3)
            pygame.draw.circle(surf, APPLE_GREEN, (cx + 46, cy - 10), 11)
            pygame.draw.circle(surf, APPLE_RED, (cx + 68, cy + 10), 11)
            pygame.draw.circle(surf, ACCENT, (cx + 24, cy + 12), 6)
            pygame.draw.circle(surf, ACCENT, (cx - 4, cy + 12), 6)
        else:                                          # quit: power symbol
            cx, cy = art.center
            pygame.draw.arc(surf, APPLE_RED, (cx - 40, cy - 40, 80, 80),
                            math.radians(-235), math.radians(55), 8)
            pygame.draw.line(surf, APPLE_RED, (cx, cy - 50), (cx, cy - 6), 8)

    def _mini_board(self, surf, area, rows, rng, pickups=True):
        """A tiny board with a snake, drawn in the current style."""
        c = max(4, area.h // rows)
        cols = max(3, area.w // c)
        ox = area.x + (area.w - cols * c) // 2
        oy = area.y + (area.h - rows * c) // 2
        for y in range(rows):
            for x in range(cols):
                color = CELL if (x + y) % 2 else GRID
                pygame.draw.rect(surf, color, (ox + x * c, oy + y * c, c, c))
        x, y = rng.randrange(cols), rng.randrange(rows)
        path = [(x, y)]
        for _ in range(min(12, rows * cols // 2)):
            moves = [(x + dx, y + dy)
                     for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))
                     if 0 <= x + dx < cols and 0 <= y + dy < rows
                     and (x + dx, y + dy) not in path]
            if not moves:
                break
            x, y = rng.choice(moves)
            path.append((x, y))
        pts = [(ox + px * c + c // 2, oy + py * c + c // 2) for px, py in path]
        width = max(3, int(c * 0.7))
        for j in range(len(pts) - 1):
            color = lerp(SNAKE_TAIL, SNAKE_BODY, j / max(1, len(pts) - 1))
            pygame.draw.line(surf, color, pts[j], pts[j + 1], width)
            pygame.draw.circle(surf, color, pts[j], width // 2)
        pygame.draw.circle(surf, SNAKE_HEAD, pts[-1], int(width * 0.62))
        if not pickups:
            return
        free = [(px, py) for px in range(cols) for py in range(rows)
                if (px, py) not in path]
        for kind, (px, py) in zip(("green", "red"), rng.sample(free, 2)):
            fx, fy = ox + px * c + c // 2, oy + py * c + c // 2
            if STYLE == "fire":
                self._draw_flame(fx, fy, c * 0.75, c * 0.46,
                                 PICKUP_LAYERS[kind], 0,
                                 (35, 4, 12) if kind == "red" else None,
                                 dest=surf)
            elif STYLE == "neon":
                self._token_shape(surf, fx, fy, c, kind)
            else:
                color = APPLE_GREEN if kind == "green" else APPLE_RED
                pygame.draw.circle(surf, color, (fx, fy), int(c * 0.34))

    def _menu_background(self, w, h):
        """Dark sky that turns to a red glow near the bottom (cached)."""
        key = ("menu_bg", w, h, BG)
        if key not in self.sprites:
            bg = pygame.Surface((w, h))
            bg.fill(BG)
            for y in range(h // 3, h):
                t = max(0.0, (y - h / 3) / (h * 2 / 3)) ** 2.2
                pygame.draw.line(bg, lerp(BG, (80, 20, 6), t), (0, y),
                                 (w, y))
            self.sprites[key] = bg
        return self.sprites[key]

    def _neon_background(self, w, h, t):
        """Arcade night: violet sky and a neon grid floor that scrolls."""
        horizon = int(h * 0.6)
        key = ("neon_bg", w, h)
        if key not in self.sprites:
            bg = pygame.Surface((w, h))
            bg.fill(BG)
            for y in range(horizon):
                k = (y / horizon) ** 3
                pygame.draw.line(bg, lerp(BG, (70, 12, 90), k), (0, y),
                                 (w, y))
            self.sprites[key] = bg
        self.screen.blit(self.sprites[key], (0, 0))
        for k in range(-14, 15):                    # lines to the horizon
            pygame.draw.line(self.screen, (90, 24, 120),
                             (w // 2 + k * 16, horizon),
                             (w // 2 + k * 120, h))
        phase = (t * 0.4) % 1
        for j in range(12):                         # lines coming closer
            z = (j + phase) / 12
            y = int(horizon + (h - horizon) * z ** 2.2)
            pygame.draw.line(self.screen, lerp((50, 12, 70), ACCENT2, z),
                             (0, y), (w, y))
        pygame.draw.line(self.screen, ACCENT2, (0, horizon), (w, horizon), 2)

    def _glow_title(self, text, pos, glow_color, text_color):
        """Glowing title: blurred colored glow + light text."""
        pad = 28
        key = ("title", text, glow_color)
        if key not in self.sprites:
            base = self.font_big.render(text, True, glow_color)
            glow = pygame.Surface((base.get_width() + 2 * pad,
                                   base.get_height() + 2 * pad))
            glow.blit(base, (pad, pad))
            small = pygame.transform.smoothscale(
                glow, (glow.get_width() // 6, glow.get_height() // 6))
            self.sprites[key] = pygame.transform.smoothscale(
                small, glow.get_size())
        glow = self.sprites[key]
        for _ in range(2):
            self.screen.blit(glow, (pos[0] - pad, pos[1] - pad),
                             special_flags=pygame.BLEND_ADD)
        self.text(text, self.font_big, text_color, pos)

    # ------------------------------------------------- models benchmark
    def bench_progress(self, rows, current, done, total):
        """Screen shown while the models are being tested."""
        self._draw_bench(rows, "Test en cours : %s" % current, done / total)
        self._events()          # ESC -> Back, window closed -> Quit

    def bench_results(self, rows):
        while True:
            self._draw_bench(rows, None, 1.0)
            try:
                keys = self._events()
            except Back:
                return
            if self.clicks or any(k in (pygame.K_RETURN, pygame.K_KP_ENTER,
                                        pygame.K_SPACE) for k in keys):
                return
            self.clock.tick(30)

    def _draw_bench(self, rows, status, progress):
        self.screen.fill(BG)
        w, h = self.screen.get_size()
        self.text("Progression des modèles", self.font_big, TEXT,
                  (w // 2, 56), center=True)
        sub = status or ("Chaque modèle a joué %d sessions sans apprendre, "
                         "plateau 10x10" % (rows[0]["games"] if rows else 0))
        self.text(sub, self.font, MUTED, (w // 2, 106), center=True)
        bar = pygame.Rect(MARGIN, 130, w - 2 * MARGIN, 8)
        pygame.draw.rect(self.screen, CARD, bar, border_radius=4)
        pygame.draw.rect(self.screen, ACCENT,
                         (bar.x, bar.y, int(bar.w * progress), bar.h),
                         border_radius=4)
        panel = pygame.Rect(MARGIN, 160, w - 2 * MARGIN, h - 160 - 60)
        pygame.draw.rect(self.screen, PANEL, panel, border_radius=16)
        heads = [("Modèle", 0), ("Sessions", 190), ("Longueur moyenne", 300),
                 ("Max", -250), (">= 10", -170), (">= 35", -90)]
        y = panel.y + 18
        for label, dx in heads:
            hx = panel.x + 22 + dx if dx >= 0 else panel.right + dx
            self.text(label.upper(), self.font_small, ACCENT, (hx, y))
        y += 34
        top = max([r["mean"] for r in rows] + [10])
        chart_x, chart_w = panel.x + 322, panel.w - 322 - 340
        row_h = min(56, (panel.bottom - y - 10) // max(1, len(rows)))
        for r in rows:
            self.text(r["name"], self.font, TEXT, (panel.x + 22, y + 8))
            self.text(str(r["trained"]), self.font, MUTED,
                      (panel.x + 212, y + 8))
            track = pygame.Rect(chart_x, y + 6, chart_w, 22)
            pygame.draw.rect(self.screen, CARD, track, border_radius=5)
            fill = int(chart_w * r["mean"] / top)
            color = APPLE_GREEN if r["mean"] >= 10 else SNAKE_BODY
            pygame.draw.rect(self.screen, color,
                             (track.x, track.y, max(2, fill), track.h),
                             border_radius=5)
            ten = track.x + int(chart_w * 10 / top)
            pygame.draw.line(self.screen, WARN, (ten, track.y - 3),
                             (ten, track.bottom + 3), 2)
            self.text("%.1f" % r["mean"], self.font, TEXT,
                      (track.right + 10, y + 8))
            for value, dx in ((str(r["max"]), -250),
                              ("%d%%" % r["ge10"], -170),
                              ("%d%%" % r["ge35"], -90)):
                self.text(value, self.font, TEXT, (panel.right + dx, y + 8))
            y += row_h
        hint = ("ÉCHAP : annuler" if status else
                "ENTRÉE / ÉCHAP : retour au menu        trait jaune = "
                "longueur 10 demandée par la grille")
        self.text(hint, self.font_small, MUTED, (w // 2, h - 30),
                  center=True)
        self._flip()

    # ------------------------------------------------------- wall of games
    def ticks(self):
        return pygame.time.get_ticks()

    def wall_speed(self):
        """(moves per game for this frame, slow mode?) and frame timing."""
        steps, fps = WALL_SPEEDS[self.wall_i]
        self.clock.tick(fps)
        return steps, steps * fps <= 30

    def draw_wall(self, boards, stats):
        """25 small boards like security cameras + statistics panel."""
        for key in self._events():
            if key in (pygame.K_PLUS, pygame.K_KP_PLUS, pygame.K_EQUALS,
                       pygame.K_UP, pygame.K_RIGHT):
                self.wall_i = min(len(WALL_SPEEDS) - 1, self.wall_i + 1)
            elif key in (pygame.K_MINUS, pygame.K_KP_MINUS, pygame.K_DOWN,
                         pygame.K_LEFT):
                self.wall_i = max(0, self.wall_i - 1)
        self.screen.fill(BG)
        w, h = self.screen.get_size()
        now = pygame.time.get_ticks()
        # header
        title = ("Entraînement en direct" if stats["learn"]
                 else "Mur : sans apprentissage")
        self.text(title, self.font_title, TEXT, (MARGIN, 22))
        if (now // 600) % 2:
            pygame.draw.circle(self.screen, APPLE_RED, (w - 360, 38), 7)
        self.text("REC", self.font_small, APPLE_RED, (w - 346, 31))
        self.text("%d parties en parallèle, une seule Q-table"
                  % len(boards), self.font_small, MUTED, (MARGIN, 58))
        # the wall of cameras
        cols = int(len(boards) ** 0.5 + 0.999)
        gap = 8
        area = pygame.Rect(MARGIN, 84, h - 84 - 20, h - 84 - 20)
        tile = (area.w - gap * (cols - 1)) // cols
        for i, board in enumerate(boards):
            x = area.x + (i % cols) * (tile + gap)
            y = area.y + (i // cols) * (tile + gap)
            self._camera(board, pygame.Rect(x, y, tile, tile), i + 1)
        # statistics panel
        px = area.right + 24
        panel = pygame.Rect(px, 84, w - px - MARGIN, h - 84 - 20)
        pygame.draw.rect(self.screen, PANEL, panel, border_radius=14)
        x, y = panel.x + 16, panel.y + 16
        last = stats["lengths"][-100:]
        steps, fps = WALL_SPEEDS[self.wall_i]
        rows = [
            ("Modèle", stats["model"].split("/")[-1]),
            ("Sessions terminées", "%d" % stats["sessions"]),
            ("Epsilon", "%.3f" % stats.get("epsilon", 0)
             if stats["learn"] else "-"),
            ("États dans la Q-table", "%d" % stats.get("states", 0)),
            ("Longueur moy. (100 dern.)",
             "%.1f" % (sum(last) / len(last)) if last else "-"),
            ("Meilleure longueur", "%d" % stats["best"]),
            ("Vitesse / partie", "%d coups/s" % (steps * fps)),
        ]
        for label, value in rows:
            self.text(label, self.font_small, MUTED, (x, y))
            self.text(value, self.font, TEXT, (panel.right - 16, y - 3),
                      right=True)
            y += 27
        y += 8
        self.text("Longueur moyenne par 100 sessions", self.font_small,
                  MUTED, (x, y))
        chart = pygame.Rect(x, y + 22, panel.w - 32, panel.bottom - y - 92)
        self._wall_chart(chart, stats["curve"])
        hy = panel.bottom - 50
        self.text("+/- : vitesse   T : thème   ÉCHAP : menu",
                  self.font_small, MUTED, (x, hy))
        self.text("trait jaune = longueur 10", self.font_small, MUTED,
                  (x, hy + 20))
        self._flip()

    def _camera(self, board, rect, number):
        """One small board, drawn like a security camera screen."""
        pygame.draw.rect(self.screen, CELL, rect, border_radius=6)
        c = rect.w / board.size
        for (ax, ay) in board.green:
            pygame.draw.circle(self.screen, APPLE_GREEN,
                               (int(rect.x + (ax + 0.5) * c),
                                int(rect.y + (ay + 0.5) * c)),
                               max(2, int(c * 0.38)))
        for (ax, ay) in board.red:
            pygame.draw.circle(self.screen, APPLE_RED,
                               (int(rect.x + (ax + 0.5) * c),
                                int(rect.y + (ay + 0.5) * c)),
                               max(2, int(c * 0.38)))
        for i, (sx, sy) in enumerate(board.snake):
            color = SNAKE_HEAD if i == 0 else SNAKE_BODY
            if board.done and i == 0:
                color = APPLE_RED
            pygame.draw.rect(self.screen, color,
                             (int(rect.x + sx * c) + 1, int(rect.y + sy * c)
                              + 1, max(2, int(c) - 1), max(2, int(c) - 1)),
                             border_radius=2)
        label = "CAM %02d   L %d" % (number, board.length)
        lw, lh = self.font_tiny.size(label)
        pygame.draw.rect(self.screen, BG, (rect.x + 3, rect.y + 3,
                                           lw + 8, lh + 4), border_radius=4)
        self.text(label, self.font_tiny, MUTED, (rect.x + 7, rect.y + 5))
        if board.done:
            shade = pygame.Surface(rect.size, pygame.SRCALPHA)
            shade.fill((120, 20, 30, 110))
            self.screen.blit(shade, rect.topleft)
            pygame.draw.rect(self.screen, APPLE_RED, rect, 2,
                             border_radius=6)
            self.text("GAME OVER", self.font_small, TEXT, rect.center,
                      center=True)
        else:
            pygame.draw.rect(self.screen, GRID, rect, 1, border_radius=6)

    def _wall_chart(self, rect, curve):
        pygame.draw.rect(self.screen, BG, rect, border_radius=8)
        if len(curve) < 2:
            self.text("en attente de 200 sessions...", self.font_small,
                      MUTED, rect.center, center=True)
            return
        top = max(max(curve), 12)
        area = rect.inflate(-16, -16)
        ten = area.bottom - int(area.h * 10 / top)
        pygame.draw.line(self.screen, WARN, (area.x, ten), (area.right, ten))
        points = [(area.x + int(area.w * i / (len(curve) - 1)),
                   area.bottom - int(area.h * v / top))
                  for i, v in enumerate(curve)]
        pygame.draw.lines(self.screen, ACCENT, False, points, 2)
        self.text("%.1f" % curve[-1], self.font_small, TEXT,
                  (area.right, points[-1][1] - 18), right=True)

    # ------------------------------------------------------------ message
    def message(self, title, text):
        """Simple screen with a message (errors). Any key to continue."""
        while True:
            self.screen.fill(BG)
            w, h = self.screen.get_size()
            self.text(title, self.font_title, APPLE_RED, (w // 2, h // 2 - 60),
                      center=True)
            for i, line in enumerate(wrap(text, self.font, w - 120)):
                self.text(line, self.font, TEXT, (w // 2, h // 2 + 30 * i),
                          center=True)
            self.text("ENTRÉE : retour au menu", self.font_small, MUTED,
                      (w // 2, h - 30), center=True)
            self._flip()
            try:
                keys = self._events()
            except Back:
                return
            if keys or self.clicks:
                return
            self.clock.tick(30)

    def close(self):
        pygame.quit()


def list_models(folder="models"):
    try:
        names = sorted(f for f in os.listdir(folder)
                       if f.endswith((".txt", ".json")))
    except OSError:
        return []
    return [os.path.join(folder, f) for f in names]


def model_summary(path):
    """Small description of a model file for the lobby."""
    if not path or not os.path.isfile(path):
        return ""
    try:
        with open(path) as f:
            data = json.load(f)
        return "%s : %d sessions d'entraînement, %d états dans la Q-table" % (
            os.path.basename(path), data.get("sessions", 0),
            len(data.get("q_table", {})))
    except (OSError, ValueError, AttributeError):
        return "%s : fichier de modèle illisible" % os.path.basename(path)


def make_icon():
    """Window / taskbar icon: a burning snake coiled around a game
    controller (back of the coil behind it, front of the coil in front)."""
    size = 128
    icon = pygame.Surface((size, size), pygame.SRCALPHA)
    pygame.draw.rect(icon, (26, 16, 32), (4, 4, 120, 120), border_radius=26)
    cx, cy, rx, ry = 64, 86, 50, 24
    angles = [60 + k * 10 for k in range(29)]          # 60 -> 340 degrees
    coil = [(cx + rx * math.cos(math.radians(a)),
             cy + ry * math.sin(math.radians(a))) for a in angles]
    path = coil + [(112, 56), (101, 38)]               # neck and head
    colors = [lerp((140, 22, 12), (255, 200, 90), i / (len(path) - 1))
              for i in range(len(path))]

    def body(part):
        for i in range(len(path) - 1):
            if part(i):
                pygame.draw.line(icon, colors[i], path[i], path[i + 1], 13)
                pygame.draw.circle(icon, colors[i],
                                   (int(path[i][0]), int(path[i][1])), 6)

    def behind(i):                                     # top of the coil
        return i < len(angles) and 180 <= angles[i] % 360 < 360

    body(behind)
    pad = (62, 66, 88)                                 # game controller
    pygame.draw.rect(icon, pad, (30, 70, 68, 28), border_radius=14)
    pygame.draw.circle(icon, pad, (38, 96), 12)
    pygame.draw.circle(icon, pad, (90, 96), 12)
    pygame.draw.rect(icon, (24, 26, 36), (36, 80, 16, 6), border_radius=2)
    pygame.draw.rect(icon, (24, 26, 36), (41, 75, 6, 16), border_radius=2)
    pygame.draw.circle(icon, (74, 222, 128), (80, 79), 5)
    pygame.draw.circle(icon, (239, 68, 68), (89, 88), 5)
    body(lambda i: not behind(i))                      # front of the coil
    flame = ((180, 50, 10), (251, 146, 40), (255, 236, 170))
    for fx, fy, fh in ((46, 52, 18), (72, 50, 20), (100, 17, 30)):
        for scale, color in zip((1.0, 0.66, 0.36), flame):
            pts = Gui._flame_points(fx, fy + fh * (1 - scale) * 0.3,
                                    fh * scale, fh * 0.62 * scale, 0)
            pygame.draw.polygon(icon, color, pts)
    pygame.draw.circle(icon, (255, 236, 170), (101, 38), 12)
    pygame.draw.circle(icon, (30, 10, 5), (96, 37), 3)
    pygame.draw.circle(icon, (30, 10, 5), (106, 37), 3)
    return pygame.transform.smoothscale(icon, (64, 64))
