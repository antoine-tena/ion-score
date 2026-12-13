# ion-score#T-07 · Community grid packs from any git repo
- **Type**: idea
- **Priority**: ⚪ background
- **Status**: todo
- **Opened**: 2026-10-16
- **Effort**: L · **Owner**: @antoine-tena · **Due**: —
- **Touches**: backend ion_score (model, cli, score); migration no; API contract no; front —
- **Origin**: formerly ion-repo#T-69 (ion-repo v1.0.0, "The grid others build on"); growth review, 16 October 2026; rewritten 17 October 2026: the community modules
  of v1.0.0 are grid packs

An ecosystem is what turns a tool into a project people star and contribute to.
- [ ] `ion-score grid add github:someone/ion-score-grid-fastapi`: rules for a stack or a domain ion-score does
  not cover, in the format of ion-repo#T-123, scored like ion-score's own, with a trust prompt that shows what
  their detectors and fixers run.
- [ ] An index of reviewed packs in ion-score; an author kit (template, contract tests, a workflow
  that tests the pack against each ion-score release).

From the kiln score ideas of 24 October 2026:
- [ ] **B23** Ecosystem packs written as data and proven by examples, so the community (ion-score#T-07) adds
  one without touching ion-score's code.
- [ ] **R02** Packs from any git repo (ion-score#T-07), pinned by SHA, behind a trust prompt that shows what
  their detectors run; declarative detectors only unless trusted (a Python check is code execution).
