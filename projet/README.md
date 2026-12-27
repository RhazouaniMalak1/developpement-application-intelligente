# DelivAI — Prédiction des retards de livraison

DelivAI aide les opérateurs à repérer les commandes à vérifier et à retrouver les procédures internes. Sur les commandes de test, le modèle a signalé 327 des 674 retards. Une alerte demande une vérification humaine.

[Étude de conception](docs/etude-de-conception.md) · [Choix du modèle](docs/choix-modele.md) · [État du projet](docs/avancement.md)

## Installation sous Windows

Utilisez PowerShell et Python 3.11. Pour le lancement en conteneurs, démarrez Docker Desktop en mode Linux. Ollama est nécessaire pour les questions documentaires. La prédiction fonctionne indépendamment de ce service.

### Première installation

Depuis le dossier qui accueillera le dépôt, exécutez les deux premières commandes. Si le dépôt existe déjà, ouvrez directement son dossier `projet` et commencez à la création de l’environnement.

```powershell
git clone https://github.com/RhazouaniMalak1/developpement-application-intelligente.git
Set-Location developpement-application-intelligente/projet
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m pip install -e .
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
```

Dans `.env`, remplacez les valeurs d’exemple de `DELIVAI_API_KEY` et `DELIVAI_ADMIN_KEY` par deux clés distinctes. Pour générer une clé, exécutez `python -c "import secrets; print(secrets.token_hex(32))"` pour chaque rôle. Ne publiez jamais le fichier ni les clés.

### Premier lancement

1. Pour utiliser l’assistant, installez les [modèles Ollama](#assistant-rag).
2. Suivez [Docker Compose en local](#docker-compose-en-local) ou lancez séparément l’API et Streamlit comme indiqué plus bas. Dans un nouveau terminal, réactivez l’environnement avec `.\.venv\Scripts\Activate.ps1`.
3. Vérifiez que `/health` renvoie `model_loaded` et `index_loaded` à `true`. Dans Streamlit, saisissez la clé opérateur et ouvrez **Prédiction**. Les valeurs initiales donnent un score affiché de 23,4 %, inférieur au seuil de 60 %. La commande est enregistrée dans l’historique.
4. Pour lancer les tests standard, exécutez `python -m pytest -q`. Les essais d’optimisation et de rééchantillonnage utilisent aussi `python -m pip install -r requirements-boost.txt`. Les tests avec Ollama et Edge sont activés séparément.

Le dépôt contient les 96 470 commandes de `data/livraisons.csv`, les fichiers de `models/` et l’index de `index/`. Le modèle utilise scikit-learn 1.8.0. Aucun réentraînement n’est nécessaire au démarrage.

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

## Test de bout en bout dans Edge

Sous Windows, depuis `projet`, avec Edge, Docker Desktop et Ollama démarrés
et les deux modèles de la section Assistant RAG installés, exécutez dans
l’environnement Python du projet les commandes suivantes.

```powershell
python -m pip install playwright==1.66.1
docker build -t delivai:e2e .
$env:DELIVAI_E2E = "1"
try { python -m pytest -qs tests/test_e2e.py }
finally { Remove-Item Env:DELIVAI_E2E }
```

Le test lance l’API et Streamlit dans un conteneur temporaire avec ses
propres clés, son historique et son index. Il vérifie la connexion, la
prédiction, les corrections du statut réel, les documents, la réindexation
et les citations. Il vérifie aussi que le changement de clé efface les
échanges précédents et que le contrat reste réservé au responsable.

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

## Explicabilité SHAP et surveillance

Ces fonctions utilisent les 61 741 commandes du bloc d’entraînement initial.
Compose monte le fichier `data/livraisons.csv` en lecture seule dans l’API.
Après un changement de modèle ou de données, vérifiez leur correspondance et
redémarrez l’API pour renouveler la référence en mémoire.

### Expliquer une commande

Dans **Prédiction**, sélectionnez **Analyser la commande**. Le graphique SHAP
présente les onze variables par importance absolue. Les barres orange augmentent
le score et les barres vertes le diminuent par rapport à la référence. Le détail
indique la valeur saisie et la contribution. Les deux rôles ont accès à
`POST /v1/explain` avec le même corps que `POST /v1/predict`. Cette requête
ne crée aucune prédiction dans l’historique.

Pour la régression logistique, le calcul SHAP interventionnel est exact
sur le logit. Pour chaque colonne transformée, la contribution vaut le
coefficient multiplié par l’écart à la moyenne d’entraînement. Les colonnes
indicatrices d’une catégorie sont additionnées. La sigmoïde de la somme du
logit de référence et des contributions restitue le score avant arrondi.
Les relations entre variables corrélées, par exemple les deux États et leur
égalité, ne sont pas modélisées par cette explication. Évitez toute interprétation
causale. Le calcul ne nécessite pas de bibliothèque SHAP supplémentaire.

### Surveiller les données

Connectez-vous avec la clé responsable et ouvrez **Surveillance**.

- **Journal des prédictions** couvre les 7, 30 ou 90 derniers jours ou tout le journal. Les dates sont celles des estimations en UTC. Le taux d’alerte couvre toutes les estimations. Le taux de retard, la précision, le rappel et le F1 utilisent uniquement le dernier statut connu de chaque commande. Un tiret signale une mesure indéfinie. Le journal peut mêler plusieurs versions si le modèle change.
- **Test historique Olist** rejoue les 19 294 commandes de test avec le modèle chargé, sans les enregistrer. Cette vue aide à explorer la dérive avant d’avoir assez de commandes récentes.
- `GET /v1/monitoring?source=journal&days=30` accepte 0 pour le journal complet. `source=olist` utilise toute la période de test. Les deux vues sont calculées à la demande, sans notification externe ni réentraînement automatique.

La distance de variation totale est la moitié de la somme des écarts absolus
entre proportions. Les variables numériques de plus de dix valeurs sont
regroupées selon les déciles d’entraînement. Les autres sont comparées par
modalité. Le tableau indique le groupe présentant le plus grand écart absolu.
Les alertes sont suspendues sous 100 commandes. Au-delà, le seuil indicatif
est `max(0,15 ; racine((k − 1) × (1/n + 1/N)))` avec k groupes, n commandes
observées et N commandes de référence. Cette règle empirique limite les alertes
sur les petits échantillons. Une variation peut venir d’une nouvelle clientèle,
d’un changement de délai ou d’une erreur de saisie. Contrôlez la qualité des
données et les résultats réels avant de décider d’un nouvel entraînement.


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
