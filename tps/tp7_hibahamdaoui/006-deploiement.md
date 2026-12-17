# ADR 006 · Déployer MaintAI et restaurer une version

16 décembre 2026 · Hamdaoui Hiba · G1

## Contexte

L’image contient l’API, Streamlit et leurs dépendances. Lors du premier démarrage, les répertoires montés étaient vides et l’API répondait avec `model_loaded=false`. Pour l’essai local, nous avons utilisé le modèle entraîné sur le PC de Hiba.

## Options étudiées

1. Inclure le modèle dans l’image simplifie le démarrage, mais oblige à reconstruire l’image après chaque entraînement.
2. Distribuer séparément l’image et les fichiers du modèle permet de les mettre à jour indépendamment. Il faut alors conserver leur correspondance.

## Décision

Retenir la seconde option. Pour chaque livraison, conserver ensemble le tag, le commit et une copie de l’artefact `maintai-modele` du même run de CI.

1. Copier `deploy/compose.yaml` sur le PC cible et créer un fichier `.env` local avec la clé API et la référence de l’image, par exemple `MAINTAI_IMAGE=ghcr.io/hibahamd19/maintai:v0.5.0`.
2. Extraire l’artefact à côté de `compose.yaml`. Vérifier la présence de `models/model.joblib`, `models/model_info.json` et `data/sensors.csv`.
3. Exécuter `docker compose pull` puis `docker compose up -d`. Contrôler la version dans `/docs`, la valeur de `model_loaded` dans `/health` et le résultat d’une prédiction connue.

## Conséquences et retour arrière

Les services lisent les fichiers montés et l’API écrit ses prédictions dans `logs/`. Il faut conserver les fichiers de référence avec chaque modèle pour que la mesure de dérive reste interprétable.

En cas de régression, rétablir la précédente valeur de `MAINTAI_IMAGE`, restaurer les dossiers `models/` et `data/` de cette version, puis exécuter `docker compose up -d --force-recreate`. Refaire les trois contrôles de démarrage. Cette procédure reste à tester lors de la prochaine livraison.
