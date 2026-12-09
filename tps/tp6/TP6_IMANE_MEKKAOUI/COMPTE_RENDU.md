# Compte rendu · TP6 : conteneuriser MaintAI (Docker, Docker Compose)

**Groupe :** G1  ·  **Membres :** IMANE MEKKAOUI ·  **Date :** 09/12/2026

> Remplissez chaque partie dans ce fichier, puis rendez-le avec la pull request du TP6.
> Collez les sorties du terminal entre les lignes ``` (trois accents graves).

---

## 1. Mise en place (dans `TP/TP6`)

Sortie de `docker run hello-world` (première ligne) et de `docker version` (lignes Client et Server) :

```
Unable to find image 'hello-world:latest' locally
Client:
 Version:           29.2.1
 API version:       1.53
 Go version:        go1.25.6
 Git commit:        a5c7197
 Built:             Mon Feb  2 17:20:16 2026
 OS/Arch:           windows/amd64
 Context:           desktop-linux

Server: Docker Desktop 4.65.0 (221669)
 Engine:
  Version:          29.2.1
  API version:      1.53 (minimum version 1.44)
  Go version:       go1.25.6
  Git commit:       6bc6209
  Built:            Mon Feb  2 17:17:24 2026
  OS/Arch:          linux/amd64
  Experimental:     false
 containerd:
  Version:          v2.2.1
  GitCommit:        dea7da592f5d1d2b7755e3a161be07f43fad8f75
 runc:
  Version:          1.3.4
  GitCommit:        v1.3.4-0-gd6d73eb8
 docker-init:
  Version:          0.19.0
  GitCommit:        de40ad0
```

Dernière ligne de `python -m pytest` après la mise en place :

```
================================ 7 failed, 31 passed, 4 warnings in 80.94s (0:01:20) =================================
```

## 2. Image et conteneur (pendant le premier build)

1. Quelle différence entre une image et un conteneur ?

   Une image est un modèle immuable contenant le système, les dépendances et le code. Un conteneur est une instance en cours d’exécution créée à partir de cette image.

2. Pourquoi `COPY requirements-docker.txt` est-il placé avant `COPY maintai` ?
   
   COPY requirements-docker.txt est placé avant COPY maintai pour exploiter le cache Docker : les dépendances sont réinstallées uniquement si ce fichier change.

3. Pourquoi `requirements-docker.txt` contient-il `scikit-learn==1.8.0` et pas `scikit-learn>=1.5` ?
   
   scikit-learn==1.8.0 fixe précisément la version utilisée afin de garantir un environnement reproductible et compatible avec le modèle.

4. Pourquoi ni `mlflow`, ni `dvc`, ni `pytest` dans l'image ?
   
   mlflow sert principalement à suivre les expériences, dvc à gérer les données et les modèles, et pytest à exécuter les tests ; ces outils ne sont pas nécessaires au fonctionnement de l’application dans le conteneur.

## 3. Sprint 1 : le Dockerfile

Votre `Dockerfile` :

```dockerfile
FROM python:3.11-slim

WORKDIR /app

COPY requirements-docker.txt .
RUN pip install --no-cache-dir -r requirements-docker.txt

COPY maintai maintai
COPY ui ui

ENV MAINTAI_MODELS_DIR=/app/models
ENV MAINTAI_DATA_PATH=/app/data/sensors.csv

