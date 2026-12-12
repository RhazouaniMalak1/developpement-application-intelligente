# Compte rendu · TP6 : conteneuriser MaintAI (Docker, Docker Compose)

**Groupe :** G1  ·  **Membres :**   Hamdaoui Hiba·  **Date :** 9/12/2026 **Heure** 17:25

> Remplissez chaque partie dans ce fichier, puis rendez-le avec la pull request du TP6.
> Collez les sorties du terminal entre les lignes ``` (trois accents graves).

---

## 1. Mise en place (dans `TP/TP6`)

Sortie de `docker run hello-world` (première ligne) et de `docker version` (lignes Client et Server) :

```
Hello from Docker!

Client:
 Version:           29.1.3
 API version:       1.52
 Go version:        go1.25.5
 Git commit:        f52814d
 Built:             Fri Dec 12 14:51:52 2025
 OS/Arch:           windows/amd64
 Context:           desktop-linux

Server: Docker Desktop 4.55.0 (213807)
 Engine:
  Version:          29.1.3
  API version:      1.52 (minimum version 1.44)
  Go version:       go1.25.5
  Git commit:       fbf3ed2
  Built:            Fri Dec 12 14:49:51 2025
  OS/Arch:          linux/amd64
  Experimental:     false
 containerd:
  Version:          v2.2.0
  GitCommit:        1c4457e00facac03ce1d75f7b6777a7a851e5c41
 runc:
  Version:          1.3.4
  GitCommit:        v1.3.4-0-gd6d73eb8
 docker-init:
  Version:          0.19.0
  GitCommit:        de40ad0
```

Dernière ligne de `python -m pytest` après la mise en place :

```
==== 7 failed, 31 passed, 4 warnings in 58.04s =====
```

## 2. Image et conteneur (pendant le premier build)

1. Quelle différence entre une image et un conteneur ?
  Une image contient l’environnement, les bibliothèques et le code. Un conteneur est une instance de cette image qui exécute l’application.
2. Pourquoi `COPY requirements-docker.txt` est-il placé avant `COPY maintai` ?
  Docker peut réutiliser la couche qui installe les dépendances lorsque seul le code change. C’est pour cela qu’on copie le fichier des dépendances avant maintai/.
3. Pourquoi `requirements-docker.txt` contient-il `scikit-learn==1.8.0` et pas `scikit-learn>=1.5` ?
  Le modèle a été enregistré avec scikit-learn==1.8.0. Utiliser la même version pour le charger limite les problèmes de compatibilité.
4. Pourquoi ni `mlflow`, ni `dvc`, ni `pytest` dans l'image ?
  MLflow sert au suivi de l’entraînement, DVC au versionnement des données et pytest aux tests. L’image sert à exécuter l’API et l’interface.

## 3. Sprint 1 : le Dockerfile

Votre `Dockerfile` :

```dockerfile
FROM python:3.11-slim

WORKDIR /app

COPY requirements-docker.txt .
RUN pip install --no-cache-dir -r requirements-docker.txt

COPY maintai/ ./maintai/
COPY ui/ ./ui/

ENV MAINTAI_MODELS_DIR=/app/models \
    MAINTAI_DATA_PATH=/app/data/sensors.csv

EXPOSE 8000

CMD ["uvicorn", "maintai.api.main:app", "--host", "0.0.0.0", "--port", "8000"]

```

| Build | Durée | Taille de l'image (`docker images`) |
|---|---|---|
| premier build | 2min | 260MB |
| après une modification de `maintai/predict.py` | 5s | 260MB |

Que signifie `CACHED` dans le journal du second build ?

`CACHED` indique que Docker réutilise le résultat d’une instruction exécutée lors d’un build précédent. Le fichier `requirements-docker.txt` était identique, donc Docker a réutilisé la couche produite par `pip install`. La modification de `predict.py` a déclenché une nouvelle copie de `maintai/`.

## 4. Sprint 1 : lancer un conteneur

Votre commande `docker run` :

```
docker run -d --name maintai-api -p 8000:8000 --env-file .env -v "${PWD}\models:/app/models:ro" maintai:0.4.0
```

| Essai | Réponse |
|---|---|
| `GET /health` | 200 |
| `POST /v1/predict` sans clé | 401 |
| `POST /v1/predict` avec la clé | 200 |

**Piège 1.** Sans l'option `-v ...models...`, que répondent `/health` et `/v1/predict` ? Pourquoi ?

| Requête | Résultat observé |
|---|---|
| `GET /health` | HTTP 200 avec `{"status":"ok","model_loaded":false}` |
| `POST /v1/predict` avec la clé | HTTP 503 avec le message « Modèle non chargé » |

L’API démarre même si le modèle est absent. Sans le volume, le conteneur ne trouve pas `/app/models/model.joblib` et la route de prédiction renvoie une erreur de disponibilité.

**Piège 2.** Avec `--host 127.0.0.1`, que disent `docker logs test` et `http://localhost:8002/health` ? Pourquoi ?

