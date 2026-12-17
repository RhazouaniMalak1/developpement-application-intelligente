# Compte rendu — Séance 8 · Docker et Docker Compose

Relevé fait dans `TP6`, image `maintai:0.4.0`, relevé d’exemple :

```json
{"temperature_c": 72.5, "vibration_mm_s": 6.1, "load_pct": 85.0, "runtime_hours": 15000}
```

Le dossier n’est pas un dépôt git : la branche `exos` n’a pas pu être créée. Après chaque exercice, `Dockerfile`, `compose.yaml`, `.dockerignore`, `requirements-docker.txt` et `maintai/predict.py` ont été remis dans leur état d’origine. `data/sensors.csv` manquait (seul `.gitkeep` était présent) : le CSV du TP5, mêmes colonnes, a servi à entraîner le modèle.

Les six étapes vues par Docker sur le bon Dockerfile sont :

1. `FROM python:3.11-slim`
2. `WORKDIR /app`
3. `COPY requirements-docker.txt .`
4. `RUN pip install --no-cache-dir -r requirements-docker.txt`
5. `COPY maintai maintai`
6. `COPY ui ui`

---

## Exercice 1 · Quatre Dockerfile en panne

### Prédiction

| Fichier | La différence | Build | Conteneur lancé | `/health` | Test qui échoue |
|---|---|---|---|---|---|
| A | `CMD` écoute `127.0.0.1` au lieu de `0.0.0.0` | oui | oui | non, depuis le PC | `test_api_listens_on_all_interfaces` |
| B | il manque `COPY ui ./ui` | oui | oui | oui | aucun |
| C | `COPY maintai ./maintai_code` au lieu de `./maintai` | oui | non | non | aucun |
| D | le code est copié avant `pip install` | oui | oui | oui | `test_dockerfile_installs_libraries_before_copying_the_code` |

### Preuves

**Dockerfile_A**

- pytest : `1 failed, 5 passed in 14.84s` — `test_api_listens_on_all_interfaces` (`0.0.0.0` absent du `CMD`)
- build : 10,1 s, succès
- `docker ps -a` : `exo Up`, port `8002->8000`
- dernière ligne des logs : `INFO: Uvicorn running on http://127.0.0.1:8000`
- `/health` : `curl: (52) Empty reply from server`, code HTTP 000

**Dockerfile_B**

- pytest : `6 passed in 7.24s`
- build : 5,5 s, succès
- `docker ps -a` : `exo Up`, port `8002->8000`
- dernière ligne des logs : `INFO: Uvicorn running on http://0.0.0.0:8000`
- `/health` : `{"status":"ok","model_loaded":true}` HTTP 200
- Compose : `tp6-api-1` Up, `tp6-ui-1` `Exited (2)`
- dernière ligne de `docker compose logs ui` : `Error: Invalid value: File does not exist: ui/app.py`

**Dockerfile_C**

- pytest : `6 passed in 9.40s`
- build : 11,1 s, succès
- `docker ps -a` : `exo Exited (1)`
- dernière ligne des logs : `ModuleNotFoundError: No module named 'maintai'`
- `/health` : `curl: (7) Failed to connect`, code HTTP 000

**Dockerfile_D**

- pytest : `1 failed, 5 passed in 7.07s` — `assert 5 < 3` (le `pip install` est après le `COPY` du code)
- build : 524,8 s, succès (les bibliothèques sont réinstallées)
- `docker ps -a` : `exo Up`, port `8002->8000`
- dernière ligne des logs : `INFO: Uvicorn running on http://0.0.0.0:8000`
- `/health` : `{"status":"ok","model_loaded":true}` HTTP 200

### Réflexion

Les tests restent tous verts pour **B** et **C**.

- B : aucun test ne vérifie la présence de `COPY ui`. L’interface n’est absente que dans l’image, donc seulement au démarrage du service `ui`.
- C : le test cherche une ligne qui commence par `COPY maintai`. `COPY maintai ./maintai_code` passe. Le mauvais dossier ne casse rien avant le `import` fait par uvicorn.

**D** ne casse pas l’application : le code est au bon endroit et l’API répond. Il fait perdre du temps à chaque build, parce qu’un changement de code invalide l’étape `pip install`.

