# ADR 005 : conteneurisation de MaintAI avec Docker

Date : 09/12/2026 · Auteur : Najim Aya

## Contexte
MaintAI doit être reproductible sur plusieurs machines tout en ne versionnant ni les données synthétiques, ni le modèle, ni les secrets. La même application doit pouvoir exposer son API et son interface.

## Options étudiées
1. Inclure le code, les données, le modèle et les secrets dans une seule image : simple à démarrer, mais versionné, volumineux et risqué.
2. Construire une image légère contenant le code et les dépendances, puis fournir données, modèle et clé au lancement : décision retenue car elle sépare les responsabilités.

## Décision
Nous livrons une image Docker Python basée sur `python:3.11-slim`, avec les dépendances Docker épinglées. Les fichiers `models/`, `data/` et `.env` sont injectés au lancement via un volume ou `env_file`, et Docker Compose lance l'API et l'interface comme deux services.

## Conséquences
Cette approche facilite les mises à jour du code et évite d'intégrer les secrets à l'image. Elle exige toutefois de monter les volumes corrects et de conserver des versions compatibles du modèle et des bibliothèques.
