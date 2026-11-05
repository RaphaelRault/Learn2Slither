"""Graphical interface (pygame): lobby, board view and results screen.

This module only DRAWS things and reads the keyboard. It never takes a
decision for the snake.
"""

import os

os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")
import pygame  # noqa: E402

# ---------------------------------------------------------------- colors
BG = (24, 26, 36)
PANEL = (34, 37, 51)
CARD = (44, 48, 66)
GRID = (52, 56, 76)
CELL = (38, 41, 56)
TEXT = (229, 231, 235)
MUTED = (148, 155, 175)
ACCENT = (96, 165, 250)
SNAKE_HEAD = (37, 99, 235)
SNAKE_BODY = (59, 130, 246)
SNAKE_TAIL = (147, 197, 253)
APPLE_GREEN = (34, 197, 94)
APPLE_RED = (239, 68, 68)
LEAF = (21, 128, 61)
WARN = (251, 191, 36)

SPEEDS = (1, 2, 4, 8, 15, 30, 60, 120, 0)   # moves per second, 0 = max
PANEL_W = 320
MARGIN = 24
MIN_H = 700


EVENTS = {
    "hit_wall": "hit a wall",
    "hit_self": "hit its own body",
    "length_0": "length dropped to 0",
    "starved": "no apple for too long",
}


def speed_label(speed):
    return "max" if speed == 0 else "%d moves/s" % speed


def nearest_speed_index(speed):
    if speed == 0:
        return len(SPEEDS) - 1
    best = min(range(len(SPEEDS) - 1), key=lambda i: abs(SPEEDS[i] - speed))
    return best


class Quit(Exception):
    """Raised when the user closes the window or presses ESC."""


