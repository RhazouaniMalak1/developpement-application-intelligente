# Exercices — Docker et Docker Compose

> Compte rendu du projet `TP6`, complété à partir de ses fichiers et des variantes `Dockerfile_A` à `Dockerfile_D` fournies séparément. Les observations et mesures ci-dessous sont celles de cet environnement ; aucune donnée du compte rendu d’une autre personne n’a été reprise.

## Exercice 1 — Quatre Dockerfile en panne

### Prédictions

| Fichier | Différence par rapport au Dockerfile correct | Build ? | Conteneur API reste lancé ? | `/health` accessible depuis le PC ? | Test qui échoue |
|---|---|---:|---:|---:|---|
| `Dockerfile_A` | Uvicorn écoute sur `127.0.0.1` au lieu de `0.0.0.0`. | Oui | Oui | Non : le port publié ne peut pas joindre le loopback du conteneur. | `test_api_listens_on_all_interfaces` |
| `Dockerfile_B` | Le dossier `ui` n’est pas copié dans l’image. | Oui | Oui | Oui pour l’API. | Aucun des tests actuels ; le service `ui` échoue au lancement car `ui/app.py` est absent. |
| `Dockerfile_C` | `maintai` est copié sous `/app/maintai_code`, alors que la commande importe `maintai.api.main`. | Oui | Non : Uvicorn quitte sur une erreur d’import. | Non | Aucun des tests actuels ; ceux-ci ne vérifient pas le chemin de destination du `COPY`. |
| `Dockerfile_D` | Le code est copié avant l’installation des dépendances. | Oui | Oui | Oui | Le test d’ordre échouerait si cette variante remplaçait `Dockerfile` : il attend `pip install` avant `COPY maintai`. |

Les variantes B et C peuvent donc laisser les tests verts : les tests inspectent quelques propriétés du Dockerfile, mais ne démarrent pas le service Compose UI et ne valident pas que le paquet est copié au chemin importable. D ne casse pas l’API, mais toute modification du code invalide aussi la couche d’installation placée après les `COPY`, ce qui peut réinstaller les dépendances à chaque build.

### Preuves d’exécution

Résultat des tests sur le Dockerfile du projet (pas sur les variantes) : `python -m pytest tests/test_docker.py -q` — `6 passed in 28.22 s`.

| Fichier | Build | État du conteneur / probe | Dernière ligne utile de `docker logs` |
|---|---|---|---|
| A | Succès | `Up`, mais `/health` ne répond pas depuis le PC sur le port publié | `Started server process` (Uvicorn écoute sur le loopback du conteneur) |
| B | Succès | `Up` ; `/health` répond HTTP 200 | `Started server process` |
| C | Succès | `Exited (1)` | `ModuleNotFoundError: No module named 'maintai'` |
| D | Succès | `Up` ; `/health` répond HTTP 200 | `Started server process` |

Les variantes ont été lancées avec des ports publiés 8101 à 8104. Les tests pytest n’ont pas été relancés en remplaçant le Dockerfile du projet par chaque variante : la colonne précédente décrit la couverture des tests, pas un résultat de pytest par variante. Le build D a passé `193,5 s` dans l’étape `RUN pip install`; cette étape venait après les copies du code.

### Réflexion

Un build réussi confirme seulement que Docker peut construire l’image. Il ne garantit pas que le processus démarre (cas C), que le port est joignable (cas A), ni que tous les services Compose disposent de leurs fichiers (cas B). Il faut combiner tests du Dockerfile, démarrage du conteneur et vérification de l’endpoint.

## Exercice 2 — Le cache, chronométré

### Prédictions

1. **Modification de `maintai/predict.py` avec le Dockerfile d’origine :** les couches d’installation des bibliothèques restent en cache ; Docker recopie le code et refait les étapes suivantes. Le build devrait durer quelques secondes (hors lenteur inhabituelle de la machine).
2. **Modification de `requirements-docker.txt` :** le `COPY` des dépendances est invalidé, puis `pip install` est relancé ; les couches suivantes sont également reconstruites. Le build peut durer plusieurs minutes.
3. **Modification du code avec `Dockerfile_D` :** le `COPY maintai` invalide la couche suivante, qui est l’installation des dépendances. Le build peut donc durer plusieurs minutes, même si seul le code a changé.

