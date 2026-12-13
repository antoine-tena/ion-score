# ion-score#T-99 · Open source done right: contributing, conduct, security policy, issue forms
- **Type**: improvement
- **Priority**: 🟡 normal
- **Status**: todo
- **Opened**: 2026-10-25
- **Effort**: L · **Owner**: — · **Due**: —
- **Touches**: backend ion_score (rules/docs-tracking, detectors); migration no; API contract no; front —
- **Origin**: formerly ion-repo#T-295 (ion-repo v0.6.59, "Open source done right"); kiln score ideas of 24 October 2026 (Community), made a ticket on 25 October 2026 at
  antoine's request

Planned in ion-repo's v0.6.59, "Open source done right": A licence that says the same everywhere, notices kept,
contributing, conduct and security policies, issue forms, sponsors, the OpenSSF badge.

For the open-source profile; ion-repo's own vitrine (CONTRIBUTING, Code of Conduct, SECURITY, templates,
FUNDING with ion-repo#T-119) is the reference example.

Rule notation: the detector's rung (`L0` to `L7`; `≈` when Claude confirms), `fix S` when a
converter closes the gap or `fix J` when it takes judgment, then the radar level it enters at. Each
rule ships with its passing and failing examples.

- [ ] **CM01** `CONTRIBUTING`: setup, tests and the pull-request flow written down. L0 · fix S ·
  adopt (open source).
- [ ] **CM02** `CODE-OF-CONDUCT`: the Contributor Covenant or an equivalent, with a contact. L0 ·
  fix S · adopt (open source).
- [ ] **CM03** `SECURITY-POLICY`: `SECURITY.md` with a private reporting channel; private
  vulnerability reporting on (L6). L0 · fix S · adopt.
- [ ] **CM04** `ISSUE-FORMS`: issue forms for bugs and requests, a pull-request template. L0 · fix S
  · trial.
- [ ] **CM05** `FUNDING`: `FUNDING.yml` when the maintainers accept sponsors. L0 · fix S · assess.
- [ ] **CM06** `GOOD-FIRST-ISSUES`: a few labelled issues open (L6, `/repo:good-first-issues`). L6 ·
  fix J · assess.
- [ ] **CM07** `RESPONSE-TIME`: median time to a first answer on issues and pull requests (L6). L6 ·
  ratchet · assess.
- [ ] **CM10** `OPENSSF-BADGE`: the OpenSSF Best Practices badge, read with `--online`. L6 · fix J ·
  assess.
