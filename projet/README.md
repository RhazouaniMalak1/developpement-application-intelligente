# Prédiction des retards de livraison

Le projet suit les mêmes étapes que le projet local, sur le jeu Olist, puis ajoute l'assistant RAG du projet GitHub.

Les commandes viennent du jeu public **Brazilian E-Commerce Public Dataset by Olist**. `data/preparer_olist.py` construit `data/livraisons.csv`. La cible vaut 1 quand la livraison dépasse la date promise.

Le dépôt contient déjà les fichiers nécessaires pour continuer : `data/livraisons.csv`, `models/model.joblib`, `models/model_info.json` et `index/`. Les clés restent hors Git : copiez `.env.example` vers `.env`.

## Cloner et installer

Sur GitHub, le projet est dans le dossier `projet`.

```powershell
git clone https://github.com/RhazouaniMalak1/developpement-application-intelligente.git
cd developpement-application-intelligente/projet
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
pip install -e .
copy .env.example .env
python -m pytest
```

Le modèle servi a été produit avec scikit-learn 1.8.0. `requirements.txt` fixe cette version. N'utilisez pas 1.6.1 pour relire `models/model.joblib`.

Sur une machine neuve, après le clone :

1. Données : `data/livraisons.csv` est déjà présent (96 470 commandes). Relancez `python data/preparer_olist.py` seulement pour reconstruire la table.
2. Modèle : `models/model.joblib` et `models/model_info.json` sont déjà présents. Ne réentraînez pas. `model_info.json` doit indiquer `sklearn_version` 1.8.0 et le seuil 0,6.
3. Documents : installez Ollama, puis `ollama pull qwen3-embedding:0.6b` et `ollama pull qwen2.5:1.5b`. L'index déjà présent suffit pour chercher. Relancez `python -m delivai.rag.index` seulement si le corpus change.
4. Clés : `copy .env.example .env`, puis remplacez les valeurs. L'API lit `.env`. `.env` n'est pas dans le dépôt.

Ports documentés : API 8000, page web 5500, Streamlit 8501. Si un port est déjà pris, changez-le au lancement et indiquez la même adresse dans l'écran.

`dvc.yaml` contrôle que les données et le modèle servis sont présents. Il ne lance pas d'entraînement.

## Reproduire l’entraînement avec DVC

Depuis `projet`, dans l’environnement activé, exécutez ces commandes PowerShell.

```powershell
$env:DVC_SITE_CACHE_DIR = "$PWD\.dvc\tmp\site"
dvc repro
dvc status
Get-Content build/models/model_info.json
```

Git fournit la table Olist `data/livraisons.csv`. La reconstruction depuis les
fichiers bruts avec `data/preparer_olist.py` reste facultative et hors pipeline.
L’étape `prepare` vérifie les dates et la cible puis sélectionne les colonnes
dans `build/training.csv`. L’étape `train` compare les modèles et écrit le modèle
retenu et ses scores dans `build/models/`. Le modèle servi dans `models/` reste
inchangé. Après une modification du pipeline, versionnez aussi `dvc.lock`.

## Comparer les modèles dans MLflow

Depuis `projet`, lancez le serveur local dans un terminal activé.

```powershell
mlflow server --backend-store-uri sqlite:///mlflow.db --host 127.0.0.1 --port 5000 --workers 1
```

Pour créer trois nouvelles exécutions, ouvrez un second terminal activé.

```powershell
$env:MLFLOW_TRACKING_URI = "sqlite:///mlflow.db"
foreach ($model in 'logreg','hist_gradient_boosting','random_forest') {
    python -m delivai.train --model $model --track --models-dir "build/experiments/$model"
}
```

