# Compte rendu · TP6 : conteneuriser MaintAI (Docker, Docker Compose)

**Groupe :** G1  ·  **Membres :** Malak rhazouani  ·  **Date :** 12/9/2026

> Remplissez chaque partie dans ce fichier, puis rendez-le avec la pull request du TP6.
> Collez les sorties du terminal entre les lignes ``` (trois accents graves).

---

## 1. Mise en place (dans `TP/TP6`)

Sortie de `docker run hello-world` (première ligne) et de `docker version` (lignes Client et Server) :

```

C:\Users\USER\Downloads\S8-tp6>docker run hello-world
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


C:\Users\USER\Downloads\S8-tp6>docker version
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
FAILED tests/test_docker.py::test_dockerfile_installs_libraries_before_copying_the_code
FAILED tests/test_docker.py::test_api_listens_on_all_interfaces - StopIteration
FAILED tests/test_docker.py::test_secrets_data_and_models_stay_out_of_the_image
FAILED tests/test_docker.py::test_compose_mounts_the_model_and_names_the_api
FAILED tests/test_docker.py::test_ui_reads_the_api_url_from_the_environment
```



## 2. Image et conteneur (pendant le premier build)

1. Quelle différence entre une image et un conteneur ?
   Une image est un modèle figé, en lecture seule : le code, Python et les bibliothèques. C'est comme une recette ou une classe en programmation. Un conteneur est une image en cours d'exécution, comme un plat préparé ou un objet créé à partir de la classe. Une même image peut lancer plusieurs conteneurs (ici `api` et `ui` partagent `maintai:0.4.0`).
2. Pourquoi `COPY requirements-docker.txt` est-il placé avant `COPY maintai` ?
   À cause du cache des couches. Docker construit l'image ligne par ligne et réutilise une étape tant que rien n'a changé avant elle. Les dépendances changent rarement, le code souvent. En copiant d'abord requirements puis en lançant pip install, une modification du code ne relance pas l'installation des bibliothèques, et le build passe de plusieurs minutes à quelques secondes.
3. Pourquoi `requirements-docker.txt` contient-il `scikit-learn==1.8.0` et pas `scikit-learn>=1.5` ?
   Le modèle a été entraîné et enregistré (pickle ou joblib) avec la version 1.8.0. Le charger avec une autre version peut provoquer des erreurs ou des prédictions différentes. Fixer la version exacte garantit aussi qu'on reconstruit exactement la même image demain, alors que >=1.5 installerait la dernière version disponible au moment du build.
4. Pourquoi ni `mlflow`, ni `dvc`, ni `pytest` dans l'image ?
   Ce sont des outils de développement et d'entraînement (suivi des expériences, versionnement des données, tests). En production, l'API sert seulement à prédire. Les retirer donne une image plus légère, plus rapide à construire et à télécharger, et plus sûre, car il y a moins de code donc moins de failles possibles

## 3. Sprint 1 : le Dockerfile

Votre `Dockerfile` :

```dockerfile
# Image de MaintAI : le code et ses bibliothèques, sans les données ni le modèle.
# Construire : docker build -t maintai:0.4.0 .

# 1. L'image de départ : la même version de Python que sur les PC
FROM python:3.11-slim

# 2. Le dossier de travail dans l'image
WORKDIR /app

# 3. Les bibliothèques AVANT le code : cette étape lente reste en cache
COPY requirements-docker.txt .
RUN pip install --no-cache-dir -r requirements-docker.txt

# 4. Le code (l'API et l'interface)
COPY maintai ./maintai
COPY ui ./ui

# 5. Où trouver le modèle et les données : montés au lancement (volumes)
ENV MAINTAI_MODELS_DIR=/app/models \
    MAINTAI_DATA_PATH=/app/data/sensors.csv

# 6. L'API écoute sur toutes les adresses du conteneur, port 8000
EXPOSE 8000
CMD ["uvicorn", "maintai.api.main:app", "--host", "0.0.0.0", "--port", "8000"]

