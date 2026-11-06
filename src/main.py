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
from src.navigation import Back, Quit


def build_parser():
    p = argparse.ArgumentParser(
        prog="snake", allow_abbrev=False, add_help=False,
        description="Learn2Slither: a snake trained with Q-learning.")
    p.add_argument("-h", "-help", "--help", action="help",
                   help="show this help message and exit")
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
    p.add_argument("-menu", "--menu", action="store_true",
                   help="open the main menu of demos (default when "
                   "./snake is run without any option)")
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

    def info(self, session, action, vision_text, label="Dernière action"):
        """What the side panel shows. `label`: the action is the one just
        played ("Dernière action") or the one about to be played."""
        b = self.board
        best = max([r["max_length"] for r in self.results] or [0])
        return {
            "session": session, "sessions": self.options["sessions"],
            "length": b.length, "max_length": b.max_length,
            "best_length": max(best, b.max_length),
            "duration": b.duration, "action": action, "action_label": label,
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
            # 1. the interpreter shows the vision, the agent chooses
            action = agent.choose_action(state)
            if self.verbose:
                print(text)
                print("-> %s\n" % action)
            if self.gui:
                self.gui.wait_step(board, self.info(session, action, text,
                                                    "Prochaine action"))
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
                      sum(x["length"] for x in last) / len(last),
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
        mean = sum(r["length"] for r in tested) / len(tested)
        msg = "  test after %d sessions: mean length = %.2f" % (i, mean)
        if mean > self.best_tested:
            self.best_tested = mean
            agent.save(self.args.save_best)
            msg += "  -> new best, saved in %s" % self.args.save_best
        print(msg)


def summary(results):
    """Final lines in the terminal. Mean and >= 10 use the length at the
    end of each session, like the evaluation grid."""
    if not results:
        return
    print("Game over, max length = %d, max duration = %d" % (
        max(r["max_length"] for r in results),
        max(r["duration"] for r in results)))
    if len(results) > 1:
        lengths = [r["length"] for r in results]
        print("Mean final length = %.2f, final length >= 10 in %d%% of the "
              "sessions" % (sum(lengths) / len(lengths),
                            100 * sum(x >= 10 for x in lengths)
                            // len(lengths)))


def save_model(agent, path):
    if not path:
        return
    if not agent.learn:
        print("Nothing learnt (-dontlearn): %s not saved" % path)
        return
    agent.save(path)
    print("Save learning state in %s" % path)


def play(options, args, gui=None):
    """Play the sessions described by `options`. Returns the results.

    ESC (Back) stops the sessions early; the model is still saved.
    """
    agent = make_agent(options, args)
    game = Game(options, args, agent, gui)
    try:
        game.run()
    except Back:
        print("Back to menu.")
    except (KeyboardInterrupt, Quit):
        summary(game.results)
        save_model(agent, options["save"])
        raise
    summary(game.results)
    save_model(agent, options["save"])
    return game.results


def benchmark(gui, args, games=100):
    """Menu entry: every model of models/ plays `games` sessions without
    learning (no display), then a chart compares them."""
    from src.display import list_models
    models = []
    for path in list_models():
        agent = Agent(seed=args.seed)
        try:
            agent.load(path)
        except (OSError, ValueError):
            continue
        models.append((agent.sessions, path, agent))
    models.sort(key=lambda m: m[0])
    rows = []
    total = len(models) * games
    for trained, path, agent in models:
        agent.learn = False
        options = {"sessions": games, "size": 10, "learn": False,
                   "load": path, "save": None}
        game = Game(options, args, agent)
        game.verbose = False
        name = path.split("/")[-1]
        for i in range(games):
            game.play_session(i + 1)
            if i % 5 == 4:
                gui.bench_progress(rows, name, len(rows) * games + i + 1,
                                   total)
        lengths = [r["length"] for r in game.results]
        rows.append({
            "name": name, "trained": trained, "games": games,
            "mean": sum(lengths) / games, "max": max(lengths),
            "ge10": 100 * sum(x >= 10 for x in lengths) // games,
            "ge35": 100 * sum(x >= 35 for x in lengths) // games,
        })
        print("%-15s %6d sessions trained: mean length = %.1f, max = %d"
              % (name, trained, rows[-1]["mean"], rows[-1]["max"]))
    if rows:
        gui.bench_results(rows)
    else:
        gui.message("Aucun modèle", "Le dossier models/ est vide.")


def wall(gui, args, load=None, learn=True, count=25):
    """Menu entry: `count` games played at the same time, all sharing ONE
    agent (one Q-table). Every move of every game updates the table."""
    agent = Agent(seed=args.seed)
    if load:
        agent.load(load)
    agent.learn = learn
    boards = [Board(size=10, starve_limit=300) for _ in range(count)]
    states = [get_state(get_vision(b)) for b in boards]
    dead_until = [0] * count     # time until which a dead game is shown
    stats = {"sessions": 0, "lengths": [], "curve": [], "best": 0,
             "learn": learn, "model": load or "nouvelle Q-table"}
    while True:
        steps, slow = gui.wall_speed()
        now = gui.ticks()
        for _ in range(steps):
            for i, board in enumerate(boards):
                if board.done:
                    if now < dead_until[i]:
                        continue
                    board.reset()
                    states[i] = get_state(get_vision(board))
                state = states[i]
                action = agent.choose_action(state)
                event = board.step(action)
                next_state = None
                if not board.done:
                    next_state = get_state(get_vision(board))
                agent.update(state, action, get_reward(event), next_state,
                             board.done)
                states[i] = next_state
                if board.done:
                    agent.end_session()
                    stats["sessions"] += 1
                    stats["lengths"].append(board.length)
                    stats["best"] = max(stats["best"], board.max_length)
                    if len(stats["lengths"]) % 100 == 0:
                        last = stats["lengths"][-100:]
                        stats["curve"].append(sum(last) / 100)
                    dead_until[i] = now + (600 if slow else 0)
        stats["epsilon"] = agent.epsilon
        stats["states"] = len(agent.q_table)
        gui.draw_wall(boards, stats)


def human_play(gui, args):
    """Menu entry "Jouer toi-même": the player moves the snake with the
    keyboard. Same board and rules; the agent is not used at all."""
    from src.board import MOVES
    board = Board(size=10, starve_limit=0, loop_rule=False)
    gui.resize(10)
    best, games = 0, 0
    while True:
        board.reset()
        games += 1
        direction = None

        def info(hint=None):
            return {
                "session": games, "sessions": games, "learn": False,
                "length": board.length, "max_length": board.max_length,
                "best_length": max(best, board.max_length),
                "duration": board.duration, "action": direction,
                "epsilon": 0.0, "event": board.last_event,
                "vision_text": "" if board.done
                else vision_to_text(get_vision(board)),
                "mode": "JOUEUR HUMAIN", "state": "À TOI DE JOUER",
                "action_label": "Direction",
                "speed_text": "%d coups/s" % gui.human_speed,
                "help": ("FLÈCHES ou ZQSD : diriger",
                         "+/- : vitesse    T : thème",
                         "F11 : plein écran    ÉCHAP : menu"),
                "hint": hint,
            }

        queue = gui.human_wait(board, info("Appuie sur une flèche"), 0)
        while not board.done:
            while queue:                      # next valid turn
                wanted = queue.pop(0)
                dx, dy = MOVES[wanted]
                hx, hy = board.head
                neck = board.snake[1] if board.length > 1 else None
                if (hx + dx, hy + dy) != neck:   # no U-turn into the neck
                    direction = wanted
                    break
            if direction is None:
                queue = gui.human_wait(board, info("Appuie sur une flèche"),
                                       0)
                continue
            board.step(direction)
            if not board.done:
                queue += gui.human_wait(board, info(),
                                        1000 // gui.human_speed)
                queue = queue[-2:]            # keep the last 2 turns
        best = max(best, board.max_length)
        print("You: game over (%s), length = %d, best = %d"
              % (board.last_event, board.length, best))
        gui.human_game_over(board, info("ENTRÉE : rejouer   ÉCHAP : menu"))


def run_visual(args, options):
    """Graphical mode: main menu, lobby, games, results."""
    from src.demos import DEMOS, demo_options
    from src.display import Gui
    gui = Gui(options["size"], options["speed"], options["step_by_step"])
    if args.start_menu:
        screen = "menu"
    else:
        screen = "game" if args.no_lobby else "lobby"
    sel = 1
    try:
        while True:
            if screen == "menu":
                entry = gui.menu(DEMOS, sel)
                sel = DEMOS.index(entry)
                if entry["kind"] == "quit":
                    break
                if entry["kind"] == "config":
                    screen = "lobby"
                elif entry["kind"] == "bench":
                    try:
                        benchmark(gui, args)
                    except Back:
                        pass
                    continue
                elif entry["kind"] == "human":
                    try:
                        human_play(gui, args)
                    except Back:
                        pass
                    continue
                elif entry["kind"] == "wall":
                    try:
                        wall(gui, args, **entry["options"])
                    except Back:
                        pass
                    except (OSError, ValueError) as e:
                        gui.message("Impossible de lancer le mur", str(e))
                    continue
                else:
                    options = demo_options(entry)
                    gui.configure(options["speed"], options["step_by_step"])
                    screen = "game"
            if screen == "lobby":
                try:
                    options = gui.lobby(options)
                except Back:
                    screen = "menu"
                    continue
            gui.resize(options["size"])
            try:
                results = play(options, args, gui)
            except (OSError, ValueError) as e:
                gui.message("Impossible de lancer la partie", str(e))
                screen = "menu"
                continue
            gui.results(results, options)
            screen = "menu"
    except Quit:
        print("Window closed.")
    finally:
        gui.close()


def run(args):
    options = {
        "sessions": args.sessions, "load": args.load, "save": args.save,
        "size": args.size, "learn": not args.dontlearn,
        "speed": args.speed, "step_by_step": args.step_by_step,
    }
    if args.visual == "on":
        run_visual(args, options)
    else:
        play(options, args)


def on_ctrl_c(signum, frame):
    """First Ctrl+C stops the program cleanly (the model is still saved);
    the next ones are ignored so they cannot break the save."""
    signal.signal(signal.SIGINT, signal.SIG_IGN)
    raise KeyboardInterrupt


def main(argv=None):
    signal.signal(signal.SIGINT, on_ctrl_c)
    parser = build_parser()
    if argv is None:
        argv = sys.argv[1:]
    # write each line at once, even when the output goes to a file
    sys.stdout.reconfigure(line_buffering=True)
    args = parser.parse_args(argv)
    check_args(parser, args)
    # ./snake alone (or -menu) opens the main menu of demos
    args.start_menu = args.menu or not argv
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
