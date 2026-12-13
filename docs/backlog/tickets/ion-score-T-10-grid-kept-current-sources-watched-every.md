# ion-score#T-10 · The grid kept current: its sources watched every week
- **Type**: improvement
- **Priority**: 🟡 normal
- **Status**: todo
- **Opened**: 2026-10-17
- **Effort**: M · **Owner**: @antoine-tena · **Due**: —
- **Touches**: backend ion_score (rules, detectors); CI: .github/; migration no; API contract no; front —
- **Origin**: formerly ion-repo#T-140 (ion-repo v0.6.3, "The grid kept current: its sources watched"); vision of 17 October 2026 ("keeping this grid up to date for the whole world is
  permanent work: that is where the value is, and what an agent alone does not do")

- [ ] A weekly job in ion-score: endoflife.date, the release notes of the tools the grid names, the
  OSV advisories, the Technology Radar when a volume comes out; flagged: rules whose sources are
  more than six months old, end-of-life dates crossed, release candidates turned stable.
- [ ] One pull request to ion-score with the proposed level changes and their sources, decided by the
  doctrine (maturity, sources), never by a count.

From the kiln score ideas of 24 October 2026:
- [ ] **Q02** The weekly watch (ion-score#T-10) refreshes the bundle and flags the rules whose sources
  changed.
- [ ] **Q16** A rule whose sources nobody re-read for a year leaves the score, back to assess,
  until someone does: the watch (Q02) flags what moved, this catches what nobody looked at, so
  the grid's breadth can't rot silently and a pack nobody keeps goes quiet rather than wrong.
