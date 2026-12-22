# score

Le moteur de règles de la famille Ion : les règles sourcées et la note.

*Un outil de la famille Ion : les outils qui accompagnent chaque projet, de sa naissance à sa lumière.*

## Démarrage rapide

Après le clone, depuis la racine du dépôt (prérequis : [uv](https://docs.astral.sh/uv/)) :

```sh
uv tool install ion-sh && ion add repo   # une fois par poste
ion repo install
```

Puis lancer l'outil : `cd backend && uv run ion-score --help`, ou l'installer sur le poste par
`uv tool install --editable backend`. Sans le dépôt, dès sa première publication sur PyPI :
`uv tool install ion-score`.

## Équipe

- [@antoine-tena](https://github.com/antoine-tena)

## Organisation

- `backend/` : l'outil en ligne de commande `ion-score` et la grille (`backend/ion_score/rules/`,
  une règle sourcée par fichier), venue d'ion-repo avec son historique. ion-repo dépend du paquet
  `ion-score` : `ion repo grid`, `ion repo score` et `ion repo fix` appellent son code.
- [`CLAUDE.md`](CLAUDE.md) et [`.claude/rules/ion-repo/`](.claude/rules/ion-repo/) : la charte du code
  et la façon de travailler, pour les humains comme pour les agents.
- `.vscode/` : réglages et extensions recommandées, partagés par toute l'équipe.
- `plugins/score/` et `.claude-plugin/marketplace.json` : le plugin Claude Code de la
  commande, et le catalogue qui le publie.

Le projet est généré et tenu à jour par [ion-repo](https://github.com/antoine-tena/ion-repo). Changer un
paramètre (équipe, frameworks, podman…) : `ion repo set <clé>=<valeur>`, sur une branche.

## Installation

Prérequis : ceux du démarrage rapide.
`ion repo install` installe les dépendances (backend) et active les garde-fous du
commit (pre-commit, dont le refus de commiter sur `main` ou `develop`). On peut la relancer sans
risque.

## Lancer le projet

```sh
cd backend && uv run ion-score --help
uv tool install --editable backend   # depuis la racine : la commande sur tout le poste
```

- `ion-score grid [ID]` : les règles tenues pour les meilleures, avec leurs sources (`--theme`,
  `--scope`, `--level`).
- `ion-score grade [chemin]` : la note d'un dépôt face à la grille (`--json`, `--badge`, `--all`,
  `--roadmap [--write]`, `--rule ID`, `--against REF`, `--online`) ; `--fix` note, ferme
  par script ce qui peut l'être (`fix`), puis note la branche produite. `--write` crée un fichier
  par écart dans `docs/backlog/tickets/` (ou écrit dans `docs/backlog/backlog.md` tant qu'il
  existe).
- La roadmap (`ion-score grade --roadmap`) donne ce qu'aucun script ne ferme, dans l'ordre :
  les prérequis (les tests avant un changement de comportement), les écarts sûrs avant ceux à
  confirmer, puis le moins cher. Chaque écart a sa recette, son risque, ses minutes et ses jetons.
  - `--for-claude` : un paquet de contexte par écart (pourquoi, recette, exemple qui passe, les
    lieux avec cinq lignes autour, commande de preuve), compté en jetons ; `--roadmap --json` : les
    mêmes paquets en JSON. Les lieux d'un secret sont nommés, jamais cités.
  - `--budget 2h` : les écarts qui rapportent le plus de points dans une session.
  - `--write-issues` : une issue par écart sur GitHub (`gh`) ou GitLab (`glab`), montrée d'abord,
    créée sur ton oui (`--yes`, `--dry-run`). Sur un dépôt public, les failles de sécurité n'y vont
    pas ; les petits écarts d'un dépôt public sous licence sont marqués `good first issue` (trois
    ouverts au plus).
  - `--write-agents` : `docs/roadmap-agents.md`, la roadmap pour n'importe quel agent.

  Les minutes sont des estimations écrites à la main dans chaque recette ; les jetons comptent le
  paquet (caractères / 4), chaque fichier cité lu une fois, et 300 écrits par lieu. La relecture de
  la conversation à chaque tour n'est pas comptée : ces chiffres ordonnent, ils ne facturent rien.
- `ion-score fix [chemin]` : ferme par script les écarts qu'un script sait fermer, un commit par
  règle sur une branche `ion-repo/fix-<date>`, ton arbre intact. `--rule ID` (répétable, ou
  `ID,ID`) les seules règles à fermer, `--skip ID` celles à laisser ; `--dry-run` le plan et le
  diff, avec `--verify` les checks du dépôt jugent aussi chaque convertisseur sur la copie jetable ;
  `--json` le compte rendu seul sur la sortie standard (`schema`, `branch`, `before`, `after`,
  `outcomes`, `pull_request`…), la progression sur la sortie d'erreur ; `--pr` pousse la branche
  sur `origin` et ouvre (ou met à jour) sa pull request, avec le score avant et après et le
  pourquoi de chaque commit (`gh` requis, rien de non poussé n'est publié). Chaque règle dit dans
  son bloc `[fix]` comment son écart se ferme : un convertisseur, des codes ruff, ou une recette
  pour Claude ; `safety = "unsafe"` (au sens de ruff) signale un diff à relire. Après avoir fermé
  une règle, `fix` pose le hook pre-commit et l'étape de CI de l'outil qui la tient fermée (ruff,
  zizmor), seulement s'ils manquent et si l'outil passe déjà.

Ce que l'outil lit et écrit hors de son code (les noms d'avant, du temps de kiln, restent lus) :

- `waivers.toml` à la racine du dépôt noté : les dérogations (`waivers.toml` lu s'il est
  seul ; les deux présents, c'est une erreur : garder `waivers.toml`).
- `~/.cache/ion-score/` : les réglages GitHub lus (un jour) et les worktrees jetables de `fix` ;
  ceux laissés sous `~/.cache/kiln/worktrees` sont retirés.
- `.git/ion-score/fix/` : les journaux des convertisseurs défaits (`.git/kiln/fix/` lu).
- `git config ion-score.report-gaps`, `ion-score.reported-gap` : le consentement à signaler les
  manques de la grille (`kiln.*` lu).

## Vérifier le code

```sh
ion repo check
```

Ruff, mypy et pytest pour chaque projet Python, puis la charte (`charter`).

## Mettre à jour

Sur une branche dédiée, avec un arbre propre : `ion repo update` (mises à jour compatibles) ou
`ion repo update --major` (versions majeures comprises). La commande rapporte les évolutions d'ion-repo
sans écraser les modifications locales, met à jour les dépendances, puis lance les contrôles.
Avec Claude Code, le skill `/repo:update` fait tout : l'outil ion-repo, puis le dépôt.

## Suivi du travail

Ce qui reste à faire est dans [`docs/backlog/`](docs/backlog/) : `tickets/` (un fichier par
ticket), `releases/` (un fichier par version prévue), `done.md` (ceux qui sont faits), `rejected.md` (ce qui a été refusé) et `urgent.md` (ce que seul un humain peut faire).

## Contribuer

1. Créer une branche depuis `develop` : `feat/…`, `fix/…` ([BRANCHES]).
2. Respecter la charte ([`.claude/rules/ion-repo/`](.claude/rules/ion-repo/), [`CLAUDE.md`](CLAUDE.md)).
3. Fusionner la branche dans `develop` (`git merge --no-ff`, puis push), sans attendre
   d'approbation : skill `/repo:merge` avec Claude Code. Une pull request reste possible pour
   demander un avis. On ne commite jamais directement sur `main` ou `develop`.
