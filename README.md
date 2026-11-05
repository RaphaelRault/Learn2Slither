# Learn2Slither

Un serpent qui apprend à jouer tout seul par **apprentissage par renforcement**
(Q-learning avec une **Q-table**).

## Installation

```bash
python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt
```

## Utilisation

```bash
./snake -help                                            # toutes les options

# entraîner 10 sessions sans affichage et sauvegarder
./snake -sessions 10 -save models/10sess.txt -visual off

# tester un modèle sans apprendre, pas à pas
./snake -visual on -load models/100sess.txt -sessions 10 -dontlearn -step-by-step

# tester le meilleur modèle
./snake -load models/best.txt -sessions 10 -dontlearn

# bonus : autre taille de plateau, même modèle
./snake -load models/best.txt -sessions 10 -dontlearn -size 15
```

| Option | Rôle |
|---|---|
| `-sessions N` | nombre de sessions (parties) |
| `-load FILE` / `-save FILE` | importer / exporter un modèle |
| `-visual on/off` | fenêtre graphique (défaut : on) |
| `-dontlearn` | pas d'apprentissage : aucun coup aléatoire, Q-table jamais modifiée |
| `-step-by-step` | attend ESPACE avant chaque coup |
| `-speed N` | vitesse d'affichage en coups/seconde (0 = max) |
| `-size N` | plateau N x N (bonus) |
| `-no-lobby` | lance directement la partie, sans écran d'accueil |
| `-quiet` / `-verbose` | cache / force l'affichage de la vision dans le terminal |
| `-eval-every N -save-best FILE` | toutes les N sessions, teste le modèle sans apprendre et garde le meilleur |
| `-starve N` | fin de session après N coups sans manger (défaut 3 x taille², 0 = jamais) |
| `-seed N` | parties reproductibles |

Touches dans la fenêtre : `ESPACE` coup suivant, `S` mode pas à pas,
`P` pause, `+`/`-` vitesse, `ESC` quitter.

## Architecture

Le programme suit le schéma du sujet :

```
          +-----------------  action  ------------------+
          v                                             |
   ENVIRONMENT  --vision-->  INTERPRETER  --state----> AGENT
   (board.py)               (interpreter.py) --reward-->  (agent.py)
```

| Fichier | Rôle |
|---|---|
| `src/board.py` | **Environnement** : plateau 10x10, serpent, pommes, règles, game over |
| `src/interpreter.py` | **Interpréteur** : lit la vision (4 directions depuis la tête), la transforme en *state*, transforme les événements en *rewards* |
| `src/agent.py` | **Agent** : Q-table, choix epsilon-greedy, mise à jour Q-learning, save/load |
| `src/display.py` | Affichage pygame : lobby, plateau, panneau de stats, écran de résultats |
| `src/main.py` | Ligne de commande et boucle principale qui relie les 3 modules |

La boucle d'un coup (`Game.play_session` dans `src/main.py`) :

1. l'interpréteur calcule la **vision** et l'affiche dans le terminal ;
2. il en déduit le **state** ; l'agent choisit une **action** (UP/LEFT/DOWN/RIGHT), affichée aussi ;
3. le plateau applique l'action et renvoie un **événement** (pomme verte, rouge, rien, mort) ;
4. l'interpréteur transforme l'événement en **reward** et calcule le nouveau state ;
5. l'agent met à jour sa Q-table (sauf avec `-dontlearn`).

L'agent **ne reçoit jamais le plateau** : uniquement le state (une chaîne de
caractères) et la reward.

## Le state (ce que voit l'agent)

La vision est la croix affichée dans le terminal :

```
      W
      0
      G
      0
W000R0H00SW
      S
      W
```

Pour **chacune des 4 directions**, l'interpréteur résume la ligne en 4 caractères :

| | Signification | Valeurs |
|---|---|---|
| danger | la case voisine est un mur ou le corps (y aller = mort) | `0` / `1` |
| pomme verte | une pomme verte est visible avant le premier obstacle | `0` / `1` |
| pomme rouge | la case voisine est une pomme rouge | `0` / `1` |
| bloqueur | ce qui arrête la vue : mur `W` ou corps du serpent `S` | `W` / `S` |

Le state est la concaténation `UP|LEFT|DOWN|RIGHT`, par exemple
`010W|000W|100S|000W` : à gauche une pomme verte visible, en bas le corps
juste à côté.

Pourquoi ce choix :
- tout vient **uniquement** des 4 lignes de vision ;
- le bloqueur `S` dit au serpent « mon corps est dans cette direction », ce qui
  l'aide à ne pas s'enfermer quand il devient long ;
- il y a peu d'états possibles (2×2×2×2 = 16 par direction, quelques centaines
  rencontrés en pratique), donc la Q-table apprend vite ;
- le state **ne dépend pas de la taille du plateau** : le même modèle joue en
  8x8, 10x10 ou 15x15 (bonus).

## Les rewards

Définies dans `DEFAULT_REWARDS` (`src/interpreter.py`) :

| Événement | Reward |
|---|---|
| manger une pomme verte | `+10` |
| manger une pomme rouge | `-10` |
| se déplacer sans rien manger | `-0.1` |
| mourir (mur, corps, longueur 0, trop longtemps sans manger) | `-100` |

La mort coûte beaucoup plus cher que ce que rapporte une pomme : le serpent
apprend d'abord à **survivre**, puis à manger. Ce réglage a donné les meilleurs
résultats parmi ceux testés (avec `+30/-30/-1/-100` le serpent prenait plus de
risques et atteignait en moyenne une longueur ~30 au lieu de ~45).

## Q-learning

