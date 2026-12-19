# ADR 005 — Conteneurisation Docker et volumes

## Décisions
1. **Modèle, index RAG, données et secrets hors de l'image** : ils sont montés au lancement (`-v ./models:/app/models:ro`, `./index:/app/index`, `./data:/app/data:ro`, `env_file: .env`). Ainsi, ré-entraîner un modèle ou changer la clé API ne nécessite pas de reconstruire l'image Docker.
2. **`.dockerignore` strict** : exclut `.venv/`, `.env`, `models/`, `data/`, `index/`, `mlflow.db`, `tests/` et `.git/` pour garder une image légère et sans fuite de secrets.
3. **Réseau Docker Compose** : `ui` appelle `http://api:8000` (nom du service Compose, pas `localhost`), configuré via `DELIVAI_API_URL`.