```

| Build | Durée | Taille de l'image (`docker images`) |
|---|---|---|
| premier build | 222,6 s (dont `pip install` 95,5 s) | 1,13 GB (contenu : 260 MB) |
| après une modification de `maintai/predict.py` | 5,5 s | 1,13 GB (contenu : 260 MB) |

Que signifie `CACHED` dans le journal du second build ?

`CACHED` signifie que Docker n'a pas réexécuté l'étape : il a réutilisé la couche du build précédent, car ni l'instruction ni les fichiers qu'elle copie n'ont changé. Au second build, `WORKDIR`, `COPY requirements-docker.txt` et `RUN pip install` sont `CACHED` ; seuls `COPY maintai` (le fichier modifié) et les étapes suivantes (`COPY ui`) sont refaits. D'où 5,5 s au lieu de 222 s. La taille ne change pas : seule la petite couche du code est remplacée.

```
#6 [3/6] COPY requirements-docker.txt .
#6 CACHED
#7 [2/6] WORKDIR /app
#7 CACHED
#8 [4/6] RUN pip install --no-cache-dir -r requirements-docker.txt
#8 CACHED
#9 [5/6] COPY maintai ./maintai
#9 DONE 2.0s
#10 [6/6] COPY ui ./ui
#10 DONE 0.1s
```

## 4. Sprint 1 : lancer un conteneur

Votre commande `docker run` :

```
docker run -d --name maintai-api -p 8000:8000 --env-file .env -v "%cd%\models:/app/models:ro" maintai:0.4.0
```

(en PowerShell : `-v "${PWD}\models:/app/models:ro"`)

```
INFO:     Started server process [1]
INFO:     Waiting for application startup.
INFO:     Application startup complete.
INFO:     Uvicorn running on http://0.0.0.0:8000 (Press CTRL+C to quit)
```

| Essai | Réponse |
|---|---|
| `GET /health` | `200` `{"status":"ok","model_loaded":true}` |
| `POST /v1/predict` sans clé | `401` `{"detail":"Clé API absente ou invalide"}` |
| `POST /v1/predict` avec la clé | `200` `{"failure_probability":0.9475,"alert":true,"threshold":0.3,"model_version":"2026-12-09T15:44:10Z"}` |

Relevé envoyé : `{"temperature_c": 72, "vibration_mm_s": 6, "load_pct": 85, "runtime_hours": 15000}`. (Avec `releve.json`, qui contient `temperature_c: 500`, l'API répond `422` : la validation Pydantic refuse une température > 150 °C, ce qui montre que la clé a bien été acceptée avant la validation.)

**Piège 1.** Sans l'option `-v ...models...`, que répondent `/health` et `/v1/predict` ? Pourquoi ?

```
GET  /health     → 200 {"status":"ok","model_loaded":false}
POST /v1/predict → 503 {"detail":"Modèle non chargé : lancez python -m maintai.train puis redémarrez l'API"}
```

Le conteneur démarre sans erreur, mais sans modèle : `models/` est exclu de l'image par `.dockerignore`, et `MAINTAI_MODELS_DIR=/app/models` désigne un dossier vide dans le conteneur. L'API reste vivante (`/health` répond 200, c'est pourquoi la panne est « silencieuse »), mais `model_loaded` vaut `false` et toute prédiction renvoie 503. Le modèle n'existe que sur le PC : il faut le monter avec un volume.

**Piège 2.** Avec `--host 127.0.0.1`, que disent `docker logs test` et `http://localhost:8002/health` ? Pourquoi ?

```
docker logs test → INFO:     Uvicorn running on http://127.0.0.1:8000 (Press CTRL+C to quit)
curl http://localhost:8002/health → aucune réponse (curl: (52) Empty reply from server)
docker exec test ... urlopen('http://127.0.0.1:8000/health') → b'{"status":"ok","model_loaded":true}'
```

Les logs disent que tout va bien : uvicorn a démarré. Mais dans un conteneur, `127.0.0.1` est la boucle locale **du conteneur**, pas celle du PC. Le trafic publié par `-p 8002:8000` arrive par l'interface réseau du conteneur (eth0), sur laquelle uvicorn n'écoute pas : la connexion est fermée sans réponse. Depuis l'intérieur du conteneur l'API répond, depuis le PC non. Il faut `--host 0.0.0.0` (toutes les interfaces).

## 5. Sprint 2 : Docker Compose

Votre `compose.yaml` :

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
      - ./models:/app/models:ro        # le modèle vient du PC, en lecture seule

  ui:
    image: maintai:0.4.0               # la même image, une autre commande
    command: ["python", "-m", "streamlit", "run", "ui/app.py",
              "--server.address=0.0.0.0", "--server.port=8501", "--server.headless=true"]
    environment:
      MAINTAI_API_URL: http://api:8000 # le nom du service, résolu par le réseau de Compose
    ports:
      - "8501:8501"
    volumes:
      - ./data:/app/data:ro            # les données de l'onglet « Données »
    depends_on:
      - api
```

Et dans `ui/app.py` :

```python
url = st.text_input("URL de l'API", os.getenv("MAINTAI_API_URL", "http://localhost:8000"))
```

Sortie de `docker compose ps` :

```
NAME        IMAGE           COMMAND                  SERVICE   CREATED          STATUS          PORTS
tp6-api-1   maintai:0.4.0   "uvicorn maintai.api…"   api       13 seconds ago   Up 11 seconds   0.0.0.0:8000->8000/tcp, [::]:8000->8000/tcp
tp6-ui-1    maintai:0.4.0   "python -m streamlit…"   ui        12 seconds ago   Up 10 seconds   0.0.0.0:8501->8501/tcp, [::]:8501->8501/tcp
```

Quelle URL affiche la barre latérale de l'interface ? D'où vient-elle ?

`http://api:8000`. Elle vient de la variable d'environnement `MAINTAI_API_URL`, définie dans `compose.yaml` (`environment:` du service `ui`) et lue par `ui/app.py` avec `os.getenv("MAINTAI_API_URL", "http://localhost:8000")`. Hors Docker, la variable n'existe pas et la valeur par défaut `http://localhost:8000` reste valable.

