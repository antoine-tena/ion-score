# ion-score#T-01 · Reprendre de ion-repo la grille : règles, modèle, détecteurs, note
- **Type**: task
- **Priority**: 🟠 important
- **Status**: in progress — branch feat/grid-from-ion-repo, since 2026-11-02
- **Opened**: 2026-10-30
- **Effort**: L · **Owner**: — · **Due**: —
- **Touches**: backend ion_score (all modules), packaging; migration no; API contract no; front —
- **Origin**: décision d'antoine du 2026-10-30, répartir ce que ion-repo porte hors de son métier ;
  la carte de la famille dit déjà « ion-score : règles sourcées et note, aujourd'hui la grille de ion-repo »

Décision d'antoine du 2026-11-02 : toute la grille vient (correctifs, roadmap, rapport d'écarts
compris) ; ion-repo dépend du paquet `ion-score`, sans sous-processus, et en importe aussi le socle
commun (`ui`, `shell`, `waivers`, `rule_ids`).

- [x] La grille entière dans `backend/ion_score/`, historique gardé (git filter-repo), ses tests.
- [x] `ion repo grid|score|fix` appellent `ion_score.cli` ; `ion-score grid|grade|fix` en propre.
- [x] Une seule source pour les ID de règles (`rule_ids.py`), lue par le `charter` de ion-repo.
- [ ] Le contrat entre ion-score et ion-repo écrit (`docs/contract.md`, comme ion-render), versionné.
- [x] ion-score sur PyPI (`ion-score`) et public **avant la prochaine release de ion-repo** : ion-repo
  est public, sa CI ne lit pas un dépôt privé (dépendance git en attendant PyPI). Public, 0.1.2 sur
  PyPI le 2026-11-03 (noms sans kiln, `waivers_path`).
- [x] Mesuré : même note, règle par règle, avant et après, sur les repos d'entraînement (2026-11-02, quatre copies : identiques).

Côté ion-repo : ion-repo#T-393.
