# Avancement du projet

DelivAI prédit si une commande Olist arrivera après le jour promis, et répond aux questions de l’équipe à partir des procédures internes.

Mise à jour : **25 décembre 2026**. Ce fichier décrit l’état du projet publié dans `projet` sur GitHub. Les commandes de lancement restent dans `README.md`.

## Ce qui est fait

### Données et modèle
- Jeu servi : Brazilian E-Commerce Public Dataset by Olist.
- Table : `data/livraisons.csv`, 96 470 commandes livrées.
- Cible : `retard` vaut 1 quand la livraison dépasse le jour promis. Environ 6,8 % des commandes.
- Modèle servi : régression logistique équilibrée, seuil 0,6, scikit-learn 1.8.0.
- Validation : F1 0,255, précision 0,170, rappel 0,509.
- Test : F1 0,111, précision 0,063, rappel 0,485.
- Le score n’est pas une chance exacte de retard. Le détail est dans `docs/choix-modele.md`.

### Application
- API FastAPI : santé, prédiction, historique, statut réel, session, documents, question, réindexation.
- Clés : opérateur et responsable, lues dans `.env`.
- Page web : estimer un retard et poser une question.
- Streamlit : tableau de bord, prédiction, assistant RAG, historique, documents, administration.
- Dans l’historique, le statut réel se renseigne après la livraison. Avant cela, il reste « Non disponible ».
- Paquet Python `delivai`, avec une commande de prédiction sans passer par l’API.

### Assistant
- Corpus de quatre documents. Le contrat est réservé au responsable.
- Index présent dans `index/`.
- Ollama : `qwen3-embedding:0.6b` et `qwen2.5:1.5b`.
- Les réponses citent le titre, la section et le passage utilisés.

### Environnement et Docker
- Environnement Python : `projet_github\.venv`.
- Fichiers Docker présents : `Dockerfile`, `compose.yaml`, `.dockerignore`, `requirements-docker.txt`.
- DVC prépare les colonnes depuis le CSV versionné par Git et réentraîne un modèle dans `build/models/`, sans modifier le modèle servi.

## État au 23 décembre 2026

Les services suivants répondaient :
- API locale : http://localhost:8000
- Page web : http://localhost:5500
- Streamlit DelivAI : http://localhost:8502, parce que le port 8501 était déjà pris
- Docker : API http://localhost:8001, Streamlit http://localhost:8503
- Ollama : port 11434

## Clone pour continuer

Le dépôt GitHub contient le code, `data/livraisons.csv`, le modèle servi et l’index de l’assistant. Un collègue peut cloner, créer `.venv`, copier `.env.example` vers `.env`, puis lancer l’API et Streamlit.

`.env` et `.venv` restent locaux. Ollama reste à installer pour que l’assistant rédige.

## Ce qui reste

- Le README décrit le lancement. Ce fichier décrit l’avancement. Les deux se lisent ensemble.
