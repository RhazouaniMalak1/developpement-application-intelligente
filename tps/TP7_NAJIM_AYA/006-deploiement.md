# ADR 006 : Déploiement et retour arrière

Date : 16/12/2026 · Auteur : Aya Najim

## Contexte
L'image Docker de MaintAI est construite dans la CI (et publiée sur GHCR pour les tags `v*`), tandis que le modèle, les données de référence et la configuration locale ne doivent pas être figés dans l'image. Il faut définir comment l'application arrive sur la machine de déploiement et comment revenir en arrière rapidement en cas de problème.

## Options étudiées
1. Image Docker avec modèle/données embarqués : déploiement simple avec un seul artefact, mais oblige à reconstruire l'image à chaque réentraînement ou mise à jour de données.
2. Image Docker légère sur GHCR + volumes montés (`models/`, `data/`, `logs/`) et `.env` via `docker compose` : sépare le code/environnement de l'état et des secrets, et permet le rollback en changeant `MAINTAI_IMAGE` dans `.env` puis `docker compose up -d`.

## Décision
Retenir l'option 2 (`compose.yaml` avec `MAINTAI_IMAGE`, `.env` local non versionné, et montage des dossiers `models/`, `data/` et `logs/`) pour garder des images légères et revenir facilement d'une version à l'autre (`v0.5.1` → `v0.5.0`).

## Conséquences
Facilite le retour arrière (`MAINTAI_IMAGE` + `docker compose up -d`) et la mise à jour du modèle sans rebuild de l'image, mais exige de copier/maintenir correctement `.env`, `models/` et `data/` sur la machine cible et de vérifier `/health` après chaque redémarrage.
