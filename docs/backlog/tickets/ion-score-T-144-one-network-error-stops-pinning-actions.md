# ion-score#T-144 · One network error stops the whole pinning of actions
- **Type**: bug
- **Priority**: 🟡 normal
- **Status**: todo
- **Opened**: 2026-12-22
- **Effort**: XS · **Owner**: — · **Due**: —
- **Session**: Sonnet low
- **Touches**: backend ion_score (fixers/ci.py, fixers/resolve.py); migration no; API contract no; front —
- **Origin**: ion-repo#T-359, 22 December 2026 (ion-repo
  `docs/_archive/2026-12-22-engines-weighed/`, section 5): our converter kept over pinact, this
  defect found on the way

`PINNED-ACTIONS`' converter (`pin_actions`) resolves each action by `git ls-remote`; the first that
fails to answer raises, and none of the others is pinned.

- [ ] A failing test first: two actions, one whose resolution fails.
- [ ] The action that failed is left as it is and named in the outcome's note, the others are pinned.
