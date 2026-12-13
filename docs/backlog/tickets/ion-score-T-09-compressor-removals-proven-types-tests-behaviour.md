# ion-score#T-09 · The compressor: removals proven by types, tests and behaviour
- **Type**: idea
- **Priority**: ⚪ background
- **Status**: in progress — started before ion-score#T-08's number, at antoine's request (21 October
  2026); the compressor's own dry run gives that number. Merged into develop on 22 October
  2026: `ion-score fix --rule DEAD-CODE` and `--rule UNUSED-DEPENDENCIES`, proven by the type
  checker and the tests; the behaviour comparison and the dependency replacement remain
- **Opened**: 2026-10-17
- **Effort**: L · **Owner**: @antoine-tena · **Due**: —
- **Touches**: backend ion_score (compressor, fix); migration no; API contract no; front —
- **Origin**: formerly ion-repo#T-139 (ion-repo v0.6.1, "Less code to carry"); vision of 17 October 2026, fourth pillar

No open tool removes existing code with a proof.
- [ ] `ion-score fix` removes what ion-score#T-08 found, each removal proven in steps (type checker, then
  tests, then behaviour compared); an unproven removal is not applied. Type first, compress
  after.
- [x] Never rewritten: cryptography, parsers, time zones, Unicode.
- [ ] Replacing a dependency by the part actually used comes second, after measurements: the
  most striking, and the riskiest.
