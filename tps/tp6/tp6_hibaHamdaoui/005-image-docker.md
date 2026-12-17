# ADR 005 · Contenu de l’image Docker MaintAI

## Contexte

L’API et Streamlit partagent une image Docker. Le modèle et les données peuvent évoluer indépendamment du code et la clé API doit pouvoir être renouvelée lors du déploiement.

## Options étudiées

1. Embarquer le modèle et les données. L’image peut démarrer avec ses propres fichiers, mais leur mise à jour exige une reconstruction et augmente sa taille.
2. Fournir le modèle et les données par des volumes. Leur mise à jour reste indépendante de l’image, mais chaque déploiement doit fournir les fichiers attendus.

## Décision

L’image contient Python, les bibliothèques et le code. Compose monte `models/` dans l’API et `data/` dans Streamlit en lecture seule. L’API reçoit la clé via `env_file`, ce qui évite de la stocker dans une image partageable et permet de la renouveler au déploiement.

`.dockerignore` exclut les données, le modèle, `.env`, les fichiers de suivi MLflow et le cache DVC. Ces exclusions réduisent le contexte de construction et évitent d’y envoyer la configuration locale.

## Conséquences

Un même tag d’image peut servir plusieurs versions de données et de modèle. Pour reproduire un déploiement, il faut donc conserver les versions de ces fichiers avec le tag de l’image et fournir un modèle compatible avec la version de scikit-learn installée.
