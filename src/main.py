"""Main program: connects the Environment, the Interpreter and the Agent.

    Board (environment) --vision--> Interpreter --state/reward--> Agent
          ^                                                        |
          +------------------------- action -----------------------+
"""

import argparse
import signal
import sys

from src.agent import Agent
from src.board import Board
from src.interpreter import get_vision, get_state, get_reward, vision_to_text


def build_parser():
    p = argparse.ArgumentParser(
        prog="snake", allow_abbrev=False,
        description="Learn2Slither: a snake trained with Q-learning.")
    p.add_argument("-sessions", "--sessions", type=int, default=1,
                   metavar="N", help="number of sessions (games) to play")
    p.add_argument("-load", "--load", metavar="FILE",
                   help="load a model (learning state) from FILE")
    p.add_argument("-save", "--save", metavar="FILE",
                   help="save the learning state in FILE at the end")
    p.add_argument("-visual", "--visual", choices=("on", "off"),
                   default="on", help="graphical display (default: on)")
    p.add_argument("-dontlearn", "--dontlearn", action="store_true",
                   help="do not learn: no random moves, Q-table untouched")
    p.add_argument("-step-by-step", "--step-by-step", action="store_true",
                   help="wait for a key (SPACE) before each move")
    p.add_argument("-speed", "--speed", type=int, default=8, metavar="N",
                   help="display speed in moves per second (0 = max)")
    p.add_argument("-size", "--size", type=int, default=10, metavar="N",
                   help="board size N x N (default: 10)")
    p.add_argument("-no-lobby", "--no-lobby", action="store_true",
                   help="skip the lobby screen in visual mode")
    p.add_argument("-quiet", "--quiet", action="store_true",
                   help="do not print the vision in the terminal")
    p.add_argument("-verbose", "--verbose", action="store_true",
                   help="print the vision even when visual is off")
    p.add_argument("-starve", "--starve", type=int, default=None,
                   metavar="N", help="end a session after N moves without "
                   "eating (default: 3 x size x size, 0 = never)")
    p.add_argument("-eval-every", "--eval-every", type=int, default=0,
                   metavar="N", help="every N sessions, test the model "
                   "without learning and keep the best one")
    p.add_argument("-eval-games", "--eval-games", type=int, default=200,
                   metavar="N", help="games played for each test")
    p.add_argument("-save-best", "--save-best", metavar="FILE",
                   help="file where the best tested model is saved")
    p.add_argument("-seed", "--seed", type=int, default=None,
                   help="random seed (reproducible games)")
    p.add_argument("-alpha", "--alpha", type=float, default=None,
                   help="learning rate (default 0.1)")
    p.add_argument("-gamma", "--gamma", type=float, default=None,
                   help="discount factor (default 0.9)")
    p.add_argument("-epsilon", "--epsilon", type=float, default=None,
                   help="initial exploration rate (default 1.0)")
    p.add_argument("-epsilon-decay", "--epsilon-decay", type=float,
                   default=None, help="epsilon multiplier after each "
                   "session (default 0.9995)")
    return p


def check_args(parser, args):
    if args.sessions < 1:
        parser.error("-sessions must be at least 1")
    if not 5 <= args.size <= 30:
        parser.error("-size must be between 5 and 30")
    if args.speed < 0:
        parser.error("-speed must be positive (0 = max speed)")
    if args.starve is not None and args.starve < 0:
        parser.error("-starve must be positive (0 = never)")
    if args.eval_every < 0 or args.eval_games < 1:
        parser.error("invalid -eval-every / -eval-games value")
    if args.eval_every and not args.save_best:
        parser.error("-eval-every needs -save-best FILE")
    for name in ("alpha", "gamma", "epsilon", "epsilon_decay"):
        value = getattr(args, name)
        if value is not None and not 0 <= value <= 1:
            parser.error("-%s must be between 0 and 1"
                         % name.replace("_", "-"))


def make_agent(options, args):
    agent = Agent(seed=args.seed)
    if options["load"]:
        agent.load(options["load"])
        print("Load trained model from %s" % options["load"])
    for name in ("alpha", "gamma", "epsilon", "epsilon_decay"):
        if getattr(args, name) is not None:
            setattr(agent, name, getattr(args, name))
    agent.learn = options["learn"]
    return agent


