# Séance 8 · Exercices Docker et Docker Compose

**Groupe G1 · Hamdaoui Hiba**

Les essais ont été réalisés dans une copie de TP6, avec le projet Compose `tp6-s8-essais`. Le port 8000 étant déjà occupé, les mesures utilisent 18000 pour l’API, 18001 pour l’API stricte, 18002 pour les variantes et 18501 pour Streamlit. La clé utilisée pour les essais est factice. Ce dossier de travail n’était pas un dépôt Git accessible, donc les variantes et les entraînements ont été isolés dans une copie. Les conteneurs de l’exercice 5 réutilisent l’image `maintai:0.4.0` sous le tag local `maintai:s8-local`.

## 1. Quatre Dockerfiles en panne

**Prédictions**

| Variante | Différence | Build | API lancée | /health depuis le PC | Test attendu en échec |
|---|---|---|---|---|---|
| A | Écoute sur 127.0.0.1 | Oui | Oui | Non | `test_api_listens_on_all_interfaces` |
| B | Copie de l’interface absente | Oui | Oui | Oui | Aucun |
| C | Code copié dans `maintai_code` | Oui | Non | Non | Aucun |
| D | Installation après la copie du code | Oui | Oui | Oui | `test_dockerfile_installs_libraries_before_copying_the_code` |

### Variante A

```text
pytest > ======================== 1 failed, 5 passed in 13.42s =========================
Build > réussi en 5.31 s
docker ps -a > tp6-s8-variant Up 21 seconds
docker logs > INFO:     Uvicorn running on http://127.0.0.1:8000 (Press CTRL+C to quit)
/health > Remote end closed connection without response
```

### Variante B

```text
pytest > ============================== 6 passed in 5.34s ==============================
Build > réussi en 2.77 s
docker ps -a > tp6-s8-variant Up 7 seconds
docker logs > INFO:     172.17.0.1:34966 - "GET /health HTTP/1.1" 200 OK
/health > HTTP 200 {"status":"ok","model_loaded":true}
```

Sortie de `docker compose ps -a`

```text
NAME                  IMAGE              COMMAND                  SERVICE   CREATED         STATUS                     PORTS
tp6-s8-essais-api-1   maintai:s8-local   "uvicorn maintai.api…"   api       8 seconds ago   Up 7 seconds               127.0.0.1:18000->8000/tcp
tp6-s8-essais-ui-1    maintai:s8-local   "python -m streamlit…"   ui        8 seconds ago   Exited (2) 3 seconds ago
```

Sortie de `docker compose logs ui`

```text
ui-1  | Usage: streamlit run [OPTIONS] [TARGET] [ARGS]...
ui-1  | Try 'streamlit run --help' for help.
ui-1  | 
ui-1  | Error: Invalid value: File does not exist: ui/app.py
```

### Variante C

```text
pytest > ============================== 6 passed in 5.47s ==============================
Build > réussi en 2.77 s
docker ps -a > tp6-s8-variant Exited (1) 20 seconds ago
docker logs > ModuleNotFoundError: No module named 'maintai'
/health > <urlopen error timed out>
```

### Variante D

```text
pytest > ========================= 1 failed, 5 passed in 4.74s =========================
Build > réussi en 205.59 s
docker ps -a > tp6-s8-variant Up 7 seconds
docker logs > INFO:     172.17.0.1:48282 - "GET /health HTTP/1.1" 200 OK
/health > HTTP 200 {"status":"ok","model_loaded":true}
```

A écoute sur la boucle locale du conteneur. B conserve une API fonctionnelle, mais Streamlit cherche un fichier absent. C échoue à l’import au démarrage. Les tests de B et C passent car le test Streamlit lit un fichier sur le PC et le test d’ordre reconnaît la ligne `COPY maintai` même si sa destination a changé. D fait réinstaller les dépendances après un changement dans le code.

## 2. Le cache, chronométré

**Prédictions.** Le commentaire Python invalide `COPY maintai`. Avec le Dockerfile normal, l’installation est réutilisée. Le commentaire dans les exigences invalide `COPY requirements-docker.txt` et relance l’installation. Avec D, le changement Python relance aussi l’installation.

| Cas | Durée totale | Étapes CACHED |
|---|---|---|
| Commentaire dans predict.py | 3.42 s | `[2/6] WORKDIR /app`, `[3/6] COPY requirements-docker.txt .`, `[4/6] RUN pip install --no-cache-dir -r requirements-docker.txt` |
| Commentaire dans requirements-docker.txt | 336.95 s | `[2/6] WORKDIR /app`, `[3/6] COPY requirements-docker.txt .` |
| Commentaire dans predict.py avec D | 330.34 s | `[2/6] WORKDIR /app`, `[3/6] COPY requirements-docker.txt .` |