Un commentaire change le contenu du fichier : Docker compare les entrées de la couche, pas leur signification. L’ordre « dépendances, installation, puis code » permet de réutiliser l’installation lorsque seul le code change.

### Preuves d’exécution

| Cas | Durée mesurée | Étapes indiquées `CACHED` |
|---|---|---|
| 1 — changement de `maintai/predict.py`, Dockerfile d’origine | `21,66 s` | `FROM CACHED`, `WORKDIR CACHED`, `COPY requirements-docker.txt CACHED`, `RUN pip install CACHED`; `COPY maintai` est reconstruit |
| 2 — changement de `requirements-docker.txt` | `248,92 s` | `FROM CACHED`, `WORKDIR CACHED`; `COPY requirements-docker.txt` est reconstruit puis `RUN pip install` n’est pas en cache |
| 3 — Dockerfile D, étape `RUN pip install` | `193,5 s` | Dans cette variante, les `COPY` du code précèdent l’installation ; un changement de code invalide donc l’étape d’installation située après eux. |

### Réflexion

Docker met en cache les couches en fonction de leurs instructions et entrées. L’ordre du Dockerfile correct — dépendances, installation, puis code — permet de réutiliser l’étape coûteuse quand seul le code change. Les durées varient selon le réseau, le cache et la machine ; le comportement d’invalidation est le point important.

## Exercice 3 — La clé dans l’image ?

### Prédictions et explications

| Cas | Résultat attendu pour `/app/.env` | Explication |
|---|---|---|
| 1 — `COPY . .`, `.dockerignore` d’origine | Absent | `.dockerignore` exclut `.env` du contexte envoyé à Docker. |
| 2 — `COPY . .`, ligne `.env` retirée de `.dockerignore` | **Présent : la clé fuit dans l’image.** | La copie globale inclut alors le fichier secret. |
| 3 — `COPY` précis de `maintai` et `ui`, ligne `.env` retirée | Absent | Aucun des deux chemins copiés ne contient `.env`. |

La fuite nécessite donc les deux erreurs simultanément : une copie globale (`COPY . .`) et l’absence de `.env` dans `.dockerignore`. Dans le cas 2, `ls -A /app` doit montrer `.env` et `cat /app/.env` doit en afficher le contenu. Ne collez pas la valeur de la clé dans ce rendu : remplacez-la par `[masquée]`. Dans les cas 1 et 3, `cat /app/.env` doit signaler que le fichier n’existe pas.

Si une image contenant la clé a été publiée publiquement, toute personne ayant accès au registre peut la récupérer et lire la clé dans les couches de l’image. Supprimer l’image ne garantit pas que les copies déjà téléchargées disparaissent : il faut révoquer/renouveler la clé, puis reconstruire et publier une image propre.

### Preuves d’exécution

Résultats de l’essai local, sans recopier la valeur du secret :

```text
Cas 1 — Dockerfile d'origine :
ls -A /app : maintai requirements-docker.txt ui
cat /app/.env : absent

Cas 2 — copie globale avec .env retiré de .dockerignore :
ls -A /app : .dockerignore .env .env.example ... maintai ui
cat /app/.env : MAINTAI_API_KEY=[masquée]
               MAINTAI_CORS_ORIGINS=[masquée]

Cas 3 — COPY précis maintai/ui avec .env retiré :
.env absent de /app ; aucun secret copié par les deux chemins précis.
```

### Réflexion

La fuite du cas 2 nécessite deux conditions simultanées : une copie globale et l’absence d’exclusion de `.env`. Une image qui a contenu une clé doit être considérée comme compromise même après suppression du tag : il faut renouveler la clé et reconstruire une image propre.

## Exercice 4 — Le modèle change, le conteneur non

### Prédiction et explication

Le modèle est chargé une fois dans le gestionnaire `lifespan` de l’API, au démarrage. L’entraînement remplace les fichiers du volume sur le PC, mais le processus API continue à utiliser le prédicteur déjà chargé en mémoire : la prédiction et `model_version` ne changent donc pas immédiatement. Après `docker compose restart api`, l’API recharge les fichiers et `model_version` doit refléter le nouveau `trained_at` (si celui-ci diffère).

Charger le modèle une fois évite les accès disque et le chargement à chaque requête, ce qui accélère les prédictions. En production, la livraison d’un modèle doit inclure son déploiement puis le redémarrage ou le remplacement contrôlé des instances API, avec vérification de leur état de santé.

