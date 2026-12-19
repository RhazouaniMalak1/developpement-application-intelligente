# ADR 006 — Intégration continue, déploiement et rollback

## Décisions
1. **CI GitHub Actions (`.github/workflows/ci.yml`)** : à chaque push sur `main` ou pull request, exécute `ruff check`, `delivai.dataset`, `delivai.train`, `pytest` (40 tests) et `docker build`.
2. **Publication sur tag `v*`** : l'image n'est publiée sur `ghcr.io` qu'après un tag de version validé (`v0.1.0`), accompagnée de l'artefact `delivai-modele`.
3. **Retour arrière (rollback)** : il suffit de changer le tag de l'image dans `compose.yaml` ou `.env` et de relancer `docker compose up -d`.