# ADR 006 : déployer l'image publiée, le modèle à part

Date : 16/12/2026 · Auteurs : Imane Mekkaoui

## Contexte

MaintAI doit tourner sur un PC qui n'a pas le code source ni Python, seulement Docker. Il faut pouvoir changer de version, et revenir à la précédente, sans reconstruire l'image sur place.

## Options étudiées

1. Construire l'image sur le PC de déploiement, à partir du dépôt. Avantage : un seul geste, `docker compose up --build`. Inconvénient : il faut Git et le code source sur cette machine, et il n'y a pas de version numérotée à laquelle revenir.
2. Publier l'image sur ghcr.io lors d'un tag `v*`, et monter le modèle en volume. Avantage : le PC ne télécharge qu'une image déjà construite par la CI ; le retour arrière est un changement de tag. Inconvénient : deux livraisons à coordonner, l'image et l'artefact `maintai-modele` (`models/`, `data/sensors.csv`).
3. Mettre le modèle dans l'image. Avantage : un seul objet à déployer. Inconvénient : chaque réentraînement reconstruit l'image, et le modèle n'est plus remplaçable sans republier.

## Décision

L'option 2. Le job `image` construit l'image et ne la publie que pour un tag `v*` (`ghcr.io/imane-mekkaoui/maintai:v0.5.1`, puis `v0.5.2`). Le PC de déploiement a `compose.yaml`, un `.env` (jamais dans Git) et l'artefact de la CI. `MAINTAI_IMAGE` choisit l'image ; `models/` et `data/` sont montés en volumes, en lecture seule pour le modèle et les données. Pour revenir en arrière, on remet l'ancien tag dans `MAINTAI_IMAGE`, puis `docker compose up -d`. Au TP, le passage `v0.5.1` → `v0.5.2` → `v0.5.1` a rétabli la version 0.5.0 dans `/docs`.

## Conséquences

Le déploiement ne dépend plus du code source. Chaque tag `v*` reste téléchargeable, donc le retour arrière ne reconstruit rien : `v0.5.1` était déjà sur le PC et le second démarrage a pris 8,1 s, contre 60,6 s pour le premier téléchargement de `v0.5.2`.

Le modèle et les données doivent arriver en même temps que l'image, sinon l'API démarre avec `model_loaded` à faux. `/docs` affiche `__version__` du paquet, pas le tag : `v0.5.1` montrait 0.5.0 tant que le paquet n'avait pas été incrémenté. La clé API reste dans `.env` sur le PC. La surveillance ne change pas : `/health`, le journal et `/stats`, puis `python -m maintai.drift` dans le conteneur.
