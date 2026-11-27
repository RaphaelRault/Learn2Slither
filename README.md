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
./snake                                                  # menu des démos (interface graphique)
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
| `-menu` | ouvre le menu des démos (automatique quand `./snake` est lancé sans option) |
| `-quiet` / `-verbose` | cache / force l'affichage de la vision dans le terminal |
| `-eval-every N -save-best FILE` | toutes les N sessions, teste le modèle sans apprendre et garde le meilleur |
| `-starve N` | fin de session après N coups sans manger (défaut 3 x taille², 0 = jamais) |
| `-seed N` | parties reproductibles |

Touches dans la fenêtre : `ESPACE` coup suivant, `S` mode pas à pas,
`P` pause, `+`/`-` vitesse, `T` change le style graphique (Classique, Feu,
Néon / Arcade), `F11` plein écran,
`ESC` retour au menu. La fenêtre s'ouvre en 1024 x 700 (plus petite
si l'écran ne suffit pas) et peut être redimensionnée : le jeu est dessiné en
1024 x 700 puis mis à l'échelle en gardant ses proportions. Fermer la fenêtre quitte le
programme (le modèle est quand même sauvegardé si `-save` est donné).

### Menu des démos

`./snake` sans option ouvre un menu en carrousel, comme l'écran de sélection
d'une borne d'arcade (GAUCHE/DROITE ou souris, ENTRÉE pour lancer). Chaque
carte affiche une démo de la correction, la case de la grille concernée et la
commande équivalente :

| Entrée | Ce qu'elle montre |
|---|---|
| Partie personnalisée | panneau de configuration (modèle, sessions, taille, vitesse, apprentissage, pas à pas, sauvegarde) |
| Jouer toi-même | c'est toi qui diriges le serpent (flèches ou ZQSD), mêmes règles ; l'agent n'est pas utilisé |
| Meilleur modèle | `best.txt`, 10 sessions sans apprendre |
| Pas à pas | une session coup par coup, vision et action dans le terminal |
| Apprentissage depuis zéro | Q-table vide : exploration, coups au hasard |
| Entraînement qui mange | le modèle 10 000 sessions continue d'apprendre et mange des pommes |
| Modèle 100 sessions | modèle peu entraîné, sans apprendre |
| Plateau 8 x 8 / 15 x 15 | bonus taille, même modèle |
| Entraînement en direct | mur de 25 écrans : 25 parties en parallèle qui partagent une seule Q-table vide, courbe d'apprentissage en direct |
| Mur : meilleur modèle | les 25 écrans avec `best.txt`, sans apprendre |
| Progression des modèles | chaque modèle de `models/` joue 100 sessions, graphique comparatif |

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
| `src/display.py` | Affichage pygame (fenêtre redimensionnable et plein écran, dessin en 1024 x 700 indépendant de la taille du plateau, icône de fenêtre dessinée en code, 3 styles : « Classique » par défaut, « Feu » et « Néon / Arcade ») : menu en carrousel, lobby, plateau, panneau de stats, résultats, progression des modèles, mur d'écrans |
| `src/demos.py` | Les entrées du menu (chaque démo = un jeu d'options, comme la ligne de commande) |
| `src/navigation.py` | Les événements de navigation : fermer la fenêtre, revenir au menu |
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
`010W|000W|100S|000W` : en haut une pomme verte visible, en bas le corps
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
| mourir (mur, corps, longueur 0, boucle, trop longtemps sans manger) | `-100` |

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

Dans `models/`, évalués sur 1000 parties avec `-dontlearn`, plateau 10x10.
La longueur est celle **en fin de session**, comme dans la grille de correction.

| Modèle | Sessions | États appris | Epsilon final | Longueur moyenne | Max | >= 10 | >= 35 |
|---|---|---|---|---|---|---|---|
| `1sess.txt` | 1 | 1 | 1.000 | 3.0 | 4 | 0 % | 0 % |
| `10sess.txt` | 10 | 17 | 0.995 | 3.0 | 5 | 0 % | 0 % |
| `100sess.txt` | 100 | 52 | 0.951 | 3.5 | 7 | 0 % | 0 % |
| `1000sess.txt` | 1 000 | 143 | 0.606 | 4.8 | 11 | 1 % | 0 % |
| `10000sess.txt` | 10 000 | 940 | 0.007 | 23.7 | 47 | 92 % | 16 % |
| **`best.txt`** | 56 000 | 1 602 | 0.001 | **48.7** | **79** | **99.7 %** | **90.7 %** |

Les premiers modèles sont faibles : avec epsilon encore proche de 1, presque
tous leurs coups d'entraînement étaient joués au hasard. C'est la progression
attendue par le sujet.

Même `best.txt` sur d'autres tailles de plateau (bonus) :

| Plateau | Longueur moyenne | Max | >= 7 | >= 35 |
|---|---|---|---|---|
| 8 x 8 | 37.1 | 60 | 99.7 % | 68 % |
| 10 x 10 | 48.7 | 79 | 99.7 % | 91 % |
| 12 x 12 | 62.1 | 96 | 99.9 % | 96 % |
| 15 x 15 | 78.4 | 128 | 99.8 % | 97 % |

### Comment `best.txt` a été obtenu

10 entraînements de 60 000 sessions avec des seeds différentes, en gardant à
chaque fois le meilleur checkpoint (`-eval-every 1000 -save-best`), puis
chaque checkpoint a été réévalué sur 1000 nouvelles parties :

```bash
./snake -sessions 60000 -visual off -seed 2 -eval-every 1000 \
        -save-best models/best.txt
```

`best.txt` a été entraîné **avant** l'ajout de la règle `loop` (voir
ci-dessous). Après l'ajout de la règle, les 10 entraînements ont été refaits :
le meilleur nouveau modèle atteint 46.8 de moyenne et 87 % de parties >= 35,
contre 48.7 et 91 % pour `best.txt` réévalué avec la nouvelle règle. `best.txt`
a donc été gardé. Les modèles 1 à 10 000 sessions ont été réentraînés avec la
règle (seed 42).