La Q-table est un dictionnaire `state -> [Q(UP), Q(LEFT), Q(DOWN), Q(RIGHT)]`.
`Q(s, a)` estime « tout ce que je vais gagner si je fais l'action `a` dans
l'état `s` ».

**Mise à jour** après chaque coup (équation de Bellman) :

```
Q(s, a) <- Q(s, a) + alpha * (reward + gamma * max Q(s', a') - Q(s, a))
```

- `alpha = 0.1` : vitesse d'apprentissage (on corrige 10 % de l'erreur à chaque fois) ;
- `gamma = 0.9` : importance du futur (une reward dans 10 coups compte encore 0.9^10 ≈ 35 %) ;
- `max Q(s', a')` : la meilleure valeur possible depuis le nouvel état ;
- si le coup a tué le serpent, il n'y a pas de futur : la cible vaut juste `reward`.

**Exploration / exploitation** (epsilon-greedy) : avec une probabilité
`epsilon` l'agent joue un coup **au hasard**, sinon il joue l'action de plus
grande Q-value. `epsilon` commence à 1 (100 % hasard) et est multiplié par
`0.9995` après chaque session (minimum 0.001). Avec `-dontlearn`, l'agent ne
joue jamais au hasard et ne modifie jamais la Q-table.

**Modèle** : un fichier JSON (extension `.txt`) qui contient la Q-table,
epsilon, le nombre de sessions apprises et les hyperparamètres. On peut le
recharger pour continuer l'entraînement ou pour l'évaluer.

**Garder le meilleur modèle** : la qualité d'une Q-table varie beaucoup pendant
l'entraînement. Avec `-eval-every 1000 -save-best FILE`, le programme teste la
Q-table toutes les 1000 sessions (200 parties sans apprendre) et sauvegarde la
meilleure.

## Modèles fournis

Dans `models/` (évalués sur 1000 parties avec `-dontlearn`, plateau 10x10) :

| Modèle | Sessions d'entraînement | Longueur moyenne | Longueur max | Longueur >= 10 |
|---|---|---|---|---|
| `1sess.txt` | 1 | 3.0 | 4 | 0 % |
| `10sess.txt` | 10 | 3.0 | 5 | 0 % |
| `100sess.txt` | 100 | 3.2 | 5 | 0 % |
| `1000sess.txt` | 1 000 | 5.2 | 11 | 0 % |
| `10000sess.txt` | 10 000 | 8.3 | 34 | 28 % |
| **`best.txt`** | 56 000 (meilleur checkpoint) | **49.0** | **81** | **100 %** |

Avec `best.txt`, la longueur atteint **35 ou plus dans 89 % des parties**.

Même modèle sur d'autres tailles de plateau (bonus) :

| Plateau | Longueur moyenne | Longueur >= 7 | Longueur >= 35 |
|---|---|---|---|
| 8 x 8 | 37.5 | 100 % | 69 % |
| 10 x 10 | 49.0 | 100 % | 89 % |
| 12 x 12 | 60.8 | 100 % | 94 % |
| 15 x 15 | 80.2 | 100 % | 98 % |

Le meilleur modèle a été obtenu ainsi (10 entraînements avec des seeds
différentes, puis le meilleur a été gardé après une nouvelle évaluation) :

```bash
./snake -sessions 60000 -visual off -seed 2 -eval-every 1000 \
        -save-best models/best.txt
```

Note : une session s'arrête aussi si le serpent passe `3 x taille²` coups
(300 en 10x10) sans manger de pomme. Sans cette sécurité, un agent qui
n'apprend plus (`-dontlearn`) peut tourner en rond à l'infini. Elle se
désactive avec `-starve 0`.

## Bonus

- **Longueur** : voir le tableau ci-dessus.
- **Interface** : lobby de configuration (modèle, sessions, taille, vitesse,
  apprentissage, pas à pas, sauvegarde), panneau de statistiques avec la vision
  dessinée, écran *game over* et écran de résultats avec graphique.
- **Taille du plateau** : `-size N` (5 à 30), le même modèle fonctionne car le
  state ne dépend pas de la taille.

## Norme

```bash
flake8 . snake
```

## Correction : point par point

| Point de la grille | Commande / où regarder |
|---|---|
| Norme | `flake8 . snake` |
| Part 1 Board | `./snake -sessions 3` (nouveau modèle) puis `./snake -load models/best.txt -dontlearn -sessions 3` ; règles dans `Board.step` (`src/board.py`) |
| Part 2 State | vision en croix dans le terminal à chaque coup ; l'agent ne reçoit que `state` (`Game.play_session`, `get_state` dans `src/interpreter.py`) |
| Part 3 Action | `-> UP` / `-> LEFT`... affiché dans le terminal après chaque vision |
| Part 4 Rewards | `./snake -load models/1000sess.txt -sessions 5` (le serpent apprend et mange des pommes) ; valeurs dans `DEFAULT_REWARDS` |
| Part 5 Q-learning | `Agent.update` (formule) et `Agent.choose_action` (epsilon : coups au hasard) dans `src/agent.py` |
| Features | `./snake -sessions 10 -save models/test.txt -visual off`, `-load`, `-dontlearn`, `-step-by-step`, modèles 1/10/100 dans `models/` |
| Testing trained models | `./snake -load models/best.txt -sessions 10 -dontlearn -visual off` (longueur >= 10 dans 100 % des sessions) |
| Bonus longueur | même commande (longueur >= 35 dans ~89 % des sessions) |
| Bonus interface | `./snake -load models/best.txt -dontlearn -sessions 5` : lobby, jeu, game over, résultats |
| Bonus taille | `./snake -load models/best.txt -dontlearn -sessions 5 -size 8` puis `-size 15` |
