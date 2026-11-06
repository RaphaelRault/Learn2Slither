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
# Two art directions, switched with the T key. The module-level names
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
        "WARN": (250, 204, 21),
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
        "WARN": (251, 191, 36),
    },
}
THEME_NAMES = ("feu", "classique")
# colors of a flame particle as it cools down: yellow, orange, red, ember
FLAME_COLORS = ((255, 226, 140), (255, 150, 40), (225, 70, 18), (120, 26, 8))
PALETTES = {
    "flame": FLAME_COLORS,
    "green": ((210, 255, 220), (110, 231, 160), (34, 170, 90), (14, 70, 40)),
    "red": ((255, 190, 170), (235, 80, 70), (160, 24, 24), (70, 8, 8)),
}

STYLE = "fire"
BG = PANEL = CARD = GRID = GRID_MAJOR = CELL = (0, 0, 0)
TEXT = MUTED = ACCENT = WARN = (0, 0, 0)
SNAKE_HEAD = SNAKE_BODY = SNAKE_TAIL = (0, 0, 0)
APPLE_GREEN = APPLE_RED = LEAF = (0, 0, 0)


def apply_theme(name):
    """Use the colors of a theme for every screen."""
    globals().update(THEMES[name])


apply_theme("feu")

SPEEDS = (1, 2, 4, 8, 15, 30, 60, 120, 0)   # moves per second, 0 = max
# wall of games: (moves per game for each frame, frames per second)
WALL_SPEEDS = ((1, 2), (1, 5), (1, 10), (1, 30), (2, 30), (5, 30),
               (20, 30), (100, 30))