### Preuves d’exécution

| Moment | `failure_probability` | `model_version` |
|---|---:|---|
| Modèle initial | `0.9475` | `2026-12-10T11:06:23Z` |
| Après entraînement de la forêt, avant redémarrage | `0.9475` | `2026-12-10T11:06:23Z` |
| Après `docker compose restart api` | `0.9` | `2026-12-10T11:20:34Z` |

Durée pendant laquelle `/health` ne répond pas après le redémarrage : **11,43 s**.

### Réflexion

Le code de `maintai/api/main.py` charge le prédicteur une fois dans `lifespan`. Le volume rend les nouveaux fichiers visibles dans le conteneur, mais ne remplace pas l’objet déjà chargé en mémoire. Le redémarrage fait relire le modèle depuis le volume.

## Exercice 5 — Une image, deux API

### Prédiction

Avec le même jeu de données et les mêmes paramètres de modèle par défaut, le réentraînement produit les mêmes probabilités (l’entraînement est déterministe ici). Le seuil est toutefois différent : `0.3` pour le modèle initial et `0.97` pour le modèle strict. L’alerte dépend du seuil : elle diffère si la probabilité est au moins `0.3` mais inférieure à `0.97`. Si elle est en dehors de cet intervalle, les deux alertes sont identiques.

### Service Compose à ajouter

```yaml
  api_strict:
    image: maintai:0.4.0
    env_file: .env
    ports:
      - "8001:8000"
    volumes:
      - ./models_strict:/app/models:ro
```

Les deux services utilisent la même image ; leurs conteneurs diffèrent par le volume de modèle monté et le port publié sur le PC. Aucun nouveau build d’image n’est nécessaire. Pour changer le seuil sans réentraîner, il faudrait faire lire `MAINTAI_THRESHOLD` à `Predictor`/à la logique de prédiction au lieu d’utiliser uniquement le seuil enregistré dans `model_info.json` ; actuellement, `get_settings()` lit cette variable, mais `Predictor.load()` prend son seuil depuis le fichier du modèle.

### Preuves d’exécution

Sortie réelle de `docker compose ps` :

```text
tp6-api-1          maintai:0.4.0   Up ... (healthy) 0.0.0.0:8000->8000/tcp
tp6-api_strict-1   maintai:0.4.0   Up ...            0.0.0.0:8001->8000/tcp
tp6-ui-1           maintai:0.4.0   Up ...            0.0.0.0:8501->8501/tcp
```

Réponses réelles avec l’exemple valide du schéma de l’API (`72.5 °C`, `6.1 mm/s`, `85 %`, `15000 h`) :

```json
{"failure_probability": 0.9553, "alert": true, "threshold": 0.3, "model_version": "2026-12-10T11:31:57Z"}
{"failure_probability": 0.9553, "alert": false, "threshold": 0.97, "model_version": "2026-12-10T11:26:51Z"}
```

Le fichier `releve.json` fourni dans le projet contient `temperature_c: 500`, alors que `SensorReading` limite cette valeur à 150 °C ; envoyé tel quel, il reçoit une réponse HTTP 422. Les réponses ci-dessus utilisent donc l’exemple valide documenté dans `maintai/api/schemas.py`.

### Réflexion

Les deux instances partagent le même code et la même image, mais chargent des fichiers de modèle différents depuis leurs volumes respectifs. La probabilité est identique ici ; le seuil enregistré dans chaque `model_info.json` produit une alerte différente. `Predictor.load()` lit ce seuil depuis le fichier du modèle : modifier `MAINTAI_THRESHOLD` au lancement ne change donc pas le seuil d’un modèle déjà entraîné.

## Exercice 6 — Démarré ne veut pas dire prêt

### Prédiction

Avec le test utilisant `curl`, l’interface ne devrait pas démarrer : `python:3.11-slim` ne fournit pas `curl`, et l’image ne l’installe pas dans son Dockerfile. Le healthcheck échoue ; avec `start_period: 10s`, `interval: 5s` et `retries: 5`, Compose attend les échecs successifs avant de déclarer l’API unhealthy. La mesure attendue est de l’ordre de **30 à 35 secondes**.