Résultat des deux commandes `docker compose exec ui ...` (avec `api` puis avec `localhost`). Pourquoi la seconde échoue-t-elle ?

```
> docker compose exec ui python -c "import httpx; print(httpx.get('http://api:8000/health').text)"
{"status":"ok","model_loaded":true}

> docker compose exec ui python -c "import httpx; print(httpx.get('http://localhost:8000/health').text)"
...
httpx.ConnectError: [Errno 111] Connection refused
```

Chaque conteneur a son propre réseau : dans le conteneur `ui`, `localhost` désigne le conteneur `ui` lui-même, où rien n'écoute sur le port 8000 (seul Streamlit écoute, sur 8501). L'API est dans un autre conteneur. Docker Compose crée un réseau commun (`tp6_default`) avec un DNS interne qui traduit le nom du service `api` en l'adresse IP du conteneur de l'API : c'est pourquoi il faut appeler `http://api:8000`. `localhost:8000` ne marche que depuis le PC, grâce au port publié.

Dernière ligne de `python -m pytest` à la fin du sprint 2 :

```
======================= 38 passed, 4 warnings in 44.65s =======================
```

## 6. Décision : l'ADR 005

Dans `docs/adr/005-image-docker.md`. Résumez ici votre décision en deux phrases :

Une seule image `maintai:0.4.0` (base `python:3.11-slim`, bibliothèques figées dont scikit-learn 1.8.0, sans outils de développement) contient le code de l'API et de l'interface, utilisée par les deux services de Compose avec deux commandes différentes. Le modèle et les données ne sont pas dans l'image mais montés au lancement par des volumes en lecture seule, et la clé arrive par `.env` : on peut ainsi changer de modèle sans reconstruire l'image.

## 7. Questions de compréhension

1. Qu'est-ce qui entre dans l'image, et qu'est-ce qui arrive au lancement ? Donnez le moyen pour chaque élément.
   - **Dans l'image (au build)** : Python 3.11 (`FROM python:3.11-slim`), les bibliothèques (`COPY requirements-docker.txt` + `RUN pip install`), le code `maintai/` et `ui/` (`COPY`), les chemins par défaut (`ENV MAINTAI_MODELS_DIR`, `MAINTAI_DATA_PATH`) et la commande de démarrage (`CMD`). Le reste est bloqué par `.dockerignore`.
   - **Au lancement (au run)** : le modèle (`-v ./models:/app/models:ro` ou `volumes:` dans Compose), les données (`./data:/app/data:ro`), la clé API et les origines CORS (`--env-file .env` ou `env_file: .env`), l'URL de l'API pour l'interface (`environment: MAINTAI_API_URL`), les ports (`-p 8000:8000`, `ports:`), et éventuellement une autre commande (`command:` pour le service `ui`).
2. Pourquoi la clé API n'est-elle jamais dans l'image ?
   Une image se partage (registre, collègues) et chaque couche se lit facilement (`docker history`, `docker save`, ou un `cat` dans un conteneur) : une clé copiée dans l'image serait lisible par tous ceux qui ont l'image, et la changer obligerait à reconstruire. C'est pourquoi `.env` est dans `.dockerignore` (et dans `.gitignore`) et que la clé est fournie au lancement par `--env-file` / `env_file:` : la même image sert avec une clé différente par environnement.
3. Livrer un modèle (TP4, TP5) : qu'est-ce que Docker ajoute à la liste ?
   Au TP4/TP5 on livrait le code (wheel), les versions figées des bibliothèques (`requirements.txt`), le modèle et ses métadonnées (`model_info.json`, run MLflow) et la version des données (DVC). Docker ajoute **l'environnement d'exécution entier** : le système (Debian slim), la version exacte de Python et les bibliothèques déjà installées, ainsi que la façon de lancer le service (commande, port, variables). On livre une image taguée (`maintai:0.4.0`) plus un fichier `compose.yaml` qui décrit comment l'assembler avec le modèle, les données et la clé ; ce qui tourne sur le PC tourne pareil sur un serveur.

## 8. Le rendu Git

- Lien de la pull request : …
- Le tag `tp6` existe sur GitHub : oui / non
- `git status` avant le commit : `.env`, `models/` ou `data/*.csv` apparaissaient-ils ? oui / non

## 9. Ce qui reste flou

…
