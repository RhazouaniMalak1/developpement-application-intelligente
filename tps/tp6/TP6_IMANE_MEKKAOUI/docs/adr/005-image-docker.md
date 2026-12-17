# ADR 005 : contenu de l'image Docker

Date : 09/12/2026 · Auteurs : à compléter

## Contexte

L'application doit pouvoir être construite et exécutée de façon reproductible dans un conteneur. Les données, le modèle entraîné et la clé API sont propres à chaque environnement et ne doivent pas être intégrés à l'image.

## Options étudiées

1. Inclure le code, les dépendances, les données, le modèle et la clé dans une image autonome : déploiement simple, mais image liée à des données et secrets particuliers.
2. Inclure uniquement le code et les dépendances, puis fournir la configuration, les données et le modèle au lancement : image réutilisable, avec des volumes et variables d'environnement à configurer.

## Décision

Nous retenons une image basée sur `python:3.11-slim` contenant le code de MaintAI et ses dépendances figées dans `requirements-docker.txt`. La clé API est fournie par `.env`, et le modèle et les données sont montés en volumes au lancement du conteneur.

## Conséquences

La même image peut être réutilisée entre environnements et les changements de données ou de modèle ne nécessitent pas de reconstruire l'image. Le lancement doit toutefois fournir les volumes et la configuration nécessaires, et les secrets doivent rester hors de l'image et du dépôt.
