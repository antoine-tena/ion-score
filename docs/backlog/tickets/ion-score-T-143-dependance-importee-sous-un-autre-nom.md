# ion-score#T-143 · Ne plus retirer une dépendance importée sous un autre nom
- **Type**: bug
- **Priority**: 🟠 important
- **Status**: todo
- **Opened**: 2026-12-13
- **Effort**: S · **Owner**: — · **Due**: —
- **Session**: claude sonnet medium · agy gemini-4-hydrogen medium
- **Touches**: backend compressor ; migration non ; contrat d'API non ; front aucun
- **Origin**: `/repo:prune` sur SteamLens (Django), 2026-12-13

`ion repo fix --rule UNUSED-DEPENDENCIES --dry-run` propose de retirer `djangorestframework`, sur
lequel repose toute l'API (`rest_framework` dans `INSTALLED_APPS` et dans les imports). La preuve
passe, parce que `drf-spectacular` dépend de lui et le réinstalle : la dépendance directe
disparaîtrait du manifeste alors que le code l'importe.

Cause : le paquet s'importe sous un autre nom (`rest_framework`). `uvx deptry` tourne hors de
l'environnement du projet, et `_guard_dependencies` ne cherche que le nom du paquet
(`djangorestframework`) dans les fichiers. Même confusion pour `django-cors-headers`
(`corsheaders`), `django-environ` (`environ`), `django-filter` (`django_filters`) et
`scikit-learn` (`sklearn`) : signalés à tort, gardés seulement parce que la preuve échoue.

- [ ] Reproduire par un test : un paquet importé sous un autre nom, et requis aussi par une autre dépendance.
- [ ] Lire les noms d'import réels dans le `.venv` du projet (`top_level.txt` ou `RECORD` du `dist-info`) et garder tout paquet dont un de ces noms apparaît dans le code.
- [ ] Sans `.venv` : ne pas proposer un retrait qu'on ne peut pas vérifier, ou le dire.

## Files
- `backend/ion_score/compressor/candidates.py` — edit (`_guard_dependencies`, `python_dependencies` ; `_plugins` lit déjà les `dist-info`)
- `backend/tests/test_fix.py` — test
- `backend/ion_score/rules/supply-chain/UNUSED-DEPENDENCIES.toml` — source of truth (règle à l'essai)

## Done when
Le test échoue avant la correction et passe après, et l'essai à blanc sur SteamLens ne propose plus
de retirer `djangorestframework`.
