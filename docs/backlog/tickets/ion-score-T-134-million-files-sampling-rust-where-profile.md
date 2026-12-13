# ion-score#T-134 · A million files: sampling, Rust where a profile points, the speed published
- **Type**: improvement
- **Priority**: ⚪ background
- **Status**: todo
- **Opened**: 2026-10-25
- **Effort**: L · **Owner**: — · **Due**: —
- **Touches**: backend ion_score (score, detectors, packaging); migration no; API contract no; front —
- **Origin**: formerly ion-repo#T-334 (ion-repo v0.8.6, "A million files"); split from ion-score#T-117 on 25 October 2026 (kiln score ideas of 24 October 2026: Speed)

Planned in ion-repo's v0.8.6, "A million files": Sampling with a stated margin, Rust only where a profile
points, then the speed published as uv and ruff publish theirs.

- [ ] **J14** A resident process only if measurements demand it, as language servers do; never by
  default.
- [ ] **J15** Rust only where a profile points: the walker, glob matching and the multi-pattern scan
  are the candidates (a `ion-score-core` wheel through PyO3), or ripgrep's engine through `rg --json`
  when installed.
- [ ] **J18** Metrics sampled on huge repos with a stated margin (sizes, complexity); security rules
  always exhaustive.
- [ ] **J20** Speed published as uv and ruff publish theirs: "0.3 s on Django's own repo, 4 s on a
  million files". Speed is part of the pitch.
