# ADR 006 : déployer MaintAI depuis une image publiée par la CI

Date : 16/12/2026 · Auteurs : Malak Rhazouani

## Contexte
MaintAI doit tourner sur un PC de déploiement qui n'a ni Python, ni le code source, ni Git. Il faut un moyen simple et reproductible d'y installer une version précise, et de revenir à la précédente en cas de problème.

## Options étudiées
1. Copier le code et installer Python sur le PC (`pip install`, `uvicorn` à la main). Avantage : rien à publier. Inconvénients : dépendances différentes d'un PC à l'autre, installation longue, retour arrière manuel et risqué.
2. Construire l'image Docker sur le PC de déploiement. Avantage : pas de registre. Inconvénients : il faut le code source et le temps de construction sur place, et rien ne garantit que l'image correspond à un commit testé.
3. Laisser la CI publier une image versionnée sur ghcr.io à chaque tag `v*`, et livrer le modèle comme artefact du run. Avantages : l'image publiée est celle qui a passé les tests, le PC n'a besoin que de Docker, et chaque version reste disponible. Inconvénient : dépendance à GitHub (registre et artefacts).

## Décision
Option 3. À chaque tag `v*`, le job `image` de `.github/workflows/ci.yml` publie `ghcr.io/rhazouanimalak1/maintai:<tag>`, seulement si le job `test` est vert (`needs: test`). Le modèle entraîné (`models/` et `data/sensors.csv`) est téléchargé depuis l'artefact `maintai-modele` du même run et monté en volume par `deploy/compose.yaml`. La version à faire tourner est choisie par la variable `MAINTAI_IMAGE` du fichier `.env`, qui ne passe jamais par Git.

Mettre à jour : changer `MAINTAI_IMAGE` vers le nouveau tag, puis `docker compose up -d`.
Revenir en arrière : remettre l'ancien tag dans `MAINTAI_IMAGE`, puis `docker compose up -d` ; l'ancienne image est déjà sur la machine, donc le retour prend quelques secondes.

## Conséquences
- Le PC de déploiement n'a besoin que de Docker, du dossier `deploy/` (`compose.yaml`, `.env`) et de l'artefact du modèle.
- Seules des versions testées et numérotées sont publiées ; les pushes ordinaires ne remplissent pas le registre.
- Le modèle et l'image sont livrés séparément : il faut veiller à prendre l'artefact du même run que l'image.
- Le journal `logs/predictions.jsonl` reste sur le PC de déploiement : c'est là qu'il faut lancer `python -m maintai.drift` pour surveiller la dérive.