EXPOSE 8000
CMD ["uvicorn", "maintai.api.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

| Build | Durée | Taille de l'image (`docker images`) |
|---|---|---|
| premier build | 2 min 34,8 s (première tentative échouée ; durée du build réussi non confirmée) | Aucune image à la tentative échouée ; taille du build réussi non confirmée |
| après une modification de `maintai/predict.py` | 3,9 s | 1,13 GB |

Que signifie `CACHED` dans le journal du second build ?

CACHED signifie que Docker a réutilisé le résultat d’une étape précédente plutôt que de l’exécuter à nouveau. Cela se produit généralement lorsque les fichiers, commandes et instructions associés à cette étape n’ont pas changé.

## 4. Sprint 1 : lancer un conteneur

Votre commande `docker run` :

```
docker run -d --name test -p 8002:8000 --env-file .env -v "${PWD}\models:/app/models:ro" maintai:0.4.0
```

| Essai | Réponse |
|---|---|
| `GET /health` | `200 OK` — `{"status":"ok","model_loaded":false}` |
| `POST /v1/predict` sans clé | `401 Unauthorized` — clé API absente ou invalide |
| `POST /v1/predict` avec la clé | `503 Service Unavailable` — modèle non chargé (avec une clé valide et un JSON valide) |

**Piège 1.** Sans l'option `-v ...models...`, que répondent `/health` et `/v1/predict` ? Pourquoi ?

`/health` répond `200 OK` avec `model_loaded: false`. Avec une clé valide et un corps JSON valide, `/v1/predict` répond `503 Service Unavailable`, car le modèle n'est pas dans l'image et le volume `models/` n'est pas monté dans le conteneur.

**Piège 2.** Avec `--host 127.0.0.1`, que disent `docker logs test` et `http://localhost:8002/health` ? Pourquoi ?

`docker logs test` indique qu'Uvicorn écoute sur `127.0.0.1:8000`. Depuis le PC, `http://localhost:8002/health` ne répond pas (connexion refusée) : l'application n'écoute que sur la boucle locale du conteneur, pas sur son interface réseau. Il faut `--host 0.0.0.0`.

## 5. Sprint 2 : Docker Compose

Votre `compose.yaml` :

```yaml
# MaintAI en deux conteneurs : l'API et l'interface Streamlit.
# Lancer : docker compose up --build      Arrêter : docker compose down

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

Sortie de `docker compose ps` :

```
NAME        IMAGE           COMMAND                  SERVICE   CREATED          STATUS          PORTS
tp6-api-1   maintai:0.4.0   "uvicorn maintai.api…"   api       20 seconds ago   Up 17 seconds   0.0.0.0:8000->8000/tcp, [::]:8000->8000/tcp
tp6-ui-1    maintai:0.4.0   "python -m streamlit…"   ui        19 seconds ago   Up 15 seconds   0.0.0.0:8501->8501/tcp, [::]:8501->8501/tcp
```

Quelle URL affiche la barre latérale de l'interface ? D'où vient-elle ?

`http://api:8000`. Elle vient de la variable d'environnement `MAINTAI_API_URL` définie dans `compose.yaml`. Dans le réseau Compose, `api` est le nom du service et résout vers le conteneur de l'API sur le port `8000`.

Résultat des deux commandes `docker compose exec ui ...` (avec `api` puis avec `localhost`). Pourquoi la seconde échoue-t-elle ?

```
docker compose exec ui python -c "import httpx; print(httpx.get('http://api:8000/health').json())"
{'status': 'ok', 'model_loaded': False}

docker compose exec ui python -c "import httpx; print(httpx.get('http://localhost:8000/health').json())"
Résultat attendu : httpx.ConnectError (connexion refusée)
```

Le nom `api` est résolu par le DNS interne de Docker Compose vers le conteneur de l'API. Depuis le conteneur `ui`, `localhost` désigne `ui` lui-même, où aucun serveur n'écoute sur le port 8000.

Dernière ligne de `python -m pytest` à la fin du sprint 2 :

```
================================ 2 failed, 36 passed, 4 warnings in 101.27s (0:01:41) ================================
```

## 6. Décision : l'ADR 005

Dans `docs/adr/005-image-docker.md`. Résumez ici votre décision en deux phrases :

Nous retenons une image basée sur `python:3.11-slim` qui contient le code MaintAI et ses dépendances figées, mais pas les données, le modèle ni la clé API. La clé est fournie au lancement avec `.env`, tandis que les données et le modèle sont montés en volumes, ce qui permet de réutiliser l'image sans intégrer de secrets ni d'artefacts propres à un environnement.

## 7. Questions de compréhension

1. Qu'est-ce qui entre dans l'image, et qu'est-ce qui arrive au lancement ? Donnez le moyen pour chaque élément.

   L'image contient Python, les dépendances de `requirements-docker.txt` et les dossiers `maintai` et `ui`, copiés par le Dockerfile. Au lancement, la clé API est transmise par `.env` (`--env-file` ou `env_file` dans Compose), et le modèle et les données sont fournis par des volumes (`-v` ou `volumes` dans Compose).

2. Pourquoi la clé API n'est-elle jamais dans l'image ?

   Une clé intégrée à l'image pourrait être exposée dans ses couches ou lors de son partage. Elle est donc exclue du contexte Docker par `.dockerignore` et injectée au lancement depuis `.env`.

3. Livrer un modèle (TP4, TP5) : qu'est-ce que Docker ajoute à la liste ?

   Il faut aussi garantir la compatibilité du modèle avec la version de Python et les bibliothèques de l'image, puis rendre le fichier accessible au conteneur. Ici, le modèle est livré séparément et monté dans `/app/models` en lecture seule.

## 8. Le rendu Git

- Lien de la pull request : 
- Le tag `tp6` existe sur GitHub : 
- `git status` avant le commit : 

## 9. Ce qui reste flou



