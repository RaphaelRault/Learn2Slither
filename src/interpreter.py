"""Interpreter: between the board (environment) and the agent.

It does three things:
  1. read the snake's vision (only the 4 lines starting from the head),
  2. turn this vision into a compact state for the agent,
  3. turn the board's events into rewards.

The agent never sees the board: it only receives the state built here,
and this state is computed ONLY from the vision (the 4 rays).
"""

from src.board import (ACTIONS, MOVES, WALL, HEAD, BODY, GREEN, RED,
                       NOTHING, ATE_GREEN, ATE_RED, DEATHS)

DEFAULT_REWARDS = {
    ATE_GREEN: 10.0,     # good: the snake grows
    ATE_RED: -10.0,      # bad: the snake shrinks
    NOTHING: -0.1,       # small cost for each move without eating
    "death": -100.0,     # very bad: wall, own body, length 0
}

BLOCKING = (WALL, BODY)


def get_vision(board):
    """The 4 rays seen from the head: {direction: [cells...]}.

    Each ray starts with the cell next to the head and ends with the wall.
    This is the only thing the snake can see.
    """
    hx, hy = board.head
    vision = {}
    for action in ACTIONS:
        dx, dy = MOVES[action]
        ray = []
        x, y = hx + dx, hy + dy
        while True:
            ray.append(board.cell(x, y))
            if not board.inside(x, y):
                break
            x, y = x + dx, y + dy
        vision[action] = ray
    return vision


def vision_to_text(vision):
    """Draw the vision as a cross, like the subject's terminal output."""
    up, down = vision["UP"], vision["DOWN"]
    left, right = vision["LEFT"], vision["RIGHT"]
    pad = " " * len(left)
    lines = [pad + c for c in reversed(up)]
    lines.append("".join(reversed(left)) + HEAD + "".join(right))
    lines += [pad + c for c in down]
    return "\n".join(lines)


def ray_to_state(ray):
    """Summary of ONE direction, in 4 characters.

    1. danger : '1' if the next cell is a wall or a body part (= death)
    2. green  : '1' if a green apple is visible before any obstacle
    3. red    : '1' if the next cell is a red apple
    4. blocker: what stops the vision in this direction: 'W' (wall) or
                'S' (snake body). A body part in front of the head means
                the snake may be closing itself in.

    Example: '010W' -> no danger, green apple ahead, no red apple next to
    the head, and the line ends on a wall.
    """
    free = 0                       # number of cells before an obstacle
    while ray[free] not in BLOCKING:
        free += 1
    danger = free == 0
    green = GREEN in ray[:free]
    red = ray[0] == RED
    blocker = ray[free]            # WALL or BODY
    return "%d%d%d%s" % (danger, green, red, blocker)


def get_state(vision):
    """The state given to the agent: one summary per direction.

    Format: 'UP|LEFT|DOWN|RIGHT', for example '000W|010W|100S|000W'.
    The state does not depend on the board size.
    """
    return "|".join(ray_to_state(vision[a]) for a in ACTIONS)


def get_reward(event, rewards=None):
    """Convert a board event into a number for the agent."""
    rewards = rewards or DEFAULT_REWARDS
    if event in DEATHS:
        return rewards["death"]
    return rewards.get(event, rewards[NOTHING])
