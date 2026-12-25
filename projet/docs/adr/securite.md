# ADR 003 — Clé API, secrets et CORS

## Décisions
1. **Clé transmise dans l'en-tête `X-API-Key` (jamais dans l'URL)** : une URL est journalisée dans les logs serveur et l'historique navigateur.
2. **Comparaison en temps constant (`secrets.compare_digest`)**. `DELIVAI_API_KEY` donne le rôle opérateur. `DELIVAI_ADMIN_KEY` donne le rôle administrateur, nécessaire pour `POST /v1/reindex` et pour lire les documents marqués `acces: admin`.
3. **Secrets dans `.env` (hors Git) et `.env.example` commité** : évite toute fuite de clé dans l'historique Git.
4. **CORS par liste explicite dans `DELIVAI_CORS_ORIGINS` (jamais `*`)** : seules les origines web autorisées peuvent appeler l'API depuis un navigateur.