class Gui:
    def __init__(self, board_size, speed=8, step_by_step=False):
        pygame.init()
        pygame.display.set_caption("Learn2Slither")
        self.font_big = pygame.font.Font(None, 84)
        self.font_title = pygame.font.Font(None, 44)
        self.font = pygame.font.Font(None, 28)
        self.font_small = pygame.font.Font(None, 22)
        self.font_mono = pygame.font.SysFont("monospace", 15, bold=True)
        self.clock = pygame.time.Clock()
        self.speed_i = nearest_speed_index(speed)
        self.step_by_step = step_by_step
        self.paused = False
        self.screen = None
        self.resize(board_size)

    # ------------------------------------------------------------- helpers
    @property
    def speed(self):
        return SPEEDS[self.speed_i]

    def resize(self, board_size):
        self.board_size = board_size
        self.cell = max(16, min(56, 600 // board_size))
        self.board_px = self.cell * board_size
        width = self.board_px + 2 * MARGIN + PANEL_W
        height = max(MIN_H, self.board_px + 2 * MARGIN)
        if self.screen is None or self.screen.get_size() != (width, height):
            self.screen = pygame.display.set_mode((width, height))
        self.board_rect = pygame.Rect(MARGIN, (height - self.board_px) // 2,
                                      self.board_px, self.board_px)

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
        """Common events. Returns the list of key codes pressed."""
        keys = []
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                raise Quit()
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    raise Quit()
                keys.append(event.key)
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
        x0 = self.board_rect.right + MARGIN
        w = PANEL_W - MARGIN
        h = self.screen.get_height()
        pygame.draw.rect(self.screen, PANEL, (x0, 16, w, h - 32),
                         border_radius=14)
        x = x0 + 18
        y = 30
        self.text("Learn2Slither", self.font_title, ACCENT, (x, y))
        y += 44
        mode = "LEARNING" if info["learn"] else "NO LEARNING"
        self.text(mode, self.font_small,
                  APPLE_GREEN if info["learn"] else WARN, (x, y))
        y += 28
        rows = [
            ("Session", "%d / %d" % (info["session"], info["sessions"])),
            ("Length", info["length"]),
            ("Max length (session)", info["max_length"]),
            ("Best length (all)", info["best_length"]),
            ("Duration", info["duration"]),
            ("Last action", info["action"] or "-"),
            ("Epsilon", "%.3f" % info["epsilon"] if info["learn"] else "-"),
            ("Speed", speed_label(self.speed)),
        ]
        for label, value in rows:
            self.text(label, self.font_small, MUTED, (x, y))
            self.text(value, self.font, TEXT, (x0 + w - 18, y - 3),
                      right=True)
            y += 28
        y += 6
        self.text("Snake vision", self.font_small, MUTED, (x, y))
        y += 22
        y = self._draw_vision(info.get("vision_text", ""), x, y)
        y = max(y + 10, h - 150)
        state = "STEP-BY-STEP" if self.step_by_step else (
            "PAUSED" if self.paused else "RUNNING")
        self.text(state, self.font, WARN if state != "RUNNING" else ACCENT,
                  (x, y))
        y += 30
        for line in ("SPACE: next step    S: step mode",
                     "P: pause    +/-: speed",
                     "ESC: quit"):
            self.text(line, self.font_small, MUTED, (x, y))
            y += 20

    def _draw_vision(self, vision_text, x, y):
        lines = vision_text.split("\n") if vision_text else []
        size = 15 if len(lines) <= 14 else 10
        step = size + 1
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
                          "%s  -  length %d (max %d)" % (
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
            self.clock.tick(120)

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
            self.clock.tick(30)

    # -------------------------------------------------------------- lobby
    def lobby(self, options):
        """Configuration screen. `options` is a dict, returned modified."""
        models = ["(new model)"] + list_models()
        if options["load"] and options["load"] not in models:
            models.append(options["load"])
        model_i = models.index(options["load"]) if options["load"] else 0
        sessions_list = [1, 5, 10, 20, 50, 100, 1000, 10000]
        if options["sessions"] not in sessions_list:
            sessions_list = sorted(sessions_list + [options["sessions"]])
        save_list = ["no"] + ([options["save"]] if options["save"] else [])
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
                "learn": "ON" if options["learn"] else "OFF (-dontlearn)",
                "step": "ON" if self.step_by_step else "OFF",
                "save": save_list[save_i],
                "start": "",
            }
            labels = {
                "model": "Model", "sessions": "Sessions",
                "size": "Board size", "speed": "Speed",
                "learn": "Learning", "step": "Step-by-step",
                "save": "Save model to", "start": "START",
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
        self.text("a snake that learns by reinforcement (Q-learning)",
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
                self.text("START  (ENTER)", self.font_title, color,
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
        self.text("UP/DOWN: choose    LEFT/RIGHT: change    "
                  "ENTER: start    ESC: quit",
                  self.font_small, MUTED, (w // 2, h - 28), center=True)
        pygame.display.flip()

    def _title_snake(self, cx, cy):
        c = 22
        cells = [(-3, 0), (-2, 0), (-1, 0), (0, 0), (1, 0), (1, -1)]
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
        """Final screen with statistics. Returns 'lobby' or raises Quit."""
        while True:
            self._draw_results(results, options)
            for key in self._events():
                if key in (pygame.K_RETURN, pygame.K_KP_ENTER,
                           pygame.K_SPACE, pygame.K_l):
                    return "lobby"
            self.clock.tick(30)

    def _draw_results(self, results, options):
        self.screen.fill(BG)
        w, h = self.screen.get_size()
        self.text("Results", self.font_big, TEXT, (w // 2, 60), center=True)
        lengths = [r["max_length"] for r in results] or [0]
        n = len(results)
        tiles = [
            ("Sessions", str(n)),
            ("Best length", str(max(lengths))),
            ("Mean length", "%.1f" % (sum(lengths) / max(1, n))),
            ("Max duration", str(max([r["duration"] for r in results] or
                                     [0]))),
            ("Length >= 10", "%d%%" % (100 * sum(x >= 10 for x in lengths)
                                       // max(1, n))),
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
        mode = "learning" if options["learn"] else "no learning"
        model = options["load"] or "new model"
        self.text("%s  |  %s  |  board %dx%d" % (model, mode, options["size"],
                                                 options["size"]),
                  self.font_small, MUTED, (w // 2, h - 52), center=True)
        self.text("ENTER: back to lobby    ESC: quit", self.font_small,
                  TEXT, (w // 2, h - 28), center=True)
        pygame.display.flip()

    def _chart(self, rect, values):
        pygame.draw.rect(self.screen, PANEL, rect, border_radius=12)
        self.text("Max length per session", self.font_small, MUTED,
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
    import json
    if not path or not os.path.isfile(path):
        return ""
    try:
        with open(path) as f:
            data = json.load(f)
        return "%s: trained %d sessions, %d states in the Q-table" % (
            os.path.basename(path), data.get("sessions", 0),
            len(data.get("q_table", {})))
    except (OSError, ValueError, AttributeError):
        return "%s: unreadable model file" % os.path.basename(path)