### Les boucles

Le state n'a pas de mémoire : quand aucune pomme n'est alignée avec la tête,
le serpent peut repasser éternellement par le même circuit. Deux règles du
plateau (`Board.step`) arrêtent alors la session, comptée comme une mort
(`-100`) :

- **`loop`** : le serpent revient **exactement** dans une position déjà
  occupée depuis la dernière pomme (mêmes cases, mêmes pommes). Il tourne en
  rond, la session s'arrête tout de suite ;
- **`starved`** : sécurité supplémentaire, `3 x taille²` coups (300 en 10x10)
  sans manger. Elle se désactive avec `-starve 0`.

Punir les boucles améliore aussi l'apprentissage : avec cette règle, le
modèle de 10 000 sessions est passé de 8 à 24 de longueur moyenne, et de 87 %
à 2 % de parties qui bouclent.

## Bonus

- **Longueur** : voir le tableau ci-dessus.
- **Interface** : menu des démos (souris ou clavier), mur de 25 parties en
  parallèle pour voir l'apprentissage en direct, lobby de configuration
  (modèle, sessions, taille, vitesse, apprentissage, pas à pas, sauvegarde),
  panneau de statistiques avec la vision dessinée, écran *game over*, écran de
  résultats avec graphique et écran de progression qui compare tous les modèles.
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
| Part 4 Rewards | `./snake -load models/10000sess.txt -sessions 5` (le serpent apprend et mange des pommes) ; valeurs dans `DEFAULT_REWARDS` |
| Part 5 Q-learning | `Agent.update` (formule) et `Agent.choose_action` (epsilon : coups au hasard) dans `src/agent.py` |
| Features | `./snake -sessions 10 -save models/test.txt -visual off`, `-load`, `-dontlearn`, `-step-by-step`, modèles 1/10/100 dans `models/` |
| Testing trained models | `./snake -load models/best.txt -sessions 10 -dontlearn -visual off` (longueur finale >= 10 dans 99.7 % des sessions) |
| Bonus longueur | même commande (longueur >= 35 dans ~91 % des sessions) |
| Bonus interface | `./snake` : menu, puis « Meilleur modèle » (jeu, game over, résultats) et « Progression des modèles » |
| Bonus taille | `./snake -load models/best.txt -dontlearn -sessions 5 -size 8` puis `-size 15` |