```text
INFO:     Uvicorn running on http://127.0.0.1:8000 (Press CTRL+C to quit)
curl: (52) Empty reply from server
```

Uvicorn écoute uniquement sur l’interface de boucle locale du conteneur. Le port 8002 du PC redirige vers le port 8000 du conteneur, mais la connexion arrive sur son interface réseau. L’écoute sur `0.0.0.0` utilisée dans le Dockerfile couvre cette interface.

## 5. Sprint 2 : Docker Compose

### Configuration

```yaml
# MaintAI en deux conteneurs : l'API et l'interface Streamlit.
# Lancer : docker compose up --build      Arrêter : docker compose down

services:
  api:
    build: .
    image: maintai:0.4.0
    env_file: .env                     # MAINTAI_API_KEY, comme au TP2
    ports:
      - "8000:8000"                    # PC:conteneur
    volumes:
      - ./models:/app/models:ro

  ui:
    image: maintai:0.4.0
    command:
      - python
      - -m
      - streamlit
      - run
      - ui/app.py
      - --server.address=0.0.0.0
      - --server.port=8501
      - --server.headless=true
    environment:
      MAINTAI_API_URL: http://api:8000
    ports:
      - "8501:8501"
    volumes:
      - ./data:/app/data:ro
    depends_on:
      - api
```

### Démarrage et vérification

Depuis le dossier du TP, lancez `docker compose up -d --build`, puis `docker compose ps`. Si le conteneur du sprint 1 utilise encore le port 8000, arrêtez-le avec `docker stop maintai-api` avant de lancer Compose.

Ouvrez http://localhost:8501, saisissez la clé de `.env`, puis lancez une prédiction dans l’onglet **Prédiction**. L’URL par défaut est `http://api:8000`. Compose la transmet via `MAINTAI_API_URL`, que Streamlit lit pour initialiser sa barre latérale.

La vérification ci-dessous a utilisé des ports hôte temporaires pour laisser tourner le conteneur du sprint 1. Les ports internes étaient ceux de la configuration du TP.

```text
SERVICE   STATUS          PORTS
api       Up 18 seconds   127.0.0.1:18000->8000/tcp
ui        Up 16 seconds   127.0.0.1:18501->8501/tcp
```

### Réseau et prédiction

```powershell
docker compose exec ui python -c "import httpx; print(httpx.get('http://api:8000/health').text)"
docker compose exec ui python -c "import httpx; print(httpx.get('http://localhost:8000/health').text)"
```

Résultats observés, dans le même ordre.

```text
{"status":"ok","model_loaded":true}
httpx.ConnectError: [Errno 111] Connection refused
```

Sur le réseau Compose, `api` est le nom du service Uvicorn. Depuis `ui`, `localhost` désigne le conteneur Streamlit lui-même. Depuis le PC, l’API est accessible via le port publié.

Le point de santé de Streamlit a répondu HTTP 200. Un POST authentifié envoyé directement à l’API du projet Compose a renvoyé HTTP 200, une probabilité de panne de 94,75 % et une alerte pour un seuil de 30 %.

Pour arrêter le projet, lancez `docker compose down`. Cette commande retire les conteneurs et le réseau Compose. L’image et les fichiers montés restent disponibles.

### Tests

```text
38 passed, 4 warnings in 67.41s (0:01:07)
```

## 6. Décision : l'ADR 005

Le modèle est monté en lecture seule afin de pouvoir le remplacer sans reconstruire l’image. Le fichier `.dockerignore` exclut les données, le modèle, la clé et les fichiers de travail locaux du contexte de construction.

Voir [ADR 005](docs/adr/005-image-docker.md).

## 7. Questions de compréhension

1. Qu'est-ce qui entre dans l'image, et qu'est-ce qui arrive au lancement ? Donnez le moyen pour chaque élément.

   L’image de base fournit le système et Python. Le Dockerfile installe les bibliothèques de `requirements-docker.txt` avec `RUN pip install` et ajoute le code avec `COPY`. Au lancement, des volumes en lecture seule fournissent le modèle à l’API et le CSV à Streamlit. `--env-file .env` avec `docker run` ou `env_file` dans Compose transmet la configuration de l’API.

2. Pourquoi la clé API n'est-elle jamais dans l'image ?

   Une image peut être partagée et ses couches inspectées. Fournir la clé au lancement permet de la renouveler sans reconstruire l’image. `.dockerignore` exclut également le fichier `.env` du contexte de construction.

3. Livrer un modèle (TP4, TP5) : qu'est-ce que Docker ajoute à la liste ?

   Docker ajoute un environnement d’exécution reproductible avec le système de base, Python, les dépendances et la commande de démarrage. L’image versionnée et le fichier Compose décrivent comment lancer les services avec les fichiers du modèle et des données fournis au déploiement.


## 9. Ce qui reste flou

Point à approfondir : comment signaler à Compose que l’API est prête à recevoir une prédiction ? `depends_on` ordonne le démarrage des services. Une vérification de santé pourrait attendre que `/health` indique `model_loaded: true` avant de démarrer Streamlit.
