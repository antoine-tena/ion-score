# ion-score#T-41 · The scored CI rules read from the CI model
- **Type**: improvement
- **Priority**: 🟡 normal
- **Status**: todo
- **Opened**: 2026-10-25
- **Effort**: M · **Owner**: — · **Due**: —
- **Touches**: backend ion_score (rules/ci-cd, facts, detectors); migration no; API contract no; front —
- **Origin**: formerly ion-repo#T-231 (ion-repo v0.6.21, "One CI model, any workflow"); kiln score ideas of 24 October 2026 (CI/CD), made a ticket on 25 October 2026 at
  antoine's request

Planned in ion-repo's v0.6.21, "One CI model, any workflow": Jobs, steps, triggers and permissions extracted
once; `make test` resolved into what it runs; zizmor and actionlint as detectors; the scored CI
rules read from that model.

Rule notation: the detector's rung (`L0` to `L7`; `≈` when Claude confirms), `fix S` when a
converter closes the gap or `fix J` when it takes judgment, then the radar level it enters at. Each
rule ships with its passing and failing examples.

- [ ] **CI01** `CI-PRESENT` (scored): "every change is checked before it ships" (decision 6): fast
  checks at each commit and the whole CI before each release, on the forge or on the machine with
  its verdict kept (`ion repo ci`), or a CI on every pull request; read from any CI (C) with its
  triggers. With profiles (ion-repo#T-39), company and enterprise ask for CI on every pull request.
- [ ] **CI02** `LINT-IN-CI` (scored): lint commands read per component from any CI, as for
  `TESTS-IN-CI` (TE), through `make`, `just`, `task`, `nox`, `tox` and package scripts.
- [ ] **CI03** `WORKFLOW-INJECTION` (scored): zizmor's template-injection audit (F) instead of one
  regex; an expression passed through `env:` passes.
- [ ] **CI04** `WORKFLOW-PERMISSIONS` (scored): `write-all`, and a job's `contents: write` with no
  step that writes, flagged.
- [ ] **CI05** `PULL-REQUEST-TARGET` (scored): flagged when the workflow checks out or runs the pull
  request's head; `workflow_run` with downloaded artifacts too (zizmor's dangerous-triggers).

Measured on 22 December 2026 (ion-repo#T-359; ion-repo `docs/_archive/2026-12-22-engines-weighed/`, section 4, and section 5), for the workflow rules:
- [ ] `PINNED-ACTIONS`, `PULL-REQUEST-TARGET`, `WORKFLOW-PERMISSIONS` and `WORKFLOW-INJECTION` by
  zizmor. It finds what ours finds on django (66 and 3) and more: permissions 5 on django, 2 on nuxt,
  2 on saleor; injections 10 and 23, low severity. The threshold for low-severity
  `template-injection` is chosen here.
- [ ] A `zizmor: ignore` with its reason is honoured (4 on nuxt that ours flags).
- [ ] `WORKFLOW-INJECTION`'s converter by `zizmor --fix`, which also covers inputs and `ref_name`.
- [ ] Bug, in ours (`move_to_env`) and in zizmor's fix: an expression inside single quotes or a quoted
  heredoc is broken, the script then prints the variable's name. The test first; these cases are
  left as they are and reported.