---

## Exercice 2 · Le cache, chronométré

### Prédiction

1. Commentaire dans `maintai/predict.py` : Docker refait à partir de `[5/6] COPY maintai`. Quelques secondes.
2. Commentaire dans `requirements-docker.txt` : Docker refait à partir de `[3/6] COPY requirements`, donc aussi `pip install`. Plusieurs minutes.
3. Avec Dockerfile_D, le code est copié avant `pip`. Un changement de `predict.py` refait aussi l’installation. Plusieurs minutes.

### Preuves

Durée = temps mesuré du `docker build` (le journal en mode plain n’affiche pas la ligne `FINISHED`).

**Cas 1 — commentaire à la fin de `predict.py` : 4,3 s**

Étapes CACHED : `[2/6] WORKDIR`, `[3/6] COPY requirements-docker.txt`, `[4/6] RUN pip install`.

Refait à partir de `[5/6] COPY maintai` (0,3 s), puis `[6/6] COPY ui` (0,2 s).

**Cas 2 — commentaire à la fin de `requirements-docker.txt` : 514,9 s**

Étape CACHED : `[2/6] WORKDIR` seulement.

Refait à partir de `[3/6] COPY requirements-docker.txt`. `[4/6] RUN pip install` a duré **278,5 s**.

**Cas 3 — Dockerfile_D**

Premier build, fichiers inchangés par rapport à l’exercice 1 : **79,8 s**, mais `[2/6]` à `[6/6]` sont CACHED (le temps vient surtout du dépaquetage de l’image, 31,1 s).

Second build, après le commentaire dans `predict.py` : **242,7 s**.

Étapes CACHED : `[2/6] WORKDIR`, `[3/6] COPY requirements-docker.txt`.

Refait à partir de `[4/6] COPY maintai`. `[6/6] RUN pip install` n’est pas en cache.

Sur Dockerfile_D les six étapes sont : FROM, WORKDIR, COPY requirements, COPY maintai, COPY ui, RUN pip.

### Réflexion

Docker compare le **contenu** du fichier (son empreinte), pas son sens. Un commentaire change les octets de `requirements-docker.txt`, donc l’étape `COPY` puis `pip install` sont refaites, même si aucune bibliothèque n’a changé.

Les trois durées expliquent l’ordre du Dockerfile : un changement de code coûte 4,3 s quand `pip` est avant le code, et 242,7 s quand le code est copié avant `pip`. Un changement de dépendances coûte de toute façon environ 9 minutes. On copie donc les bibliothèques d’abord : elles changent rarement, et le cache garde l’étape lente.

---

## Exercice 3 · La clé dans l’image ?

### Prédiction

| Cas | `.env` dans l’image ? |
|---|---|
| 1. `COPY . .`, `.dockerignore` d’origine | non |
| 2. `COPY . .`, ligne `.env` retirée de `.dockerignore` | oui |
| 3. les deux `COPY` d’origine, ligne `.env` retirée | non |

### Preuves

**Cas 1 — `ls -A /app`**

`.dockerignore`, `.env.example`, `.gitignore`, `COMPTE_RENDU.md`, `Dockerfile`, `README.md`, `compose.yaml`, `docs`, `maintai`, `pyproject.toml`, `pytest.ini`, `releve.json`, `requirements-docker.txt`, `requirements.txt`, `ui`, `web`.

Pas de `.env`. `cat /app/.env` : `cat: /app/.env: No such file or directory`.

**Cas 2 — `ls -A /app`**

Même liste, plus `.env`.

`cat /app/.env` a affiché la clé et la ligne CORS :

```text
MAINTAI_API_KEY=<clé présente, non recopiée dans ce compte rendu>
MAINTAI_CORS_ORIGINS=http://localhost:5500,http://127.0.0.1:5500
```

**Cas 3 — `ls -A /app`**

```text
maintai
requirements-docker.txt
ui
```

`cat /app/.env` : `cat: /app/.env: No such file or directory`.

L’image locale `maintai:fuite` a été supprimée après ces trois essais.

### Réflexion

La clé ne fuit que dans le **cas 2**. Il faut les deux erreurs en même temps :

- `COPY . .` copie tout ce que `.dockerignore` ne bloque pas ;
- retirer `.env` de `.dockerignore` enlève le blocage.

