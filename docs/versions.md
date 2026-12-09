# Versions de la pile

Une version par composant, la même partout où elle est déclarée : Containerfiles, compose, CI,
`.nvmrc`, `.python-version`, `engines`. Ce tableau est la référence à lire avant de répondre
« quelle version tourne ? ».

**Monter une version** : changer toutes ses sources **et** ce tableau dans le même commit.
`charter versions` compare les sources entre elles et avec ce tableau ; il tourne avant chaque
commit (crochet `versions` de `.pre-commit-config.yaml`) et en CI (job `charter`). Un écart fait
échouer les deux. Le tableau retient la version majeure (majeure.mineure pour Python) : une montée
mineure de Dependabot passe sans le toucher.

| Composant | Version |
|---|---|
| Python | 3.14 |