La cause dans `docker inspect` est que l’exécutable `curl` est introuvable. `httpx`, en revanche, est explicitement installé dans `requirements-docker.txt`. Remplacer le test par :

```yaml
    healthcheck:
      test:
        [
          "CMD",
          "python",
          "-c",
          "import httpx; httpx.get('http://localhost:8000/health', timeout=2).raise_for_status()",
        ]
      interval: 5s
      timeout: 3s
      retries: 5
      start_period: 10s
```

Avec `depends_on` et `condition: service_healthy`, Compose attend alors le succès du healthcheck avant de démarrer `ui`. Installer `curl` dans l’image rendrait la commande de contrôle familière, mais augmenterait les dépendances, la taille et la maintenance de l’image ; utiliser `httpx` évite cet ajout puisqu’il est déjà présent.

Sans healthcheck, `depends_on` attend seulement que le conteneur API soit lancé. Si l’interface est ouverte avant que l’API soit prête, ses appels peuvent échouer temporairement ; l’utilisateur peut voir une erreur ou une absence de résultat jusqu’à ce que l’API réponde.

### Preuves d’exécution

- Test isolé avec le healthcheck `curl` et l’image du projet : état `unhealthy` après **31,9 s**, `FailingStreak=5`.
- Sortie du healthcheck dans `docker inspect` : `/bin/sh: 1: curl: not found`, code de sortie `1` (la commande du test termine explicitement par `exit 1`).
- Le conteneur utilisé pour cette mesure était temporaire et a été supprimé ; le `compose.yaml` du projet n’a pas été modifié.
- Avec le test `httpx` corrigé, `docker inspect` indiquait `Status=healthy`, `FailingStreak=0` après démarrage.
- Ligne `test` corrigée avec `httpx` : voir ci-dessus.
- Sortie de `docker compose ps` indiquant `healthy` : `tp6-api-1 ... Up ... (healthy)`.
- Durée après correction : l’API est passée à `healthy` dans environ 10 à 18 secondes avec `start_period: 10s`.

### Réflexion

`depends_on` sans condition de santé contrôle l’ordre de démarrage, pas la disponibilité applicative. Le healthcheck avec `httpx` vérifie réellement `/health` et Compose attend cet état avant de créer le service UI.

## Exercice 7 — Le conteneur qui s’arrête

### Prédictions

| Cas | État après l’arrêt du processus API | `/health` après 10 s |
|---|---|---|
| a — aucune politique de redémarrage | Le conteneur est arrêté (`Exited`). | Ne répond pas. |
| b — `restart: unless-stopped`, processus arrêté par SIGTERM | Docker relance le conteneur ; il revient à l’état `Up` après son redémarrage. | Répond de nouveau après le délai de redémarrage et de chargement du modèle. |
| c — `restart: unless-stopped`, puis `docker compose stop api` | Le conteneur reste arrêté manuellement. | Ne répond pas jusqu’à un `docker compose start api`/`up`. |

Configuration du cas b/c à ajouter au service `api` :

```yaml
    restart: unless-stopped
```

La politique ne relance pas le cas c, car un arrêt demandé explicitement par l’opérateur est respecté par `unless-stopped`. Pendant l’interruption du cas b, les relevés envoyés sans mécanisme de reprise côté client échouent ou expirent ; Docker ne les met pas en file d’attente. Une livraison avec redémarrage dure au minimum le temps d’arrêt/rechargement observé à l’exercice 4, auquel s’ajoute le délai de redémarrage observé à l’exercice 7 (et, le cas échéant, le temps de déploiement de l’image).

### Preuves d’exécution

| Cas | Ligne `api` de `docker compose ps -a` | `RestartCount` |
|---|---|---:|
| a | Cas non relancé séparément : aucune politique configurée donne normalement `Exited (X)` | Sans objet |
| b | `Up 5 seconds (health: starting)` après arrêt du processus Uvicorn | `1` |
| c | `Exited (0) 1 second ago` | `1` (inchangé après arrêt manuel) |

Durée d’indisponibilité du cas b : **8,53 s**.

### Réflexion

La politique `unless-stopped` relance un processus qui s’arrête de lui-même, mais respecte un arrêt explicite par l’opérateur. Docker ne met pas automatiquement en attente les requêtes échouées pendant la coupure : un client qui doit garantir leur livraison doit prévoir des retries.
