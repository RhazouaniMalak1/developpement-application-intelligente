# Compte rendu · TP6 : conteneuriser MaintAI (Docker, Docker Compose)

**Groupe :** 1 ·  **Membres :** Najim Aya  ·  **Date :**09/12/2026

> Remplissez chaque partie dans ce fichier, puis rendez-le avec la pull request du TP6.
> Collez les sorties du terminal entre les lignes ``` (trois accents graves).

---

## 1. Mise en place (dans `TP/TP6`)

Sortie de `docker run hello-world` (première ligne) et de `docker version` (lignes Client et Server) :

```
Unable to find image 'hello-world:latest' locally
latest: Pulling from library/hello-world
4f55086f7dd0: Pull complete 
d5e71e642bf5: Download complete 
Digest: sha256:d773b3043ff195081ca084bcc8fa6864d64eb87ae53025ef26286eb397ef89f9
Status: Downloaded newer image for hello-world:latest

Hello from Docker!
This message shows that your installation appears to be working correctly.

To generate this message, Docker took the following steps:
 1. The Docker client contacted the Docker daemon.
 2. The Docker daemon pulled the "hello-world" image from the Docker Hub.
    (amd64)
 3. The Docker daemon created a new container from that image which runs the
    executable that produces the output you are currently reading.
 4. The Docker daemon streamed that output to the Docker client, which sent it
    to your terminal.

To try something more ambitious, you can run an Ubuntu container with:
 $ docker run -it ubuntu bash

Share images, automate workflows, and more with a free Docker ID:
 https://hub.docker.com/

For more examples and ideas, visit:
 https://docs.docker.com/get-started/

Client:
 Version:           29.8.2
 API version:       1.56
 Go version:        go1.26.8
 Git commit:        7fc2dff
 Built:             Wed Sep 30 19:35:42 2026
 OS/Arch:           windows/amd64
 Context:           desktop-linux

Server: Docker Desktop 4.95.0 (242831)
 Engine:
  Version:          29.8.2
  API version:      1.56 (minimum version 1.40)
  Go version:       go1.26.8
  Git commit:       8af9fe3
  Built:            Wed Sep 30 19:32:25 2026
  OS/Arch:          linux/amd64
  Experimental:     false
 containerd:
  Version:          v2.3.6
  GitCommit:        ee2735368117d2eb259779949d5e75cdafec9761
 runc:
  Version:          1.5.1
  GitCommit:        v1.5.1-0-g8f2685a4
 docker-init:
  Version:          0.19.0
  GitCommit:        de40ad0
```

Dernière ligne de `python -m pytest` après la mise en place :

```
ERROR TP6/tests - ModuleNotFoundError: No module named 'maintai'
!!!!!!!!!!!!!!!!!!!! Interrupted: 1 error during collection !!!!!!!!!!!!!!!!!!!!
=============================== 1 error in 1.12s ===============================
```

## 2. Image et conteneur (pendant le premier build)

1. Quelle différence entre une image et un conteneur ?
Une image est un modèle (template) immuable, en lecture seule, contenant le système/runtime, les dépendances et le code de l'application.

Un conteneur est une instance exécutable (un processus isolé) créée à partir d'une image, avec une couche inscriptible au-dessus pour ses changements temporaires à l'exécution.
2. Pourquoi `COPY requirements-docker.txt` est-il placé avant `COPY maintai` ?
Docker met en cache chaque instruction (layer) tant que son contexte n'a pas changé. Comme les dépendances changent beaucoup moins souvent que le code (maintai/), placer COPY requirements-docker.txt + pip install avant COPY maintai évite de réinstaller toutes les bibliothèques à chaque modification du code.
3. Pourquoi `requirements-docker.txt` contient-il `scikit-learn==1.8.0` et pas `scikit-learn>=1.5` ?
L'épinglage de version (==) garantit la reproductibilité et la compatibilité avec les modèles sérialisés (ex. pickle/joblib produits avec une version donnée) et évite qu'un futur build récupère par accident une version incompatible ou changeant le comportement.
4. Pourquoi ni `mlflow`, ni `dvc`, ni `pytest` dans l'image ?
L'image de production/exécution (requirements-docker.txt) ne doit contenir que ce qui est nécessaire pour faire tourner l'application. mlflow et dvc servent au suivi d'expériences / versioning des données en amont, et pytest sert aux tests : les exclure garde l'image plus légère, plus rapide à construire/déployer et réduit la surface d'attaque.

## 3. Sprint 1 : le Dockerfile

Votre `Dockerfile` :

```dockerfile
# Image de MaintAI : le code et ses bibliothèques, sans les données ni le modèle.
# Construire : docker build -t maintai:0.4.0 .

