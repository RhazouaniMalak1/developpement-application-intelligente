# ADR 005 : une image Docker pour le code, le modèle monté au lancement

Date : 09/12/2026 · Auteurs : Malak Rhazouani (groupe G1)

## Contexte
MaintAI (API FastAPI et interface Streamlit) doit tourner à l'identique sur n'importe quelle machine, sans dépendre du Python installé sur le PC. Le modèle `model.joblib` doit être chargé par la même version de scikit-learn que celle qui l'a écrit (1.8.0, TP4), et la clé API ne doit jamais être publiée.

## Options étudiées
1. **Le modèle dans l'image** (`COPY models`) : une seule chose à livrer, l'image démarre seule. Mais chaque nouveau modèle oblige à reconstruire et redistribuer l'image (plus d'1 Go), et l'image mélange le code et un artefact produit par l'entraînement.
2. **L'image contient le code et les bibliothèques, le modèle est monté au lancement** (volume `./models:/app/models:ro`) : on change de modèle sans reconstruire, l'image reste la même entre deux entraînements. Mais il faut livrer deux choses (l'image et le dossier `models/`), et un oubli du volume donne une API qui démarre sans modèle (`model_loaded: false`, puis 503).
3. **Une image par service** (une pour l'API, une pour Streamlit) : des images plus petites, mais deux Dockerfiles et deux builds à maintenir pour un code partagé (`maintai/`).

## Décision
Option 2, avec une seule image `maintai:0.4.0` (base `python:3.11-slim`, bibliothèques figées dans `requirements-docker.txt`, sans mlflow, dvc ni pytest) utilisée par les deux services de `compose.yaml` avec deux commandes différentes. Le modèle et les données arrivent par des volumes en lecture seule, la clé par `env_file: .env` : la raison principale est que le modèle change à chaque entraînement (TP5) alors que le code change rarement.

## Conséquences
- Changer de modèle : relancer `python -m maintai.train` puis `docker compose restart api`, sans rebuild.
- Grâce à l'ordre du Dockerfile (bibliothèques avant le code), une modification du code se reconstruit en quelques secondes (5,5 s contre 222 s).
- À surveiller : la version de scikit-learn de l'image doit rester celle qui a entraîné le modèle ; `/health` doit renvoyer `model_loaded: true` après chaque déploiement (sinon le volume manque).
- L'image (1,13 Go sur disque) contient Streamlit même pour l'API : acceptable tant qu'une seule image simplifie le travail.
