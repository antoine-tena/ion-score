# ion-score#T-6 · Ne pas noter un dépôt sans code comme du code
- **Type**: bug
- **Priority**: 🟡 normal
- **Status**: todo
- **Opened**: 2026-12-10
- **Effort**: S · **Owner**: — · **Due**: —
- **Session**: claude sonnet medium · agy gemini-4-hydrogen medium
- **Touches**: backend ion_score (facts, score, rules) ; migration no ; API contract no ; front —
- **Origin**: constat du 2026-12-10 sur `ion-design`, reproduit le même jour

Un dépôt sans code (plugin Claude Code fait de Markdown, `backend` et `frontend` à `none`) se voit
réclamer `CI-PRESENT`, `DEPENDENCY-UPDATES`, `VULNERABILITY-AUDIT` et `TESTS-PRESENT` : leurs
`applies` sont vides. Depuis `plugin_root` (ion-repo, 5fa7f46), un tel dépôt n'a volontairement ni
`ci.yml` ni `dependabot.yml` (secrets scannés par pre-commit et `ion repo ci`).

Reproduire : `cd backend && uv run ion-score grade ../../../design/ion-design` (chemin depuis
l'arbre principal). Sur `ion-design` d02df4a : 64/100, « versions 0 », 7 règles sur 11, les quatre
échecs étant les règles ci-dessus.

- [ ] Un fait `code` dans `facts.py` (et `KNOWN_FACTS`), vrai si un fichier suivi est :
  - une source : `.py .js .mjs .cjs .jsx .ts .tsx .vue .astro .html .css .rs .go .java .kt .cs .fs
    .php .rb .swift .dart .ex .exs .c .cpp .sh` ;
  - ou un manifeste : `pyproject.toml`, `setup.py`, `requirements*.txt`, `package.json`,
    `Cargo.toml`, `go.mod`, `pom.xml`, `build.gradle(.kts)`, `Gemfile`, `composer.json`,
    `mix.exs`, `pubspec.yaml`, `Package.swift` ;
  - ou un conteneur ou un workflow (ce que les faits `containers` et `github-actions` voient déjà).
- [ ] `applies = ["code"]` sur les quatre règles ; les autres ne changent pas.
- [ ] Tests : un dépôt de Markdown, JSON, YAML de pre-commit et TSV ne liste aucune des quatre ; un
  dépôt avec le seul `hooks/run.sh` les liste ; un dépôt avec le seul `Containerfile` aussi.

## Files
- `backend/ion_score/facts.py` — edit
- `backend/ion_score/rules/ci-cd/CI-PRESENT.toml` — edit
- `backend/ion_score/rules/supply-chain/DEPENDENCY-UPDATES.toml` — edit
- `backend/ion_score/rules/supply-chain/VULNERABILITY-AUDIT.toml` — edit
- `backend/ion_score/rules/tests/TESTS-PRESENT.toml` — edit
- `backend/ion_score/score.py` — source of truth (`UNCOVERED` : les manifestes des autres langages)
- `backend/tests/test_score.py` — test (à étendre)
- `backend/tests/test_grid.py`, `backend/tests/test_fix.py` — test (leurs exemples des quatre
  règles doivent rester verts)

## Done when
`ion repo check` vert ; `ion-score grade` sur `ion-design` ne liste plus les quatre règles et donne
100/100. `ion repo score` ne le verra qu'après une release d'ion-score.