class Game:
    """Plays sessions: the loop Board -> Interpreter -> Agent -> Board."""

    def __init__(self, options, args, agent, gui=None):
        self.options = options
        self.args = args
        self.agent = agent
        self.gui = gui
        size = options["size"]
        starve = args.starve if args.starve is not None else 3 * size * size
        self.board = Board(size=size, starve_limit=starve, seed=args.seed)
        self.results = []
        self.best_tested = -1.0
        self.verbose = not args.quiet and (gui is not None or args.verbose)

    def info(self, session, action, vision_text):
        b = self.board
        best = max([r["max_length"] for r in self.results] or [0])
        return {
            "session": session, "sessions": self.options["sessions"],
            "length": b.length, "max_length": b.max_length,
            "best_length": max(best, b.max_length),
            "duration": b.duration, "action": action,
            "epsilon": self.agent.epsilon, "learn": self.agent.learn,
            "vision_text": vision_text, "event": b.last_event,
        }

    def play_session(self, session):
        board, agent = self.board, self.agent
        board.reset()
        vision = get_vision(board)
        state = get_state(vision)
        action = None
        while not board.done:
            text = vision_to_text(vision) if (self.verbose or self.gui) \
                else ""
            if self.gui:
                self.gui.show(board, self.info(session, action, text))
            # 1. the interpreter shows the vision, the agent chooses
            action = agent.choose_action(state)
            if self.verbose:
                print(text)
                print("-> %s\n" % action)
            if self.gui:
                self.gui.wait_step(board, self.info(session, action, text))
            # 2. the board applies the action
            event = board.step(action)
            # 3. the interpreter turns the result into reward + new state
            reward = get_reward(event)
            next_state = None
            if not board.done:
                vision = get_vision(board)
                next_state = get_state(vision)
            # 4. the agent learns (nothing happens with -dontlearn)
            agent.update(state, action, reward, next_state, board.done)
            state = next_state
        agent.end_session()
        result = {"length": board.length, "max_length": board.max_length,
                  "duration": board.duration, "event": board.last_event}
        self.results.append(result)
        if self.gui:
            self.gui.game_over(board, self.info(session, action, ""))
        return result

    def run(self):
        sessions = self.options["sessions"]
        report_every = 1 if (sessions <= 100 or self.gui) \
            else max(1, sessions // 20)
        for i in range(1, sessions + 1):
            r = self.play_session(i)
            if i % report_every == 0 or i == sessions:
                self.report(i, r)
            if self.args.eval_every and i % self.args.eval_every == 0:
                self.checkpoint(i)
        return self.results

    def report(self, i, r):
        sessions = self.options["sessions"]
        if self.verbose or sessions <= 100 or self.gui:
            print("Session %d/%d: game over (%s), final length = %d, "
                  "max length = %d, duration = %d" % (
                      i, sessions, r["event"], r["length"],
                      r["max_length"], r["duration"]))
        else:
            last = self.results[-max(1, sessions // 20):]
            print("Sessions %d/%d: mean length = %.1f, best = %d, "
                  "epsilon = %.3f" % (
                      i, sessions,
                      sum(x["max_length"] for x in last) / len(last),
                      max(x["max_length"] for x in last), self.agent.epsilon))

    def checkpoint(self, i):
        """Test the current Q-table without learning, keep the best one."""
        agent = self.agent
        learn, gui, verbose = agent.learn, self.gui, self.verbose
        results = self.results
        agent.learn, self.gui, self.verbose = False, None, False
        self.results = []
        for _ in range(self.args.eval_games):
            self.play_session(0)
        tested = self.results
        agent.learn, self.gui, self.verbose = learn, gui, verbose
        self.results = results
        mean = sum(r["max_length"] for r in tested) / len(tested)
        msg = "  test after %d sessions: mean length = %.2f" % (i, mean)
        if mean > self.best_tested:
            self.best_tested = mean
            agent.save(self.args.save_best)
            msg += "  -> new best, saved in %s" % self.args.save_best
        print(msg)


def summary(results):
    if not results:
        return
    lengths = [r["max_length"] for r in results]
    print("Game over, max length = %d, max duration = %d" % (
        max(lengths), max(r["duration"] for r in results)))
    if len(results) > 1:
        print("Mean length = %.2f, length >= 10 in %d%% of the sessions"
              % (sum(lengths) / len(lengths),
                 100 * sum(x >= 10 for x in lengths) // len(lengths)))


def save_model(agent, path):
    if not path:
        return
    if not agent.learn:
        print("Nothing learnt (-dontlearn): %s not saved" % path)
        return
    agent.save(path)
    print("Save learning state in %s" % path)


def run(args):
    options = {
        "sessions": args.sessions, "load": args.load, "save": args.save,
        "size": args.size, "learn": not args.dontlearn,
        "speed": args.speed, "step_by_step": args.step_by_step,
    }
    gui = None
    if args.visual == "on":
        from src.display import Gui, Quit
        gui = Gui(args.size, args.speed, args.step_by_step)
    while True:
        game = None
        try:
            if gui and not args.no_lobby:
                options = gui.lobby(options)
                gui.resize(options["size"])
            agent = make_agent(options, args)
            game = Game(options, args, agent, gui)
            game.run()
        except (KeyboardInterrupt, Exception) as e:
            if gui and isinstance(e, Quit):
                print("Window closed.")
            elif isinstance(e, KeyboardInterrupt):
                # a second Ctrl+C must not break the save
                signal.signal(signal.SIGINT, signal.SIG_IGN)
                print("\nInterrupted.")
            else:
                raise
            if game:
                summary(game.results)
                save_model(game.agent, options["save"])
            break
        summary(game.results)
        save_model(agent, options["save"])
        if not gui:
            break
        try:
            gui.results(game.results, options)
        except Quit:
            break
        args.no_lobby = False
    if gui:
        gui.close()


def main(argv=None):
    parser = build_parser()
    args = parser.parse_args(argv)
    check_args(parser, args)
    try:
        run(args)
    except KeyboardInterrupt:
        print("\nInterrupted.")
        return 130
    except (OSError, ValueError) as e:
        print("Error: %s" % e, file=sys.stderr)
        return 1
    except ImportError as e:
        print("Error: %s (pip install -r requirements.txt)" % e,
              file=sys.stderr)
        return 1
    except Exception as e:  # pygame.error (no display...) and others
        print("Error: %s" % e, file=sys.stderr)
        return 1
    return 0
