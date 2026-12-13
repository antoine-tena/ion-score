# ion-score#T-03 · Ramener sous 300 lignes les douze fichiers venus de ion-repo
- **Type**: improvement
- **Priority**: 🟡 normal
- **Status**: todo
- **Opened**: 2026-11-02
- **Effort**: M · **Owner**: — · **Due**: —
- **Touches**: backend ion_score (detectors, score, fix, compressor, fixers, ui, tests); migration no; API contract no; front —
- **Origin**: arrivée de la grille ; budget [FILE-SIZE] de `charter.toml` monté de 0 à 12

`detectors.py`, `score.py`, `fix.py`, `compressor/candidates.py`, `fixers/containers.py`,
`fixers/ci.py`, `fixers/workflows.py`, `ui.py` et les tests `test_fix.py`, `test_grid.py`,
`test_compressor.py`, `test_score.py` : un paquet par module qui grossit, le budget baissé dans
le commit qui en règle un.
