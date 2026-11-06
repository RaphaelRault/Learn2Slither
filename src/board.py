"""Environment: the snake board and its rules.

The board knows everything about the game (positions of the snake, of the
apples, of the walls). It never talks directly to the agent: the
Interpreter turns what the board shows into a state and a reward.
"""

import random
from collections import deque

UP, LEFT, DOWN, RIGHT = "UP", "LEFT", "DOWN", "RIGHT"
ACTIONS = (UP, LEFT, DOWN, RIGHT)
MOVES = {UP: (0, -1), LEFT: (-1, 0), DOWN: (0, 1), RIGHT: (1, 0)}

WALL, HEAD, BODY, GREEN, RED, EMPTY = "W", "H", "S", "G", "R", "0"

# Events returned by Board.step(): what happened after a move
NOTHING = "nothing"
ATE_GREEN = "green_apple"
ATE_RED = "red_apple"
HIT_WALL = "hit_wall"
HIT_SELF = "hit_self"
NO_LENGTH = "length_0"
STARVED = "starved"
LOOP = "loop"
DEATHS = (HIT_WALL, HIT_SELF, NO_LENGTH, STARVED, LOOP)


class Board:
    """A size x size snake board with green and red apples."""

    def __init__(self, size=10, green_apples=2, red_apples=1,
                 start_length=3, starve_limit=0, seed=None, loop_rule=True):
        if size < 3:
            raise ValueError("board size must be at least 3")
        self.size = size
        self.nb_green = green_apples
        self.nb_red = red_apples
        self.start_length = start_length
        # Optional safety: end the session if the snake does not eat any
        # apple during `starve_limit` moves (0 = disabled).
        self.starve_limit = starve_limit
        # End the session when the snake goes round in circles (see step).
        # Disabled for a human player, who may circle on purpose.
        self.loop_rule = loop_rule
        self.rng = random.Random(seed)
        self.reset()

    # ------------------------------------------------------------------ setup
    def reset(self):
        """Start a new game: random snake (3 contiguous cells) and apples."""
        self.snake = self._spawn_snake()
        self.body = set(self.snake)
        self.green = set()
        self.red = set()
        for _ in range(self.nb_green):
            self._place_apple(self.green)
        for _ in range(self.nb_red):
            self._place_apple(self.red)
        self.done = False
        self.last_event = None
        self.last_action = None
        self.duration = 0
        self.moves_since_apple = 0
        self.max_length = len(self.snake)
        # positions of the snake since the last apple (loop detection)
        self.positions = {tuple(self.snake)}

    def _spawn_snake(self):
        """Random head, then a random walk to build a contiguous body."""
        while True:
            head = (self.rng.randrange(self.size),
                    self.rng.randrange(self.size))
            snake = [head]
            while len(snake) < self.start_length:
                x, y = snake[-1]
                options = [(x + dx, y + dy) for dx, dy in MOVES.values()
                           if self.inside(x + dx, y + dy)
                           and (x + dx, y + dy) not in snake]
                if not options:
                    break
                snake.append(self.rng.choice(options))
            if len(snake) == self.start_length:
                return deque(snake)

    def _free_cells(self):
        return [(x, y) for y in range(self.size) for x in range(self.size)
                if (x, y) not in self.body
                and (x, y) not in self.green
                and (x, y) not in self.red]

    def _place_apple(self, apples):
        """Put a new apple in a random free cell (if any)."""
        for _ in range(100):
            cell = (self.rng.randrange(self.size),
                    self.rng.randrange(self.size))
            if (cell not in self.body and cell not in self.green
                    and cell not in self.red):
                apples.add(cell)
                return
        free = self._free_cells()
        if free:
            apples.add(self.rng.choice(free))

    # ---------------------------------------------------------------- queries
    def inside(self, x, y):
        return 0 <= x < self.size and 0 <= y < self.size

    @property
    def head(self):
        return self.snake[0]

    @property
    def length(self):
        return len(self.snake)

    def cell(self, x, y):
        """Letter of a cell, using the subject's notation."""
        if not self.inside(x, y):
            return WALL
        if self.snake and (x, y) == self.snake[0]:
            return HEAD
        if (x, y) in self.body:
            return BODY
        if (x, y) in self.green:
            return GREEN
        if (x, y) in self.red:
            return RED
        return EMPTY

    # ------------------------------------------------------------------- move
    def step(self, action):
        """Move the snake one cell in `action` direction.

        Returns the event that happened (see constants at the top).
        """
        if self.done:
            raise RuntimeError("step() called on a finished game")
        dx, dy = MOVES[action]
        hx, hy = self.head
        new = (hx + dx, hy + dy)
        self.last_action = action
        self.duration += 1
        self.moves_since_apple += 1

        if not self.inside(*new):
            return self._end(HIT_WALL)
        grows = new in self.green
        # The tail leaves its cell during this move, unless the snake grows
        tail_leaves = not grows and new == self.snake[-1]
        if new in self.body and not tail_leaves:
            return self._end(HIT_SELF)

        self.snake.appendleft(new)
        self.body.add(new)
        if grows:
            event = ATE_GREEN
            self.green.discard(new)
            self.moves_since_apple = 0
            self._place_apple(self.green)
        elif new in self.red:
            event = ATE_RED
            self.red.discard(new)
            self.moves_since_apple = 0
            self._pop_tail()
            self._pop_tail()
            if self.length == 0:
                return self._end(NO_LENGTH)
            self._place_apple(self.red)
        else:
            event = NOTHING
            self._pop_tail()

        self.max_length = max(self.max_length, self.length)
        if self.starve_limit and self.moves_since_apple >= self.starve_limit:
            return self._end(STARVED)
        # Loop: the snake is exactly where it already was since the last
        # apple (same cells, same apples). It is going round in circles.
        if event == NOTHING and self.loop_rule:
            position = tuple(self.snake)
            if position in self.positions:
                return self._end(LOOP)
            self.positions.add(position)
        else:
            self.positions = {tuple(self.snake)}
        self.last_event = event
        return event

    def _pop_tail(self):
        if self.snake:
            tail = self.snake.pop()
            if tail not in self.snake:
                self.body.discard(tail)

    def _end(self, event):
        self.done = True
        self.last_event = event
        return event
