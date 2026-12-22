# ion-score#T-52 · oxlint or Biome mapped, barrel files counted
- **Type**: improvement
- **Priority**: 🟡 normal
- **Status**: todo
- **Opened**: 2026-10-25
- **Effort**: S · **Owner**: — · **Due**: —
- **Touches**: backend ion_score (rules/code-standards, detectors); migration no; API contract no; front —
- **Origin**: formerly ion-repo#T-245 (ion-repo v0.6.31, "Code standards from the syntax tree"); kiln score ideas of 24 October 2026 (Mature tools as detectors, Structure), made a
  ticket on 25 October 2026 at antoine's request

Planned in ion-repo's v0.6.31, "Code standards from the syntax tree": What a regex can't tell: modern Vue,
explicit imports, floating promises, debug prints, TODOs without a ticket, barrel files, with oxlint
or Biome where they decide.

Rule notation: the detector's rung (`L0` to `L7`; `≈` when Claude confirms), `fix S` when a
converter closes the gap or `fix J` when it takes judgment, then the radar level it enters at. Each
rule ships with its passing and failing examples.

- [ ] **F07** oxlint or Biome for JS/TS rules (no-eval, eqeqeq, no-debugger, accessibility) as
  native binaries (ion-repo#T-144 measures them).
- [ ] **ST12** `NO-BARREL-FILES`: no `index.ts` re-exporting a whole folder (slower bundles and
  tests, one more hop for Claude). L2 · fix J · assess.

Measured on 22 December 2026 (ion-repo#T-359; ion-repo `docs/_archive/2026-12-22-engines-weighed/`, section 4): on nuxt, `NO-ANY` finds 961
lines, oxlint's `no-explicit-any` 1,675, 940 shared. Ours misses 735 (`any[]`, `Record<string, any>`)
and flags 21 in strings and comments; oxlint 0.22 s, ours 0.71 s.
- [ ] `NO-ANY` by oxlint: `any[]` and `Record<string, any>` found, `any` in a string or a comment not.