MARGIN = 24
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
        self.wall_i = 3           # speed of the wall of games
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
        self.screen = pygame.display.set_mode((WIN_W, WIN_H))
        self.resize(board_size)

    def toggle_theme(self):
        """T key: switch between the art directions."""
        i = THEME_NAMES.index(self.theme)
        self.theme = THEME_NAMES[(i + 1) % len(THEME_NAMES)]
        apply_theme(self.theme)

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
                keys.append(event.key)
            elif event.type == pygame.MOUSEMOTION:
                self.mouse = event.pos
            elif (event.type == pygame.MOUSEBUTTONDOWN
                  and event.button == 1):
                self.mouse = event.pos
                self.clicks.append(event.pos)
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
            self._fire_apple(x, y, "green", dt)
        for (x, y) in board.red:
            self._fire_apple(x, y, "red", dt)
        self._emit(r.x + random.uniform(0, r.w), r.bottom - c * 0.2, c,
                   0.6 * dt, speed=0.5, scale=0.35)    # floating embers
        if board.snake:
            self._lava_snake(board, dead, dt)
        self._flames(dt)
        if board.snake:
            self._eyes(board)

    def _fire_apple(self, x, y, kind, dt):
        """An apple of the volcano world: shaded fruit with a shadow on the
        basalt, a slowly pulsing glow and its own particles (green sparkles
        for the bonus, dark red embers for the malus)."""
        r, c = self.board_rect, self.cell
        cx, cy = r.x + x * c + c // 2, r.y + y * c + c // 2
        t = pygame.time.get_ticks() / 1000
        pulse = 0.5 + 0.5 * math.sin(t * 2.6 + x * 1.7 + y * 2.3)
        stage = 1 if kind == "green" else 2
        glow = self._sprite(c * 0.75, stage, power=round(0.22 + 0.14 * pulse,
                                                         2), palette=kind)
        self.screen.blit(glow, (cx - glow.get_width() // 2,
                                cy - glow.get_height() // 2),
                         special_flags=pygame.BLEND_ADD)
        apple = self._apple_surface(kind, c)
        self.screen.blit(apple, (cx - c // 2, cy - c // 2))
        rate = (5 if kind == "green" else 3) * dt
        self._emit(cx, cy - c * 0.1, c, rate, speed=0.45, scale=0.35,
                   spread=0.25, palette=kind)

    def _apple_surface(self, kind, c):
        """The apple drawing for a cell size, computed once."""
        key = ("apple", kind, c)
        if key in self.sprites:
            return self.sprites[key]
        surf = pygame.Surface((c, c), pygame.SRCALPHA)
        rad = c * 0.30
        mx, my = c / 2, c / 2 + c * 0.04
        shadow = pygame.Rect(0, 0, int(rad * 2.1), max(2, int(rad * 0.55)))
        shadow.center = (int(mx), int(my + rad * 0.95))
        pygame.draw.ellipse(surf, (0, 0, 0, 110), shadow)
        if kind == "green":
            dark, light = (16, 92, 48), (134, 239, 172)
        else:
            dark, light = (92, 10, 16), (244, 88, 88)
        lobes = ((-0.36, 0.0, 0.80), (0.36, 0.0, 0.80), (0.0, 0.26, 0.78))

        def shape(scale, color, dx=0.0, dy=0.0):
            for (ox, oy, rr) in lobes:
                pygame.draw.circle(surf, color,
                                   (int(mx + (ox * scale + dx) * rad),
                                    int(my + (oy * scale + dy) * rad)),
                                   max(1, int(rr * rad * scale)))

        if kind == "red":                     # charred outline
            shape(1.12, (22, 4, 6))
        for k in range(14):                   # volume: lit from top-left
            shape(1 - k * 0.055, lerp(dark, light, (k / 13) ** 0.8),
                  -k * 0.022, -k * 0.022)
        shine = pygame.Rect(0, 0, max(2, int(rad * 0.42)),
                            max(2, int(rad * 0.28)))
        shine.center = (int(mx - rad * 0.36), int(my - rad * 0.34))
        pygame.draw.ellipse(surf, lerp(light, (255, 255, 255), 0.7), shine)
        top = (int(mx), int(my - rad * 0.62))
        tip = (int(mx + rad * 0.18), int(my - rad * 1.12))
        pygame.draw.line(surf, (70, 42, 26), top, tip, max(2, int(c / 22)))
        leaf_size = (max(4, int(rad * 0.9)), max(2, int(rad * 0.42)))
        leaf = pygame.Surface(leaf_size, pygame.SRCALPHA)
        pygame.draw.ellipse(leaf, (34, 160, 74), leaf.get_rect())
        leaf = pygame.transform.rotate(leaf, 25)
        surf.blit(leaf, (tip[0] - 1, tip[1] - leaf.get_height() // 2 - 1))
        self.sprites[key] = surf
        return surf

    def _frame_time(self):
        """Seconds since the previous frame (to animate the flames)."""
        now = pygame.time.get_ticks()
        dt = min(0.05, (now - self.last_tick) / 1000) if self.last_tick else 0
        self.last_tick = now
        return dt

    def _emit(self, x, y, c, amount, speed=1.0, scale=1.0, spread=0.3,
              palette="flame"):
        """Add flame particles at (x, y). `amount` can be fractional."""
        count = int(amount) + (random.random() < amount - int(amount))
        for _ in range(count):
            self.particles.append([
                x + random.uniform(-spread, spread) * c,
                y + random.uniform(-spread, spread) * c,
                random.uniform(-0.35, 0.35) * c,
                -random.uniform(0.5, 1.4) * c * speed,
                0.0, random.uniform(0.35, 0.7),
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
        if STYLE == "fire":
            pygame.draw.rect(self.screen, GRID_MAJOR, (x0, 16, w, h - 32), 1,
                             border_radius=14)
        x = x0 + 18
        y = 30
        self.text("Learn2Slither", self.font_title, ACCENT, (x, y))
        y += 44
        mode = "APPRENTISSAGE" if info["learn"] else "SANS APPRENTISSAGE"
        self.text(mode, self.font_small,
                  APPLE_GREEN if info["learn"] else WARN, (x, y))
        y += 28
        rows = [
            ("Session", "%d / %d" % (info["session"], info["sessions"])),
            ("Longueur", info["length"]),
            ("Longueur max (session)", info["max_length"]),
            ("Meilleure longueur", info["best_length"]),
            ("Durée", info["duration"]),
            ("Dernière action", info["action"] or "-"),
            ("Epsilon", "%.3f" % info["epsilon"] if info["learn"] else "-"),
            ("Vitesse", speed_label(self.speed)),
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
        self.text(state, self.font, WARN if state != "EN COURS" else ACCENT,
                  (x, y))
        y += 30
        for line in ("ESPACE : coup suivant   S : pas à pas",
                     "P : pause    +/- : vitesse    T : thème",
                     "ÉCHAP : retour au menu"):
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
                              info["length"], info["max_length"]))
        pygame.display.flip()

    def _overlay(self, title, subtitle):
        r = self.board_rect
        shade = pygame.Surface(r.size, pygame.SRCALPHA)
        shade.fill((10, 10, 20, 170))
        self.screen.blit(shade, r.topleft)
        self.text(title, self.font_big, TEXT, (r.centerx, r.centery - 20),
                  center=True)
        self.text(subtitle, self.font, MUTED, (r.centerx, r.centery + 30),
                  center=True)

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
            if STYLE == "fire":
                self.show(board, info)          # flames keep moving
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
        pygame.display.flip()

    def _title_snake(self, cx, cy):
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
            dt = self._frame_time()
            self._emit(pts[-1][0], pts[-1][1] - 6, c, 60 * dt)
            for (px, py) in pts[:-1]:
                self._emit(px, py - 4, c, 8 * dt, scale=0.8)
            self._flames(dt)
        else:
            for i, (x, y) in enumerate(cells):
                color = SNAKE_HEAD if i == len(cells) - 1 else SNAKE_BODY
                pygame.draw.rect(self.screen, color,
                                 (cx + x * c, cy + y * c, c - 3, c - 3),
                                 border_radius=6)
        pygame.draw.circle(self.screen, APPLE_GREEN,
                           (cx + 3 * c + c // 2, cy - c + c // 2), c // 2 - 2)
        pygame.draw.circle(self.screen, APPLE_RED,
                           (cx - 5 * c + c // 2, cy + c // 2), c // 2 - 2)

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
        pygame.display.flip()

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
        """Main menu listing the demos. Returns the chosen entry.

        ESC or closing the window in the menu quits the program.
        """
        self.resize(10)
        while True:
            rows = self._draw_menu(entries, sel)
            try:
                keys = self._events()
            except Back:
                raise Quit()
            for i, rect in enumerate(rows):
                if any(rect.collidepoint(c) for c in self.clicks):
                    return entries[i]
                if rect.collidepoint(self.mouse):
                    sel = i
            for key in keys:
                if key in (pygame.K_UP, pygame.K_w):
                    sel = (sel - 1) % len(entries)
                elif key in (pygame.K_DOWN, pygame.K_s, pygame.K_TAB):
                    sel = (sel + 1) % len(entries)
                elif key in (pygame.K_RETURN, pygame.K_KP_ENTER,
                             pygame.K_SPACE):
                    return entries[sel]
            self.clock.tick(30)

    def _draw_menu(self, entries, sel):
        self.screen.fill(BG)
        w, h = self.screen.get_size()
        self._title_snake(MARGIN + 540, 92)
        self.text("Learn2Slither", self.font_big, TEXT, (MARGIN, 66))
        self.text("Menu des démos et tests de correction", self.font, MUTED,
                  (MARGIN + 4, 126))
        # left column: the list of entries, grouped by section
        col_w = 380
        y = 156
        section = None
        rows = []
        for i, entry in enumerate(entries):
            if entry["section"] != section:
                section = entry["section"]
                if section:
                    y += 6
                    self.text(section.upper(), self.font_small, ACCENT,
                              (MARGIN + 12, y))
                    y += 20
                else:
                    y += 10
            row = pygame.Rect(MARGIN, y, col_w, 28)
            rows.append(row)
            if i == sel:
                pygame.draw.rect(self.screen, CARD, row, border_radius=9)
                pygame.draw.circle(self.screen, APPLE_GREEN,
                                   (row.x + 14, row.centery), 5)
            color = TEXT if i == sel else MUTED
            if entry["kind"] == "quit" and i != sel:
                color = APPLE_RED
            self.text(entry["title"], self.font, color,
                      (row.x + 28, row.y + 6))
            y += 30
        # right card: details of the selected entry
        entry = entries[sel]
        card = pygame.Rect(MARGIN + col_w + 24, 156,
                           w - (MARGIN + col_w + 24) - MARGIN, h - 156 - 64)
        pygame.draw.rect(self.screen, PANEL, card, border_radius=16)
        x, cy, cw = card.x + 22, card.y + 22, card.w - 44
        self.text(entry["title"], self.font_title, TEXT, (x, cy))
        cy += 52
        for line in wrap(entry["text"], self.font, cw):
            self.text(line, self.font, MUTED, (x, cy))
            cy += 26
        if entry["grid"]:
            cy += 18
            self.text("CASE DE LA GRILLE", self.font_small, ACCENT, (x, cy))
            cy += 22
            for line in wrap(entry["grid"], self.font, cw):
                self.text(line, self.font, TEXT, (x, cy))
                cy += 26
        if entry["command"]:
            cy += 18
            self.text("COMMANDE ÉQUIVALENTE", self.font_small, ACCENT,
                      (x, cy))
            cy += 24
            lines = wrap(entry["command"], self.font_mono, cw - 24)
            box = pygame.Rect(x, cy, cw, 18 * len(lines) + 20)
            pygame.draw.rect(self.screen, BG, box, border_radius=8)
            for i, line in enumerate(lines):
                self.text(line, self.font_mono, APPLE_GREEN,
                          (x + 12, cy + 10 + 18 * i))
        self.text("HAUT/BAS ou souris : choisir      ENTRÉE ou clic : lancer"
                  "      T : thème      ÉCHAP : quitter", self.font_small,
                  MUTED, (w // 2, h - 30), center=True)
        pygame.display.flip()
        return rows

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
        pygame.display.flip()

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
        pygame.display.flip()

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
            pygame.display.flip()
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
