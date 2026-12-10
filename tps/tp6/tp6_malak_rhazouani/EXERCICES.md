# TP6 · Séance 8 — Docker et Docker Compose

Réponses aux 7 exercices.

---

## Exercice 1 · Quatre Dockerfile en panne

| Cas | Panne | Build | Conteneur | `/health` | pytest | Quand voit-on l'erreur ? |
|---|---|---|---|---|---|---|
| A | `CMD` avec `--host 127.0.0.1` | OK (2,6 s) | Up | `curl: (52) Empty reply from server` | 1 failed, 5 passed (`test_api_listens_on_all_interfaces`) | À la première requête |
| B | Ligne `COPY ui ./ui` supprimée | OK (2,4 s, 5 étapes) | Up | OK | 6 passed | Seulement en lançant l'interface |
| C | `COPY maintai ./maintai_code` | OK (2,8 s) | Exited (1) | `curl: (7) Failed to connect` | 6 passed | Au démarrage |
| D | Code copié avant `pip install` | 265,9 s (pip refait : 162,7 s) | Up | OK | 1 failed, 5 passed (`test_dockerfile_installs_libraries_before_copying_the_code`, `assert 5 < 3`) | Au build suivant (lenteur) |

Lignes utiles des logs :
- A : `Uvicorn running on http://127.0.0.1:8000`
- B (avec docker compose) : `Error: Invalid value: File does not exist: ui/app.py`
- C : `ModuleNotFoundError: No module named 'maintai'`

**Réfléchir**
- B et C laissent tous les tests verts, car pytest lit le Dockerfile comme du texte sans construire ni lancer l'image.
- C commence bien par `COPY maintai`, mais aucun test ne vérifie la destination. Aucun test ne vérifie non plus que `ui` est copié (B).
- D ne casse rien, mais fait perdre du temps à chaque build.
- « Empty reply » veut dire que le conteneur tourne mais que personne n'écoute sur la bonne adresse. « Failed to connect » veut dire que le conteneur est arrêté.



---

## Exercice 2 · Le cache, chronométré

| Cas | Modification | Durée du build | Étapes en cache | Étapes refaites |
|---|---|---|---|---|
| 1 | Commentaire dans `maintai/predict.py` | 1,5 s | [2/6] [3/6] [4/6] | [5/6] [6/6] |
| 2 | Commentaire dans `requirements-docker.txt` | 156,3 s | [2/6] seulement | `pip install` (118,3 s) et la suite |
| 3 | Dockerfile_D + commentaire dans `predict.py` | 159,9 s | [2/6] [3/6] | `pip install` (119,2 s) et la suite |

**Réfléchir**
- Docker compare le contenu des fichiers (une empreinte), pas leur sens. Un simple commentaire suffit à invalider une couche et toutes les suivantes.
- Avec les bibliothèques installées avant le code, modifier le code coûte 1,5 s au lieu de 159,9 s.

---

## Exercice 3 · La clé dans l'image ?

