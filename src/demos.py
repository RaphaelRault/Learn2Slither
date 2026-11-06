"""Entries of the main menu: ready-made demos for the evaluation.

Each demo is only a set of options, exactly like the command line: the
`command` field shows the equivalent `./snake` command.
"""

BEST = "models/best.txt"

DEMOS = [
    {
        "section": "Jouer",
        "kind": "config",
        "title": "Partie personnalisée",
        "text": "Ouvre le panneau de configuration : choisis le modèle, le "
                "nombre de sessions, la taille du plateau, la vitesse, "
                "l'apprentissage, le pas à pas et la sauvegarde.",
        "grid": "Features",
        "command": "./snake -sessions N -load FILE -save FILE ...",
    },
    {
        "section": "Jouer",
        "kind": "human",
        "title": "Jouer toi-même",
        "text": "C'est toi qui diriges le serpent : flèches ou ZQSD. Mêmes "
                "règles que l'IA : vert +1, rouge -1, mur ou corps = fin. "
                "+/- : vitesse. Essaie de battre best.txt !",
        "grid": "Hors grille (pour s'amuser)",
        "command": "./snake puis « Jouer toi-même »",
    },
    {
        "section": "Démos de correction",
        "kind": "game",
        "title": "Meilleur modèle",
        "text": "Le meilleur modèle joue 10 sessions sans apprendre. La "
                "longueur finale dépasse 10 dans 100 % des sessions et 35 "
                "dans environ 91 % d'entre elles.",
        "grid": "Testing trained models  /  Bonus longueur",
        "command": "./snake -load models/best.txt -sessions 10 -dontlearn",
        "options": {"load": BEST, "sessions": 10, "learn": False,
                    "speed": 15},
    },
    {
        "section": "Démos de correction",
        "kind": "game",
        "title": "Pas à pas",
        "text": "Une session coup par coup : appuie sur ESPACE pour jouer "
                "le coup suivant. La vision (W H S G R 0) et l'action "
                "choisie s'affichent dans le terminal avant chaque coup.",
        "grid": "Part 2 State  /  Part 3 Action  /  step-by-step",
        "command": "./snake -load models/best.txt -sessions 1 -dontlearn "
                   "-step-by-step",
        "options": {"load": BEST, "sessions": 1, "learn": False,
                    "step_by_step": True},
    },
    {
        "section": "Démos de correction",
        "kind": "game",
        "title": "Apprentissage depuis zéro",
        "text": "Une Q-table vide apprend pendant 30 sessions. Epsilon vaut "
                "presque 1 : le serpent joue au hasard et meurt vite. "
                "C'est l'exploration du Q-learning.",
        "grid": "Part 5 Q-learning (coups au hasard)",
        "command": "./snake -sessions 30",
        "options": {"load": None, "sessions": 30, "learn": True,
                    "speed": 30},
    },
    {
        "section": "Démos de correction",
        "kind": "game",
        "title": "Entraînement qui mange",
        "text": "Le modèle de 10 000 sessions continue d'apprendre pendant "
                "5 sessions (rien n'est sauvegardé). Il mange des pommes "
                "vertes : +10, rouges : -10, chaque coup : -0.1, mort : "
                "-100.",
        "grid": "Part 4 Rewards",
        "command": "./snake -load models/10000sess.txt -sessions 5",
        "options": {"load": "models/10000sess.txt", "sessions": 5,
                    "learn": True, "speed": 15},
    },
    {
        "section": "Démos de correction",
        "kind": "game",
        "title": "Modèle 100 sessions",
        "text": "Le modèle entraîné 100 sessions joue sans apprendre. Il "
                "reste faible (longueur ~3) : pendant son entraînement, "
                "95 % des coups étaient encore joués au hasard.",
        "grid": "Features (modèles 1 / 10 / 100, -dontlearn)",
        "command": "./snake -load models/100sess.txt -sessions 5 "
                   "-dontlearn",
        "options": {"load": "models/100sess.txt", "sessions": 5,
                    "learn": False, "speed": 8},
    },
    {
        "section": "Bonus",
        "kind": "game",
        "title": "Plateau 8 x 8",
        "text": "Le même modèle best.txt, entraîné en 10x10, joue sur un "
                "petit plateau. Le state ne dépend pas de la taille du "
                "plateau.",
        "grid": "Bonus taille du plateau",
        "command": "./snake -load models/best.txt -sessions 3 -dontlearn "
                   "-size 8",
        "options": {"load": BEST, "sessions": 3, "learn": False,
                    "size": 8, "speed": 15},
    },
    {
        "section": "Bonus",
        "kind": "game",
        "title": "Plateau 15 x 15",
        "text": "Le même modèle best.txt sur un grand plateau : le "
                "serpent dépasse souvent 80 de longueur.",
        "grid": "Bonus taille du plateau",
        "command": "./snake -load models/best.txt -sessions 3 -dontlearn "
                   "-size 15",
        "options": {"load": BEST, "sessions": 3, "learn": False,
                    "size": 15, "speed": 30},
    },
    {
        "section": "Mur d'écrans",
        "kind": "wall",
        "title": "Entraînement en direct",
        "text": "25 parties en parallèle partagent UNE seule Q-table, vide "
                "au départ. On voit le serpent passer du hasard complet à "
                "un jeu correct. +/- : vitesse (jusqu'à x100).",
        "grid": "Part 5 Q-learning  /  Features (entraînement)",
        "command": "./snake -sessions 20000 -visual off",
        "options": {"load": None, "learn": True},
    },
    {
        "section": "Mur d'écrans",
        "kind": "wall",
        "title": "Mur : meilleur modèle",
        "text": "Les mêmes 25 écrans avec best.txt, sans apprendre : 25 "
                "parties de bon niveau en parallèle.",
        "grid": "Testing trained models",
        "command": "./snake -load models/best.txt -sessions 25 -dontlearn",
        "options": {"load": BEST, "learn": False},
    },
    {
        "section": "Statistiques",
        "kind": "bench",
        "title": "Progression des modèles",
        "text": "Chaque modèle de models/ joue 100 sessions sans "
                "apprendre (sans affichage, c'est rapide), puis un "
                "graphique compare les longueurs obtenues.",
        "grid": "Features (modèles plus ou moins entraînés)",
        "command": "./snake -load models/XXX.txt -sessions 100 -dontlearn "
                   "-visual off",
    },
    {
        "section": "",
        "kind": "quit",
        "title": "Quitter",
        "text": "Ferme le programme.",
        "grid": "",
        "command": "",
    },
]

DEFAULT_OPTIONS = {
    "sessions": 1, "load": None, "save": None, "size": 10, "learn": True,
    "speed": 8, "step_by_step": False,
}


def demo_options(demo):
    """Options of a demo, completed with the default values."""
    options = dict(DEFAULT_OPTIONS)
    options.update(demo.get("options", {}))
    return options