Premier essai pour le cas « changement des dépendances » en échec après 81.17 s.

```text
#8 76.86 pip._vendor.urllib3.exceptions.ReadTimeoutError: HTTPSConnectionPool(host='files.pythonhosted.org', port=443): Read timed out.
```

Le tableau indique le temps de la relance réussie. Cette relance réutilise la copie de requirements-docker.txt réalisée pendant le premier essai, puis reprend l’installation des dépendances.

Docker compare le contenu du fichier. Un commentaire laisse les dépendances identiques pour pip, mais change le fichier pour Docker. Installer les dépendances avant de copier le code garde l’étape coûteuse en cache lors d’un changement de code. Les durées sont mesurées de l’appel de la commande à son retour. La relance du cas `requirements-docker.txt` et le build modifié de D ont tourné en partie en parallèle. Le réseau et l’export de l’image influencent aussi ces durées.

## 3. La clé dans l’image ?

**Prédictions.** Cas 1, absente grâce à `.dockerignore`. Cas 2, présente. Cas 3, absente grâce aux copies ciblées.

### Cas 1

```text
$ ls -A /app
.dockerignore
Dockerfile
compose.yaml
maintai
pytest.ini
requirements-docker.txt
results.json
ui
$ cat /app/.env
cat: /app/.env: No such file or directory
```

### Cas 2

```text
$ ls -A /app
.dockerignore
.env
Dockerfile
compose.yaml
maintai
pytest.ini
requirements-docker.txt
results.json
ui
$ cat /app/.env
MAINTAI_API_KEY=cle-factice-s8
```

### Cas 3

```text
$ ls -A /app
maintai
requirements-docker.txt
ui
$ cat /app/.env
cat: /app/.env: No such file or directory
```

Le fichier results.json visible dans les copies larges contient les mesures du script d’essai.

La fuite exige ici deux changements simultanés, une copie de tout le contexte et le retrait de l’exclusion du fichier. Un registre public permet à quiconque récupère l’image de lire ce fichier. Si la clé était réelle, il faudrait la révoquer et en créer une nouvelle, car l’image peut avoir été copiée.

## 4. Le modèle change, le conteneur non

Les requêtes des exercices 4 et 5 utilisent l’exemple de Swagger fourni par l’API.

**Prédiction.** La probabilité et la version restent stables après l’entraînement sur le PC. Après le redémarrage de l’API, la version change et la probabilité peut changer.

**Avant l’entraînement**

```text
HTTP 200 {"failure_probability":0.9553,"alert":true,"threshold":0.3,"model_version":"2026-12-09T15:29:25Z"}
```

**Après l’entraînement de la forêt, avant redémarrage**

```text
HTTP 200 {"failure_probability":0.9553,"alert":true,"threshold":0.3,"model_version":"2026-12-09T15:29:25Z"}
```

**Après le redémarrage**

```text
HTTP 200 {"failure_probability":0.915,"alert":true,"threshold":0.3,"model_version":"2026-12-10T10:03:23Z"}
```

Indisponibilité de /health mesurée par sondage HTTP local pendant le redémarrage **7.12 s**.

La version et la probabilité observées avant redémarrage sont identiques à celles du premier appel. Après le redémarrage, la réponse indique la version chargée depuis le volume.

La régression logistique a ensuite été réentraînée dans la copie et l’API a été redémarrée. Le sondage mesure approximativement le temps entre le premier échec observé et le retour d’une réponse HTTP 200. Le montage expose les fichiers modifiés au conteneur. La fonction `lifespan` charge le prédicteur en mémoire au démarrage. Les requêtes réutilisent cet objet sans relire le disque. Pour livrer un nouveau modèle dans cette configuration, l’équipe déploie ses fichiers et redémarre l’API.

## 5. Une image, deux API

**Prédiction.** Pour deux entraînements identiques, la probabilité reste la même. L’alerte change si la probabilité atteint le seuil normal mais reste sous 0,97.

```yaml
  api_strict:
    image: maintai:s8-local
    env_file: .env
    ports:
      - "127.0.0.1:18001:8000"
    volumes:
      - ./models_strict:/app/models:ro
```