Une seule des deux protections suffit : des `COPY` précis n’emportent pas `.env` (cas 3), et `.dockerignore` le bloque même avec `COPY . .` (cas 1).

Si l’image du cas 2 est publiée sur un registre public, toute personne qui peut la tirer peut lire la clé (`docker history`, extraction des couches). Supprimer l’image du registre ne suffit pas : les copies déjà téléchargées restent, et la clé doit être changée.

---

## Exercice 4 · Le modèle change, le conteneur non

### Prédiction

`model_version` ne change pas tout de suite : `lifespan` charge le modèle une seule fois, au démarrage. Il change après `docker compose restart api`. Pendant le redémarrage, `/health` ne répond pas pendant quelques secondes.

### Preuves

Relevé envoyé aux trois étapes. Le fichier sur le disque, lui, passe de `2026-12-10T10:33:49Z` à `2026-12-10T10:34:47Z` dès l’entraînement de la forêt.

1. Avant, régression logistique :

```json
{"failure_probability": 0.9553, "alert": true, "threshold": 0.3, "model_version": "2026-12-10T10:33:49Z"}
```

2. Forêt entraînée, conteneur toujours le même :

```json
{"failure_probability": 0.9553, "alert": true, "threshold": 0.3, "model_version": "2026-12-10T10:33:49Z"}
```

3. Après `docker compose restart api` (la commande revient en 4,2 s) :

```json
{"failure_probability": 0.915, "alert": true, "threshold": 0.3, "model_version": "2026-12-10T10:34:47Z"}
```

`/health` ne répond pas pendant **9,3 s**.

Le modèle d’origine a été réentraîné (`python -m maintai.train`) puis l’API redémarrée. `/health` est revenu au bout de 7,2 s.

### Réflexion

Dans `lifespan` (`maintai/api/main.py`), `Predictor.load` est appelé au démarrage du processus, pas à chaque requête. Le modèle reste en mémoire : les réponses ne relisent pas `model.joblib`. C’est plus rapide.

En production, livrer un nouveau modèle ne suffit pas à copier les fichiers. Il faut redémarrer les conteneurs de l’API (ou les remplacer) pour qu’ils rechargent le modèle.

---

## Exercice 5 · Une image, deux API

### Prédiction

La probabilité est la même : les deux modèles sont une régression logistique entraînée sur les mêmes données, avec la même graine. L’alerte change, parce que le seuil enregistré est 0,3 d’un côté et 0,97 de l’autre. 0,9553 est au-dessus de 0,3 et en dessous de 0,97.

### Preuves

Service ajouté à `compose.yaml` (sans `build`, même image) :

```yaml
  api_strict:
    image: maintai:0.4.0
    env_file: .env
    ports:
      - "8001:8000"
    volumes:
      - ./models_strict:/app/models:ro
```

`docker compose ps` :

```text
NAME               IMAGE           SERVICE      STATUS         PORTS
tp6-api-1          maintai:0.4.0   api          Up             0.0.0.0:8000->8000/tcp
tp6-api_strict-1   maintai:0.4.0   api_strict   Up             0.0.0.0:8001->8000/tcp
tp6-ui-1           maintai:0.4.0   ui           Up             0.0.0.0:8501->8501/tcp
```

Port 8000 :

```json
{"failure_probability": 0.9553, "alert": true, "threshold": 0.3, "model_version": "2026-12-10T10:36:11Z"}
```

Port 8001 :

```json
{"failure_probability": 0.9553, "alert": false, "threshold": 0.97, "model_version": "2026-12-10T10:37:29Z"}
```

`compose.yaml` a été remis. Le dossier `models_strict` est resté sur le disque.

### Réflexion

Aucune image n’a été construite pour cet exercice : les deux conteneurs utilisent `maintai:0.4.0` déjà présente.

Ce qui les distingue : le port publié (8000 ou 8001), le volume (`./models` ou `./models_strict` monté sur `/app/models`), et donc le `model_info.json` lu au démarrage. La commande et l’image sont les mêmes.

