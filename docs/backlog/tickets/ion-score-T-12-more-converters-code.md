# ion-score#T-12 · More converters: the code
- **Type**: improvement
- **Priority**: 🟡 normal
- **Status**: todo
- **Opened**: 2026-10-24
- **Effort**: M · **Owner**: @antoine-tena · **Due**: —
- **Touches**: backend ion_score (fixers, fix); migration no; API contract no; front —
- **Origin**: formerly ion-repo#T-174 (ion-repo v0.5.10, "`kiln fix`: more gaps closed, faster, from scripts"); review of `ion-score fix` asked by antoine, 24 October 2026

The second half of ion-repo#T-173: rules on the code itself, each change proven by the repo's tests.
- [ ] NOQA-CODES and TYPE-IGNORE-CODES: ruff or mypy run, the code of each error read and
  written into the bare comment.
- [ ] JS-LINTER: a minimal flat ESLint config, as `add_ruff` does for Python.
- [ ] HEALTH-PROBES: a `HEALTHCHECK` in the `Dockerfile` when the port and the route are
  obvious, left to judgment otherwise.
- [ ] BARE-EXCEPT: `except:` → `except Exception:`, kept only when the tests stay green.
