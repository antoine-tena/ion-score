# score

Le moteur de règles de la famille Ion : les règles sourcées et la note.

## Repo map

- `backend/ion_score/`: `cli.py` (`grid`, `grade`, `fix`; ion-repo builds `ion repo grid|score|fix`
  from its `add_*_arguments`/`run_*`), entry point `__main__.py`. The grid: `rules/<theme>/<ID>.toml`,
  `model.py`, `facts.py`, `detectors.py`, `forge.py` (`gh`, cached a day), `score.py`, `show.py`,
  `roadmap.py` (screen, tickets; `roadmap_command.py`: its options;
  `recipes/*.toml` + `recipe.py`: how each scored rule is closed, `context_pack.py`,
  `roadmap_plan.py`: estimates, order, batches, budget; `roadmap_render.py`: `--for-claude`,
  JSON; `roadmap_issues.py` + `forge_issues.py`; `agents_file.py`), `gap_report.py`, `badge.py`,
  `header.py`, `context_budget.py`, `fixers/` (`keepers.py`: the tool kept in pre-commit and CI),
  `fix.py` (`fix_command.py`, `fix_report.py`, `pull_request.py`: `--json`, `--pr`),
  `score_fix.py` (`score --fix`), `checks.py`, `compressor/`. A new scored rule needs its recipe.
  Ground shared
  with ion-repo, which imports it: `ui.py`, `shell.py` (`IonError` = ion-repo's `KilnError`),
  `waivers.py`, `rule_ids.py`, `tickets.py`.
- `backend/tests/`: each rule's pass/fail examples in `test_grid.py`; `conftest.py` (git config
  aside, `gh` off).
- `docs/backlog/`; `charter.toml`; `.claude/rules/ion-repo/`.