# TODO TP6 sprint 1 : écrivez les instructions, dans cet ordre
#   1. FROM    : l'image de départ, python:3.11-slim (la même version de Python que sur vos PC)
FROM python:3.11-slim
#   2. WORKDIR : le dossier de travail dans l'image, /app
WORKDIR /app
#   3. COPY    : requirements-docker.txt seul, puis RUN pip install --no-cache-dir -r requirements-docker.txt
#                (les bibliothèques AVANT le code : cette étape lente reste en cache)
COPY requirements-docker.txt .
RUN pip install --no-cache-dir -r requirements-docker.txt
#   4. COPY    : les dossiers maintai et ui
COPY maintai ./maintai
COPY ui ./ui
#   5. ENV     : MAINTAI_MODELS_DIR=/app/models et MAINTAI_DATA_PATH=/app/data/sensors.csv
ENV MAINTAI_MODELS_DIR=/app/models \
    MAINTAI_DATA_DIR=/app/data
#   6. EXPOSE 8000, puis CMD : uvicorn maintai.api.main:app, à l'écoute de toutes les adresses
#                (--host 0.0.0.0) sur le port 8000, en liste JSON : CMD ["uvicorn", "...", ...]
EXPOSE 8000
CMD ["uvicorn", "maintai.api.main:app", "--host", "0.0.0.0", "--port", "8000"]


```

| Build | Durée | Taille de l'image (`docker images`) |
|---|---|---|
| premier build | non chronométrée | 1.13 GB |
| après une modification de `maintai/predict.py` | échec Docker Hub (résolution DNS) | image précédente conservée |

Que signifie `CACHED` dans le journal du second build ?

CACHED signifie que Docker a réutilisé directement la couche (layer) construite lors du premier build sans la réexécuter, car ni l'instruction ni les fichiers qu'elle utilise n'ont été modifiés.

## 4. Sprint 1 : lancer un conteneur

Votre commande `docker run` :

```
docker run -d --name maintai-api -p 8000:8000 --env-file .env -v "%cd%\models:/app/models:ro" maintai:0.4.0
```

| Essai | Réponse |
|---|---|
| `GET /health` | `{"status":"ok","model_loaded":true}` |
| `POST /v1/predict` sans clé | `{"detail":"Clé API absente ou invalide"}` |
| `POST /v1/predict` avec la clé | `failure_probability=0.9475`, `alert=true`, `threshold=0.3`, puis la version du modèle |

**Piège 1.** Sans l'option `-v ...models...`, que répondent `/health` et `/v1/predict` ? Pourquoi ?

`/health` répond normalement avec `model_loaded=false`, tandis que `POST /v1/predict` répond avec HTTP 503 et le message indiquant que le modèle n'est pas chargé. Le conteneur ne contient pas le dossier `models/` car il est exclu de l'image ; sans volume, `model.joblib` n'est donc pas disponible dans `/app/models`.

**Piège 2.** Avec `--host 127.0.0.1`, que disent `docker logs test` et `http://localhost:8002/health` ? Pourquoi ?

Avec cette commande, Docker Desktop ne permettrait pas l'accès depuis le navigateur à partir de l'extérieur du conteneur : Uvicorn écoute uniquement `127.0.0.1` à l'intérieur du conteneur. `docker logs test` afficherait Uvicorn sur `127.0.0.1:8000` et `http://localhost:8002/health` échouerait, sauf si la publication de port correspondante existait. Pour être joignable, Uvicorn doit écouter sur `0.0.0.0`.

## 5. Sprint 2 : Docker Compose

Votre `compose.yaml` :