| Cas | `COPY` | `.env` dans `.dockerignore` ? | `.env` dans l'image ? | Remarque |
|---|---|---|---|---|
| 1 | `COPY . .` | Oui (d'origine) | Non (`cat: /app/.env: No such file or directory`) | Beaucoup de fichiers inutiles copiés (compte rendu, sauvegardes, docs, web) |
| 2 | `COPY . .` | Non (retiré) | **Oui : `cat` affiche la clé → FUITE** | |
| 3 | `COPY` d'origine | Non (retiré) | Non | `ls` montre seulement `maintai`, `requirements-docker.txt` et `ui` |

**Réfléchir**
- La clé fuit seulement dans le cas 2 : il faut deux erreurs en même temps (`COPY . .` et `.env` retiré du `.dockerignore`).
- Si l'image est publiée sur un registre public, n'importe qui peut lire la clé.
- Supprimer l'image ne suffit pas, car elle a pu être téléchargée entre-temps : il faut changer la clé.


---

## Exercice 4 · Le modèle change, le conteneur non

| Réponse | Situation | `failure_probability` | `model_version` |
|---|---|---|---|
| 1 | Modèle d'origine | 0,9645 | 2026-12-10T14:03:51Z |
| 2 | Forêt entraînée, API non redémarrée | 0,9645 (identique) | 2026-12-10T14:03:51Z |
| 3 | Après `docker compose restart api` | 0,855 | 2026-12-10T14:55:18Z |

Interruption pendant le redémarrage : environ 2,4 s (Restarting en 2,1 s, puis `/health` répond 0,26 s plus tard).

Remarque : `releve.json` contient 500 °C, valeur refusée par l'API (erreur 422, maximum 150). J'ai utilisé une copie avec 75 °C.

**Réfléchir**
- Le modèle est chargé une seule fois, au démarrage (fonction `lifespan`, `Predictor.load`). C'est pour cela que les réponses sont rapides : aucune requête ne relit le fichier.
- En production, chaque nouveau modèle demande un redémarrage de l'API (une courte coupure), mais pas de rebuild de l'image.



---

## Exercice 5 · Une image, deux API

Service ajouté dans `compose.yaml` : `api_strict`, image `maintai:0.4.0`, `env_file: .env`, port `"8001:8000"`, volume `./models_strict:/app/models:ro`.

| Service | Port | `failure_probability` | `threshold` | `alert` |
|---|---|---|---|---|
| `api` | 8000 | 0,9645 | 0,3 | true |
| `api_strict` | 8001 | 0,9645 | 0,97 | false |

Modèle strict : precision 1,0, mais recall 0,081.

**Réfléchir**
- Aucune nouvelle image n'est construite : seuls le port et le dossier monté changent.
- La probabilité est la même, mais l'alerte est différente : le seuil change la décision, pas le calcul.
- Pour changer le seuil sans réentraîner le modèle, on peut le lire dans la variable `MAINTAI_THRESHOLD` (`maintai/config.py`).


---

## Exercice 6 · Démarré ne veut pas dire prêt

| Healthcheck | Durée de `docker compose up -d` | État de `api` | État de `ui` |
|---|---|---|---|
| Avec `curl` | 31,5 s, puis `dependency failed to start: container tp6-api-1 is unhealthy` | Up (unhealthy) | Created (jamais lancé) |
| Avec `python` + `httpx` | 6,7 s | Healthy (6,2 s) | Started (6,3 s) |

- Cause de l'échec : `exec: "curl": executable file not found in $PATH`
- Ligne corrigée :
  ```yaml
  test: ["CMD", "python", "-c", "import httpx; httpx.get('http://localhost:8000/health').raise_for_status()"]
  ```
- `docker inspect` après correction : `"Status":"healthy"`, ExitCode 0 toutes les 5 s.

**Réfléchir**
- `python:3.11-slim` est une image minimale, sans `curl`.
- Installer `curl` rendrait le test plus simple, mais l'image serait plus lourde et aurait un programme de plus à sécuriser.
- Sans healthcheck, l'interface pouvait démarrer avant que l'API soit prête, et afficher une erreur de connexion.


---

## Exercice 7 · Le conteneur qui s'arrête

| Cas | Configuration | État de `api` | `/health` |
|---|---|---|---|
| (a) | Sans `restart` | Exited (0) | Failed to connect |
| (b) | `restart: unless-stopped` | Up 5 seconds, RestartCount=1 | Revenu après ≈ 0,7 s |
| (c) | `unless-stopped` + `docker compose stop api` | Exited (0) | Failed to connect |

**Réfléchir**
- `unless-stopped` ne relance pas un conteneur arrêté volontairement (cas c).
- Pendant la coupure, les relevés envoyés échouent, et ils sont perdus si le client ne réessaie pas.
- Livrer un nouveau modèle coûte environ 2,4 s d'interruption (exercice 4).



---

## Bilan

- **Ex. 1** : un build réussi et des tests verts ne suffisent pas ; il faut lancer le conteneur et lire les logs.
- **Ex. 2** : bibliothèques avant le code dans le Dockerfile, pour garder le cache (1,5 s au lieu de 159,9 s).
- **Ex. 3** : la clé fuit seulement avec `COPY . .` et `.env` hors du `.dockerignore` ; une clé qui a fuité se change.
- **Ex. 4** : le modèle est lu au démarrage ; un nouveau modèle demande un restart (≈ 2,4 s), pas un rebuild.
- **Ex. 5** : une image, plusieurs API : seuls les ports, les volumes et les variables changent.
- **Ex. 6** : « Up » ne veut pas dire « prêt » ; un healthcheck avec un outil présent dans l'image règle le problème.
- **Ex. 7** : `restart: unless-stopped` relance après un arrêt imprévu, mais respecte un `stop` volontaire.