Aujourd’hui le seuil utilisé à la prédiction est celui enregistré dans `model_info.json` (`Predictor.load` lit `info["threshold"]`). `MAINTAI_THRESHOLD`, dans `maintai/config.py`, n’est lu qu’à l’entraînement. Pour changer le seuil sans réentraîner, `predict` devrait comparer la probabilité à `get_settings().threshold`, c’est-à-dire à la variable d’environnement, et non à la valeur figée dans le fichier du modèle.

---

## Exercice 6 · Démarré ne veut pas dire prêt

### Prédiction (avant le `up` avec `curl`)

L’interface ne démarrera pas. `curl` n’est pas dans `python:3.11-slim`. Le healthcheck échoue, `api` ne devient jamais `healthy`, et `depends_on` avec `service_healthy` bloque `ui`.

Durée approximative : `start_period` 10 s, puis 5 essais espacés de 5 s, soit environ 35 s. Compose rend alors la main avec une erreur.

### Preuves

Ligne corrigée, avec `httpx` déjà installé par `requirements-docker.txt` :

```yaml
test: ["CMD", "python", "-c", "import httpx; httpx.get('http://localhost:8000/health').raise_for_status()"]
```

**Avec `curl`** — `docker compose up -d` : **34,1 s**, code de sortie 1.

```text
tp6-api-1   Up (unhealthy)
tp6-ui-1    Created
```

Message trouvé dans `State.Health` :

```text
exec: "curl": executable file not found in $PATH
```

(code de sortie -1, répété à chaque essai)

**Avec `python` / `httpx`** — `docker compose up -d` : **17,1 s**, code de sortie 0.

```text
tp6-api-1   Up (healthy)
tp6-ui-1    Up
```

### Réflexion

`curl` n’est pas dans l’image parce qu’elle part de `python:3.11-slim` et que le Dockerfile n’installe que les paquets de `requirements-docker.txt`. Rien n’appelle `apt-get install curl`.

Installer `curl` dans le Dockerfile donnerait une commande de healthcheck plus lisible. On y perd une couche en plus, une image plus lourde, et un paquet à tenir à jour. Réutiliser `httpx` ne rajoute rien : la bibliothèque est déjà là pour l’application.

Dans le TP6 sans healthcheck, `depends_on` attend seulement que le conteneur `api` soit lancé, pas que le modèle soit chargé. Si on ouvre l’interface trop tôt, elle appelle une API qui ne répond pas encore, ou qui répond 503 « Modèle non chargé ».

---

## Exercice 7 · Le conteneur qui s’arrête

### Prédiction

| Cas | Conteneur | `/health` |
|---|---|---|
| a. rien ajouté, SIGTERM | reste arrêté | ne répond plus |
| b. `restart: unless-stopped`, SIGTERM | redémarre | coupure de quelques secondes, puis 200 |
| c. `restart: unless-stopped`, mais `docker compose stop api` | reste arrêté | ne répond plus |

### Preuves

**a.** Après 10 s : `api` `Exited (0)`, `RestartCount=0`. `/health` : `curl: (7) Failed to connect`, HTTP 000.

**b.** `/health` ne répond pas pendant **7,6 s**, puis :

```json
{"status":"ok","model_loaded":true}
```

`api` est `Up`, `RestartCount=1`.

**c.** Après 10 s : `api` `Exited (0)`, `RestartCount=0`. `/health` : connexion refusée, HTTP 000.

La ligne ajoutée au service `api` pour b et c :

```yaml
restart: unless-stopped
```

`compose.yaml` a été remis ensuite.

### Réflexion

Dans le cas c, Docker ne relance pas l’API parce que `unless-stopped` ne relance pas un conteneur arrêté explicitement. `docker compose stop` est un arrêt demandé. Le SIGTERM du cas b, lui, ressemble à une panne : le processus 1 meurt, Docker le relance.

Pendant les 7,6 s du cas b, les relevés envoyés par les machines n’arrivent pas (connexion refusée). Ils sont perdus, sauf si l’émetteur réessaie.

Une livraison de nouveau modèle, c’est le redémarrage de l’exercice 4 : **9,3 s** sans `/health`, le temps de relancer uvicorn et de recharger le modèle. L’exercice 7 montre qu’un redémarrage après panne dure **7,6 s**. Dans les deux cas, l’API est indisponible de l’ordre de 8 à 9 secondes.