```yaml
# MaintAI en deux conteneurs : l'API et l'interface Streamlit.
services:
  api:
    build: .
    image: maintai:0.4.0
    env_file: .env
    ports:
      - "8000:8000"
    volumes:
      - ./models:/app/models:ro

  ui:
    image: maintai:0.4.0
    command:
      [
        "python",
        "-m",
        "streamlit",
        "run",
        "ui/app.py",
        "--server.address=0.0.0.0",
        "--server.port=8501",
        "--server.headless=true",
      ]
    environment:
      MAINTAI_API_URL: http://api:8000
      MAINTAI_DATA_PATH: /app/data/sensors.csv
    ports:
      - "8501:8501"
    volumes:
      - ./data:/app/data:ro
    depends_on:
      - api
```

Sortie de `docker compose ps` :

```
NAME        IMAGE           COMMAND                  SERVICE   STATUS         PORTS
tp6-api-1   maintai:0.4.0   "uvicorn maintai.api…"   api       Up             0.0.0.0:8000->8000/tcp
tp6-ui-1    maintai:0.4.0   "python -m streamlit…"   ui        Up             0.0.0.0:8501->8501/tcp
```

Quelle URL affiche la barre latérale de l'interface ? D'où vient-elle ?

La barre latérale affiche `http://api:8000` par défaut. Cette valeur vient de la variable d'environnement `MAINTAI_API_URL` définie dans le service `ui` du fichier Compose ; elle utilise le nom du service Docker `api`, résolu sur le réseau Compose.

Résultat des deux commandes `docker compose exec ui ...` (avec `api` puis avec `localhost`). Pourquoi la seconde échoue-t-elle ?

```
Avec http://api:8000 :
200 {"status":"ok","model_loaded":true}

Avec http://localhost:8000 :
httpcore.ConnectError: [Errno 111] Connection refused
```

Dans le conteneur `ui`, `localhost` désigne le conteneur `ui` lui-même, pas le conteneur `api`. Le nom `api` est résolu par le réseau Docker Compose vers le conteneur de l'API.

Dernière ligne de `python -m pytest` à la fin du sprint 2 :

```
38 passed, 2 warnings
```

## 6. Décision : l'ADR 005

Dans `docs/adr/005-image-docker.md`. Résumez ici votre décision en deux phrases :

Nous choisissons une image Docker légère contenant le code MaintAI et ses dépendances, sans données, modèle ni clé API. Ces éléments sont injectés au démarrage par des volumes et `env_file`, tandis que Docker Compose orchestre séparément l'API et l'interface.

## 7. Questions de compréhension

1. Qu'est-ce qui entre dans l'image, et qu'est-ce qui arrive au lancement ? Donnez le moyen pour chaque élément.
   L'image contient le code `maintai/`, l'interface `ui/`, Python et les bibliothèques épinglées dans `requirements-docker.txt`. Au lancement arrivent le modèle et ses métadonnées avec un volume `./models:/app/models:ro`, les données avec `./data:/app/data:ro`, et la clé API avec `env_file: .env`.
2. Pourquoi la clé API n'est-elle jamais dans l'image ?
   C'est un secret : l'intégrer dans l'image créerait une copie versionnable et difficilement révocable. Le fichier `.env` est utilisé seulement au lancement et exclu de l'image par `.dockerignore`.
3. Livrer un modèle (TP4, TP5) : qu'est-ce que Docker ajoute à la liste ?
   Docker ajoute un environnement d'exécution reproductible avec les versions exactes des bibliothèques, une commande de démarrage déterminée et une manière standard de fournir le modèle au conteneur. Le modèle reste externe à l'image et doit être monté dans `/app/models`.

## 8. Le rendu Git

- Lien de la pull request : …
- Le tag `tp6` existe sur GitHub : à vérifier après le push
- `git status` avant le commit : `.env`, `models/` et `data/*.csv` ne doivent pas apparaître comme fichiers suivables ; ils sont exclus localement par `.gitignore`.

## 9. Ce qui reste flou

La reconstruction après modification a rencontré une erreur temporaire de résolution du registre Docker Hub (`no such host`). Les étapes principales du TP sont implémentées et vérifiées localement ; le push et la création de la pull request GitHub restent à effectuer par l'étudiant.