```text
NAME                         IMAGE              COMMAND                  SERVICE      CREATED         STATUS          PORTS
tp6-s8-essais-api-1          maintai:s8-local   "uvicorn maintai.api…"   api          2 minutes ago   Up 53 seconds   127.0.0.1:18000->8000/tcp
tp6-s8-essais-api_strict-1   maintai:s8-local   "uvicorn maintai.api…"   api_strict   8 seconds ago   Up 7 seconds    127.0.0.1:18001->8000/tcp
tp6-s8-essais-ui-1           maintai:s8-local   "python -m streamlit…"   ui           2 minutes ago   Up 2 minutes    127.0.0.1:18501->8501/tcp
```

**API normale**

```text
HTTP 200 {"failure_probability":0.9553,"alert":true,"threshold":0.3,"model_version":"2026-12-10T10:04:24Z"}
```

**API stricte**

```text
HTTP 200 {"failure_probability":0.9553,"alert":false,"threshold":0.97,"model_version":"2026-12-10T10:05:10Z"}
```

Sur le relevé de Swagger, les probabilités sont identiques et les alertes diffèrent.

Aucune construction d’image pour cet exercice. Les deux conteneurs diffèrent par le port publié et par le dossier monté. Pour changer le seuil au lancement, `Predictor.load()` pourrait lire `MAINTAI_THRESHOLD` lorsqu’elle est définie et utiliser le seuil du JSON sinon.

## 6. Démarré ne veut pas dire prêt

**Prédiction.** Avec `curl` absent, l’API sera déclarée `unhealthy` après les échecs du contrôle, autour d’une trentaine de secondes. Compose garde l’interface en attente.

```text
OCI runtime exec failed: exec failed: unable to start container process: exec: "curl": executable file not found in $PATH
```

Avec curl, l’API est passée à unhealthy et le conteneur Streamlit est resté à l’état Created.

Contrôle corrigé

```yaml
test: ["CMD", "python", "-c", "import httpx; httpx.get('http://127.0.0.1:8000/health', timeout=2).raise_for_status()"]
```

La commande docker compose up -d a pris **33.8 s** avec curl et **13.97 s** avec Python.

État des services avec le contrôle corrigé

```text
NAME                  IMAGE              COMMAND                  SERVICE   CREATED          STATUS                    PORTS
tp6-s8-essais-api-1   maintai:s8-local   "uvicorn maintai.api…"   api       14 seconds ago   Up 12 seconds (healthy)   127.0.0.1:18000->8000/tcp
tp6-s8-essais-ui-1    maintai:s8-local   "python -m streamlit…"   ui        13 seconds ago   Up 1 second               127.0.0.1:18501->8501/tcp
```

L’image Python slim contient un environnement minimal. Installer curl donnerait un outil de diagnostic en plus et ajouterait des paquets à l’image. Sans contrôle de santé, l’interface peut démarrer pendant le chargement du modèle. Une prédiction envoyée trop tôt peut échouer faute de connexion. Le contrôle HTTP vérifie la réponse de l’API. Si le modèle est absent, `/health` peut renvoyer 200 avec `model_loaded: false`.

## 7. Le conteneur qui s’arrête

**Prédictions.** Sans politique, l’API reste arrêtée. Avec `unless-stopped`, Docker relance le processus interrompu. Après un arrêt manuel avec Compose, l’API reste arrêtée.

### Sans politique de redémarrage

```text
tp6-s8-essais-api-1   maintai:s8-local   "uvicorn maintai.api…"   api       28 seconds ago   Exited (0) 10 seconds ago   
/health > <urlopen error timed out>
```

### Avec unless-stopped, puis SIGTERM

```text
tp6-s8-essais-api-1   maintai:s8-local   "uvicorn maintai.api…"   api       35 seconds ago   Up 15 seconds   127.0.0.1:18000->8000/tcp
/health > HTTP 200 {"status":"ok","model_loaded":true}
```

Nombre de redémarrages **1**. Indisponibilité de /health **5.72 s**.

### Avec unless-stopped, puis arrêt manuel

```text
tp6-s8-essais-api-1   maintai:s8-local   "uvicorn maintai.api…"   api       29 seconds ago   Exited (0) 11 seconds ago   
/health > <urlopen error timed out>
```

Docker respecte l’arrêt explicite demandé par l’opérateur. Pendant le redémarrage, les requêtes peuvent échouer. Les machines doivent les garder et les réessayer si l’on veut récupérer les relevés. La durée d’indisponibilité liée à une livraison du modèle est celle mesurée lors du redémarrage de l’exercice 4. L’exercice 7 mesure le rétablissement automatique après l’arrêt du processus.