Dans [MLflow](http://127.0.0.1:5000), ouvrez l’expérience `delivai`, filtrez
avec `attributes.status = 'FINISHED'` et comparez `params.model` et
`metrics.f1` (validation). Les scores de test figurent dans le fichier
`model_info.json` de chaque modèle. La base et les artefacts restent locaux.

## Docker Compose en local

Depuis `projet`, démarrez Docker Desktop. Dans `.env`, utilisez deux clés
distinctes pour `DELIVAI_API_KEY` et `DELIVAI_ADMIN_KEY`. Si les ports par
défaut 8000 et 8501 sont occupés, ajoutez ces lignes dans le même fichier.

```dotenv
DELIVAI_API_PORT=8001
DELIVAI_UI_PORT=8503
```

```powershell
docker compose up -d --build
docker compose ps
```

Avec ces ports, ouvrez [Streamlit](http://127.0.0.1:8503) et vérifiez
[la santé de l’API](http://127.0.0.1:8001/health). Dans Streamlit, gardez
`http://api:8000` comme adresse interne et saisissez la clé opérateur.
Les deux ports sont accessibles uniquement depuis la machine locale.
Le modèle et les données sont montés depuis le projet. Ollama reste sur
l’hôte pour les fonctions de l’assistant. Pour arrêter les deux services,
exécutez `docker compose down`.

## Intégration continue et publication Docker

Sur une demande de fusion ou une mise à jour de `main`, GitHub Actions
entraîne le modèle, exécute les tests puis vérifie l’image dans un conteneur
temporaire. Pour reproduire ce dernier contrôle avec le modèle local depuis
`projet`, exécutez ces commandes avec Docker Desktop et Python activés.

```powershell
docker build -t delivai:ci .
python tests/smoke_image.py delivai:ci
```

Seule la publication d’une étiquette Git commençant par `v` déclenche
l’envoi vers `ghcr.io/<propriétaire>/delivai:<étiquette>`. Après l’envoi,
le workflow récupère l’image et compare son identifiant à celui de l’image
testée. Le résumé du job `image` donne la référence vérifiée. Les fichiers
du modèle restent disponibles dans l’artefact `delivai-modele`. Comme en
local, le modèle et l’index se montent séparément dans le conteneur.
La publication ne redémarre aucun serveur.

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
ollama pull qwen3-embedding:0.6b
ollama pull qwen2.5:1.5b
```

Pour tester l’API Docker et Ollama depuis la machine hôte, activez
l’environnement Python et lancez les deux services Compose. Le test utilise
les deux clés et le port de l’API définis dans `.env`. Il vérifie les droits,
la présence d’un document attendu parmi les trois premiers résultats et
la correspondance des citations avec l’index. La fidélité du texte généré
reste à vérifier en lisant les réponses affichées.

```powershell
$env:DELIVAI_LIVE = "1"
try { python -m pytest -q -s tests/test_rag_live.py }
finally { Remove-Item Env:DELIVAI_LIVE }
```

Pour reconstruire l’index et interroger directement le paquet Python, utilisez
les commandes suivantes.

```powershell
python -m delivai.rag.index
python -m delivai.rag.answer "Que dois-je faire si une commande est à vérifier ?"
```

`POST /v1/question` répond à partir du corpus, en français simple, avec le titre, la section et le passage utilisés. Une question complète est cherchée seule. Une question de suivi ajoute seulement le sujet de la question précédente. `GET /v1/predictions` relit les estimations enregistrées. `POST /v1/predict` enregistre la date, le rôle, la commande, le score et l'alerte, sans la clé. Les accès sont journalisés dans `logs/`, sans la clé ni le corps de la requête. Un opérateur ne reçoit pas les documents administrateur. `POST /v1/reindex` est réservé à la clé administrateur. Si Ollama ne rédige pas, l'écran demande de réessayer.

Le jeu d'évaluation est dans `tests/questions_rag.json`. `tests/test_rag_evaluation.py` mesure la récupération documentaire à part de la rédaction. Chaque réponse se juge ensuite sur la pertinence, la clarté, la fidélité, la complétude et la traçabilité.

Le choix du modèle est dans `docs/choix-modele.md`. L'état d'avancement est dans `docs/avancement.md`.
