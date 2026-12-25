# Prédiction des retards de livraison

Le projet suit les mêmes étapes que le projet local, sur le jeu Olist, puis ajoute l'assistant RAG du projet GitHub.

Les commandes viennent du jeu public **Brazilian E-Commerce Public Dataset by Olist**. `data/preparer_olist.py` construit `data/livraisons.csv`. La cible vaut 1 quand la livraison dépasse la date promise.

## Installation

Le modèle servi a été produit avec scikit-learn 1.8.0. `requirements.txt` fixe cette version. N'utilisez pas 1.6.1 pour relire `models/model.joblib`.

```powershell
cd projet_github
pip install -r requirements.txt
pip install -e .
python -m pytest
```

Sur un environnement propre, restaurez les fichiers avant de prédire :

1. Données : `python data/preparer_olist.py` écrit `data/livraisons.csv` (96 470 commandes).
2. Modèle : si `models/model.joblib` et `models/model_info.json` sont déjà présents, ne réentraînez pas. `model_info.json` doit indiquer `sklearn_version` 1.8.0 et le seuil 0,6. Sinon seulement : `python -m delivai.train`.
3. Documents : installez Ollama, puis `ollama pull qwen3-embedding:0.6b` et `ollama pull qwen2.5:1.5b`.
4. Index : `python -m delivai.rag.index`.
5. Clés : `copy .env.example .env`, puis remplacez les valeurs. L'API lit `.env`.

Ports documentés : API 8000, page web 5500, Streamlit 8501. Si un port est déjà pris, changez-le au lancement et indiquez la même adresse dans l'écran.

`dvc.yaml` contrôle que les données et le modèle servis sont présents. Il ne lance pas d'entraînement.

## API (TP1) et clé (TP2)

```powershell
copy .env.example .env
uvicorn delivai.api.main:app --reload --env-file .env --port 8000
python -m http.server 5500 -d web
```

Documentation : http://localhost:8000/docs  
Page web : http://localhost:5500 — la clé est celle de `.env`, envoyée dans l'en-tête `X-API-Key`. `GET /health` reste public. La page permet d'estimer un retard et de poser une question.

`DELIVAI_API_KEY` est la clé opérateur. `DELIVAI_ADMIN_KEY` est la clé administrateur.

## Interface Streamlit (TP3)

```powershell
python -m streamlit run ui/app.py
```

Ouvrez http://localhost:8501. La navigation latérale ouvre le tableau de bord, la prédiction, l'assistant, l'historique et les documents. L'administration apparaît seulement avec la clé du responsable. Le tableau de bord lit les commandes déjà livrées et, avec la clé, les estimations enregistrées. Dans l'historique, le statut réel se renseigne après la livraison. Le score affiché n'est pas une chance exacte de retard. Le seuil d'alerte est 60 %. La clé n'est pas préremplie.

## Paquet Python (TP4)

```powershell
pip install -e .
python -m delivai.cli --delai 24 --poids 500
```

La commande prédit sans passer par l'API.

## Assistant RAG

L'assistant a besoin d'Ollama, avec `qwen3-embedding:0.6b` et `qwen2.5:1.5b`.

```powershell
python -m delivai.rag.index
python -m delivai.rag.answer "Que dois-je faire si une commande est à vérifier ?"
```

`POST /v1/question` répond à partir du corpus, en français simple, avec le titre, la section et le passage utilisés. Une question complète est cherchée seule. Une question de suivi ajoute seulement le sujet de la question précédente. `GET /v1/predictions` relit les estimations enregistrées. `POST /v1/predict` enregistre la date, le rôle, la commande, le score et l'alerte, sans la clé. Les accès sont journalisés dans `logs/`, sans la clé ni le corps de la requête. Un opérateur ne reçoit pas les documents administrateur. `POST /v1/reindex` est réservé à la clé administrateur. Si Ollama ne rédige pas, l'écran demande de réessayer.

Le jeu d'évaluation est dans `tests/questions_rag.json`. `tests/test_rag_evaluation.py` mesure la récupération documentaire à part de la rédaction. Chaque réponse se juge ensuite sur la pertinence, la clarté, la fidélité, la complétude et la traçabilité.

Le choix du modèle est dans `docs/choix-modele.md`. L'état d'avancement est dans `docs/avancement.md`.
