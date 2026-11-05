"""Agent: a Q-learning agent using a Q-table.

Q-table: {state: [Q(s, UP), Q(s, LEFT), Q(s, DOWN), Q(s, RIGHT)]}

Q-learning update (Bellman equation), after each move:
    Q(s, a) <- Q(s, a) + alpha * (reward + gamma * max_a' Q(s', a') - Q(s, a))
If the move ended the game, there is no future: target = reward.
"""

import json
import os
import random

from src.board import ACTIONS

MODEL_VERSION = 1


class Agent:
    def __init__(self, alpha=0.1, gamma=0.9, epsilon=1.0,
                 epsilon_min=0.001, epsilon_decay=0.9995, learn=True,
                 seed=None):
        self.alpha = alpha                  # learning rate
        self.gamma = gamma                  # importance of the future
        self.epsilon = epsilon              # probability of a random move
        self.epsilon_min = epsilon_min
        self.epsilon_decay = epsilon_decay  # applied after each session
        self.learn = learn                  # False = -dontlearn
        self.q_table = {}
        self.sessions = 0                   # sessions already learnt
        self.rng = random.Random(seed)

    # --------------------------------------------------------------- Q values
    def q_values(self, state):
        """The 4 Q-values of a state (0 for a state never seen)."""
        return self.q_table.get(state, [0.0] * len(ACTIONS))

    def choose_action(self, state):
        """Epsilon-greedy: explore sometimes, otherwise take the best."""
        if self.learn and self.rng.random() < self.epsilon:
            return self.rng.choice(ACTIONS)
        values = self.q_values(state)
        best = max(values)
        best_actions = [a for a, v in zip(ACTIONS, values) if v == best]
        return self.rng.choice(best_actions)

    def update(self, state, action, reward, next_state, done):
        """Q-learning update of Q(state, action). Ignored with -dontlearn."""
        if not self.learn:
            return
        values = self.q_table.setdefault(state, [0.0] * len(ACTIONS))
        i = ACTIONS.index(action)
        if done:
            target = reward
        else:
            target = reward + self.gamma * max(self.q_values(next_state))
        values[i] += self.alpha * (target - values[i])

    def end_session(self):
        """Called when a game is over: less exploration next time."""
        if not self.learn:
            return
        self.sessions += 1
        self.epsilon = max(self.epsilon_min,
                           self.epsilon * self.epsilon_decay)

    # ---------------------------------------------------------- save / load
    def save(self, path):
        """Export everything describing the learning state in one file."""
        folder = os.path.dirname(path)
        if folder:
            os.makedirs(folder, exist_ok=True)
        data = {
            "version": MODEL_VERSION,
            "sessions": self.sessions,
            "alpha": self.alpha,
            "gamma": self.gamma,
            "epsilon": self.epsilon,
            "epsilon_min": self.epsilon_min,
            "epsilon_decay": self.epsilon_decay,
            "actions": list(ACTIONS),
            "q_table": self.q_table,
        }
        with open(path, "w") as f:
            json.dump(data, f, separators=(",", ":"))

    def load(self, path):
        """Restore a learning state saved with save()."""
        with open(path) as f:
            data = json.load(f)
        if not isinstance(data, dict) or "q_table" not in data:
            raise ValueError("not a Learn2Slither model file")
        table = data["q_table"]
        if not isinstance(table, dict):
            raise ValueError("invalid Q-table")
        self.q_table = {}
        for state, values in table.items():
            if (not isinstance(values, list) or len(values) != len(ACTIONS)
                    or not all(isinstance(v, (int, float)) for v in values)):
                raise ValueError("invalid Q-values for state %r" % state)
            self.q_table[state] = [float(v) for v in values]
        self.sessions = int(data.get("sessions", 0))
        self.alpha = float(data.get("alpha", self.alpha))
        self.gamma = float(data.get("gamma", self.gamma))
        self.epsilon = float(data.get("epsilon", self.epsilon))
        self.epsilon_min = float(data.get("epsilon_min", self.epsilon_min))
        self.epsilon_decay = float(data.get("epsilon_decay",
                                            self.epsilon_decay))
