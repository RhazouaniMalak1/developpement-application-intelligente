# Compte rendu · TP7 · Intégration continue, surveillance et déploiement

**Groupe G1** · Hamdaoui Hiba · 16 décembre 2026 · 18:20

## 1. Mise en place

Le workflow se trouve dans `.github/workflows/ci.yml` à la racine du dépôt. Les commandes Python s’exécutent dans `tp7/`. L’installation du projet avec `python -m pip install -e .` a permis aux tests de retrouver la version du paquet et la commande déclarée.

Dernière ligne de `python -m pytest` en local, après installation et corrections du sprint 2

```text
======================= 50 passed, 4 warnings in 55.68s =======================
```

## 2. Sprint 1 : le fichier ci.yml

Le workflow se trouve dans `.github/workflows/ci.yml`. Les commandes s’exécutent dans `tp7/`, où se trouvent le code et le fichier `requirements.txt`.

```yaml
# Intégration continue de MaintAI (TP7).
# GitHub ne lit ce fichier qu'à la racine du dépôt : .github/workflows/ci.yml
# À chaque push sur main et à chaque pull request : lint, entraînement, tests, image Docker.
# À chaque tag v* (v0.5.0, v0.5.1...) : l'image est en plus publiée sur ghcr.io.

name: ci

on:
  push:
    branches: [main]
    tags: ["v*"]
  pull_request:

defaults:
  run:
    working-directory: tp7          # le projet est dans ce dossier du dépôt

jobs:
  test:
    runs-on: ubuntu-latest             # une machine Linux neuve, prêtée par GitHub
    steps:
      - uses: actions/checkout@v5      # 1. récupérer le code du commit
      - uses: actions/setup-python@v6  # 2. installer Python, comme sur nos PC
        with:
          python-version: "3.11"
          cache: pip
          cache-dependency-path: tp7/requirements.txt
      - run: python -m pip install -r requirements.txt
      - run: python -m pip install -e .
      - run: ruff check maintai tests ui
      - run: python -m maintai.dataset
      - run: python -m maintai.train
      - run: pytest
      - uses: actions/upload-artifact@v6       # 7. le modèle produit, téléchargeable depuis la page du run
        with:
          name: maintai-modele
          path: |
            tp7/models/
            tp7/data/sensors.csv

  image:
    needs: test
    runs-on: ubuntu-latest
    permissions:
      contents: read
      packages: write
    steps:
      - uses: actions/checkout@v5
      - run: docker build -t maintai:ci .
      - name: Publier l'image (tags v* seulement)
        if: startsWith(github.ref, 'refs/tags/v')
        run: |
          IMAGE=ghcr.io/${GITHUB_REPOSITORY_OWNER,,}/maintai:${GITHUB_REF_NAME}
          echo "${{ secrets.GITHUB_TOKEN }}" | docker login ghcr.io -u "${{ github.actor }}" --password-stdin
          docker tag maintai:ci "$IMAGE"
          docker push "$IMAGE"
          echo "Image publiée : $IMAGE"
```

### Premier run de GitHub Actions

Le premier run a été déclenché par le push du commit `73991ed` sur `main`. Aucune pull request n’avait encore déclenché le workflow.

| Question | Réponse |
|---|---|
| Lien du run | [ci nº 1](https://github.com/hibahamd19/maintAI/actions/runs/49835922321) |
| Durée | 1 min 30 s au total, dont 1 min 26 s pour le job `test` |
| Étape en échec | [Run pytest](https://github.com/hibahamd19/maintAI/actions/runs/49835922321/job/153556192139#step:9:1) a renvoyé le code 1 après la réussite du lint et de l’entraînement. |
| Étapes et job « skipped » | GitHub a ignoré `actions/upload-artifact@v6` et `Post Run actions/setup-python@v6`. Le job `image` dépend de la réussite de `test` (`needs: test`), donc Docker n’a pas construit l’image. |
| Tests en échec | 5 tests de `tests/test_monitoring.py` ont échoué. Les 45 autres ont réussi. |

### Détail des échecs du job `test`

| Test | Résultat observé |
|---|---|
| `test_each_request_is_logged_with_its_status_and_duration` | Le test ne trouve aucune entrée du journal `maintai` (`StopIteration`). |
| `test_stats_count_requests_and_server_errors` | Le compteur reste à 0 après trois requêtes. |
| `test_each_prediction_is_written_to_the_log` | Le fichier de journalisation des prédictions est introuvable (`FileNotFoundError`). |
| `test_hotter_machines_drift_on_temperature_only` | Le test ne détecte pas la dérive attendue sur la température. |
| `test_drift_command_exit_code` | La commande renvoie 0 alors que le test attend 1 en cas de dérive. |

Extrait du journal de `pytest` sur GitHub Actions

```text
================== 5 failed, 45 passed, 4 warnings in 14.34s ===================
```

**Piège.** Avec `ci.yml` resté dans `TP/TP7/.github/workflows/`, que montre l’onglet Actions ? Pourquoi ?

Aucun run de ce workflow n’apparaît dans l’onglet Actions. GitHub cherche les workflows dans `.github/workflows/` à la racine du dépôt. Placer le fichier sous `tp7/.github/workflows/` aurait le même effet.

Pourquoi ne faut-il pas fusionner une pull request rouge ?

Ici, les tests échouent et la construction Docker n’a pas été vérifiée. Fusionner risquerait d’introduire une régression dans `main`. Il faut examiner le journal, corriger la cause de l’échec et vérifier que les deux jobs réussissent avant de fusionner.

## 3. Sprint 2 · Surveillance

J’ai démarré uniquement le service `api` avec Docker Compose, à partir de l’image locale `maintai:ci` et du code du dépôt monté en lecture seule. Les essais utilisent un journal temporaire vide et 5 000 relevés de référence. Le simulateur s’exécute dans le conteneur, avec la clé fournie par l’environnement.

### Journal et compteurs

Extrait de `docker compose logs api`

```text
api-1  | 2026-12-16 17:28:02,806 INFO POST /v1/predict 200 7.7 ms
api-1  | 2026-12-16 17:28:02,815 INFO POST /v1/predict 200 6.4 ms
api-1  | 2026-12-16 17:28:06,770 INFO GET /stats 200 11.2 ms
```

Réponse de `GET /stats` après les deux envois

```json
{"requests":100,"errors":0,"mean_latency_ms":6.8,"by_status":{"200":100}}
```

Les 100 prédictions ont reçu une réponse HTTP 200. La durée moyenne était de 6,8 ms. Le compteur inclut la requête de consultation des statistiques une fois sa réponse produite.

### Mesure de la dérive

Pour chaque capteur, on divise la différence absolue des deux moyennes par l’écart-type de la référence. Au-delà de 0,5, la commande signale une dérive et renvoie le code 1.

| Lot ajouté | Commande dans le conteneur | Alertes du modèle | Relevés analysés | Code de dérive |
|---|---|---:|---:|---:|
| 50 normaux | `python -m maintai.simulate --url http://127.0.0.1:8000` | 10 | 50 | 0 |
| 50 à +15 °C | `python -m maintai.simulate --url http://127.0.0.1:8000 --hotter 15 --seed 2` | 19 | 100 | 1 |

| Sortie de `python -m maintai.drift` | temperature_c | vibration_mm_s | load_pct | runtime_hours |
|---|---:|---:|---:|---:|
| Lot normal | 0,02 | 0,06 | 0,02 | 0,12 |
| Deux lots cumulés | **0,76** | 0,03 | 0,04 | 0,13 |

Seule la température franchit le seuil. Les 10 alertes du premier lot illustrent la différence entre le risque de panne pour une machine et la dérive mesurée sur un ensemble de relevés.

### Résultat de la CI

Le [run du commit 317c073](https://github.com/hibahamd19/maintAI/actions/runs/49855318205) a échoué sur Ruff à cause d’une directive `noqa` devenue inutile. Après sa suppression, le [run du commit 5cebb30](https://github.com/hibahamd19/maintAI/actions/runs/49857924847) a réussi en **2 min 22 s**. Le job `test` a pris 1 min 23 s et le job `image` 55 s. Le déclencheur était un push sur `main`. Aucune pull request n’était ouverte.

## 4. Sprint 3 : publier et déployer

### Publication et démarrage

Le [workflow du tag v0.5.0](https://github.com/hibahamd19/maintAI/actions/runs/49863584045) a réussi. Les deux services utilisent la même image publiée sur GitHub Container Registry.

```text
ghcr.io/hibahamd19/maintai:v0.5.0
```

Sur mon PC (Hiba), j’ai isolé le déploiement dans le dossier temporaire `MaintAI-16c9832b`, en dehors du dépôt. Au premier lancement, l’API répondait avec `model_loaded=false`. Les répertoires montés étaient vides. J’y ai copié le modèle entraîné localement, ses métadonnées et le fichier de référence `sensors.csv`, puis j’ai redémarré le service `api`. Pour cet essai, les fichiers provenaient de mon entraînement local.

Extrait de `docker compose ps` après redémarrage

```text
NAME                     IMAGE                               STATUS
maintai-16c9832b-api-1   ghcr.io/hibahamd19/maintai:v0.5.0   Up About a minute
maintai-16c9832b-ui-1    ghcr.io/hibahamd19/maintai:v0.5.0   Up 14 minutes
```

### Vérifications sur le PC de déploiement

| Essai | Adresse utilisée | Résultat observé |
|---|---|---|
| État de l’API | `http://127.0.0.1:8000/health` | `{"status":"ok","model_loaded":true}` |
| État de Streamlit | `http://127.0.0.1:8501/_stcore/health` | `ok` |
| Simulation à +15 °C | `http://127.0.0.1:8000` | 50 relevés envoyés, 16 alertes |

**Essai depuis un autre PC à réaliser.** Les adresses de boucle locale ci-dessus permettent de tester les services sur la machine hôte. Pour vérifier l’accès réseau, il faudra remplacer `127.0.0.1` par l’adresse IP du PC de Hiba, ouvrir `/health` sur le port 8000 et l’interface Streamlit sur le port 8501, puis relancer la simulation depuis le second PC.

### Simulation et dérive

La première simulation a reçu une réponse HTTP 401. Après avoir chargé la clé du déploiement dans la variable `MAINTAI_API_KEY` du terminal client, j’ai relancé la commande depuis le projet.

```text
python -m maintai.simulate --url http://127.0.0.1:8000 --hotter 15
50 relevés envoyés à http://127.0.0.1:8000 : 16 alertes
```

Après le redémarrage, `GET /stats` a comptabilisé 51 réponses HTTP 200, dont les 50 prédictions, avec une latence moyenne de 17,1 ms et aucune erreur serveur.

Sortie de `docker compose exec api python -m maintai.drift`

```text
50 relevés reçus, comparés à 5000 relevés d'entraînement
  temperature_c    écart  1.48   DÉRIVE
  vibration_mm_s   écart  0.06   ok
  load_pct         écart  0.02   ok
  runtime_hours    écart  0.12   ok
Dérive sur : temperature_c. Vérifiez les capteurs, puis réentraînez si besoin.
```

En utilisant le même journal et le même fichier de référence, la commande locale et le conteneur ont donné les mêmes écarts et le code de sortie 1. Seule la température dépasse le seuil de 0,5.

**Pourquoi l’écart passe-t-il de 0,76 à 1,48 ?** Au sprint 2, le journal contenait 50 relevés normaux et 50 relevés chauffés de 15 °C. La hausse moyenne était donc d’environ 7,5 °C. Ici, les 50 relevés du nouveau journal sont tous chauffés de 15 °C. Avec le même écart-type de référence, le décalage mesuré est presque deux fois plus grand.

### Mise à jour et retour arrière

| Étape | Valeur de `MAINTAI_IMAGE` | Version de l’API | Durée |
|---|---|---|---|
| Déploiement initial | `ghcr.io/hibahamd19/maintai:v0.5.0` | 0.5.0, vérifiée dans `/openapi.json` | Non chronométrée |
| Mise à jour prévue | `ghcr.io/hibahamd19/maintai:v0.5.1` | À vérifier après publication | Non réalisée |
| Retour arrière prévu | `ghcr.io/hibahamd19/maintai:v0.5.0` | 0.5.0 attendue | Non réalisé |

Après publication de la nouvelle version, modifier `MAINTAI_IMAGE` dans `.env`, exécuter `docker compose pull` puis `docker compose up -d`. Vérifier la version dans `/docs`, le chargement du modèle dans `/health` et une prédiction. Pour revenir en arrière, rétablir l’ancien tag et, si nécessaire, les fichiers du modèle correspondant, puis recréer les conteneurs et répéter les contrôles.

### Prérequis du PC de déploiement

Le démarrage des services nécessite Docker avec Compose, l’accès à l’image, `compose.yaml`, un fichier `.env` local et les dossiers `models/` et `data/` montés en lecture seule. Le dossier `logs/` doit être accessible en écriture. L’image contient le code, Python et les bibliothèques. Le PC cible peut donc exécuter les services sans cloner le dépôt, installer Python sur l’hôte ou réentraîner le modèle.

## 5. Comparaison des solutions

| Critère | MaintAI avec MLflow, DVC, Docker et Actions | Kubeflow | Azure Machine Learning |
|---|---|---|---|
| Exécution | PC local, machines GitHub Actions et hôte Docker | Cluster Kubernetes | Espace de travail Azure et ressources de calcul |
| Installation et coûts | Outils locaux, stockage, hébergement et temps de CI | Installation et exploitation du cluster | Abonnement et facturation des ressources utilisées |
| Suivi des expériences | MLflow pour les métriques et artefacts, DVC pour les versions des données | Historique des exécutions et artefacts des pipelines | Suivi intégré à MLflow |
| Entraînement planifié | Déclencheur `schedule` à ajouter au workflow | Exécutions récurrentes de pipelines | Planification de travaux de pipeline |
| Mise en service | FastAPI et Streamlit sous Docker Compose | KServe sur Kubernetes | Points de terminaison gérés en ligne ou par lots |
| Surveillance | Journaux, `/stats` et commande de dérive | Métriques du cluster et contrôles à intégrer au pipeline | Surveillance des modèles et alertes configurables |
| Cas adapté | Une petite équipe et un serveur | Plusieurs équipes partageant un cluster | Équipe déjà sur Azure recherchant des services gérés |

**Recommandation.** Je garderais la chaîne actuelle pour MaintAI. Lors du déploiement, le contrôle de `model_loaded` a permis de repérer immédiatement les dossiers vides. J’automatiserais d’abord ce contrôle et une prédiction de référence après chaque livraison. J’envisagerais Kubeflow pour mutualiser un cluster entre plusieurs équipes, ou Azure ML si l’équipe souhaite déléguer l’exploitation des points de terminaison sur Azure.

Documentation consultée — [Kubeflow Pipelines](https://www.kubeflow.org/docs/components/pipelines/overview/) et [Azure Machine Learning](https://learn.microsoft.com/en-us/azure/machine-learning/overview-what-is-azure-machine-learning?view=azureml-api-2).

## 6. Décision d’architecture

L’[ADR 006](docs/adr/006-deploiement.md) prévoit de télécharger l’image versionnée depuis GHCR et de monter le modèle et les données de référence extraits de l’artefact du même run GitHub Actions. Pour revenir en arrière, on rétablit l’ancien tag dans `MAINTAI_IMAGE`, on restaure les fichiers associés et on recrée les conteneurs.

## 7. Questions de compréhension

1. **Que vérifie la CI et quelles sont ses limites ?** Elle contrôle le code avec Ruff, génère les données, entraîne le modèle, exécute les tests et construit l’image. Elle ne vérifie ni la présence des fichiers sur le PC cible ni la qualité des prédictions futures.
2. **Pourquoi réserver la publication aux tags `v*` ?** Le tag désigne le commit choisi pour une livraison. On peut tester chaque changement sur `main` et conserver des versions identifiables pour les déploiements et les retours arrière.
3. **D’où vient le mot de passe de GHCR ?** GitHub Actions fournit le jeton temporaire `GITHUB_TOKEN` au job. Le workflow lui accorde la permission `packages: write` et transmet le jeton à Docker par l’entrée standard.
4. **Comment repérer des prédictions fausses quand `/health` répond `ok` ?** Le troisième niveau surveille le modèle. Une dérive des entrées signale un risque. Pour mesurer les erreurs, il faut comparer les prédictions aux pannes réellement constatées et suivre notamment le rappel et les faux négatifs.

## 8. État du rendu Git au 16 décembre 2026

| Vérification | Résultat |
|---|---|
| Pull request | Aucune [pull request](https://github.com/hibahamd19/maintAI/pulls) enregistrée. Les corrections ont été poussées sur `main`. |
| CI sur pull request | Sans objet. Les exécutions sur [main](https://github.com/hibahamd19/maintAI/actions/runs/49857924847) et sur [v0.5.0](https://github.com/hibahamd19/maintAI/actions/runs/49863584045) ont réussi. |
| Tag de rendu `tp7` | Absent. Le seul tag distant est `v0.5.0`, utilisé pour la publication de l’image. |
| Fichiers locaux | Aucun `.env`, modèle, journal de prédictions ou CSV dans `git status` avant le commit du sprint 2. Les fichiers MLflow générés ensuite à la racine, `mlflow.db` et `mlruns/`, restent hors du suivi Git. |

## 9. Ce qui reste à clarifier

Quelle période faut-il analyser pour détecter rapidement une surchauffe sans multiplier les fausses alertes ? L’écart de température est passé de 0,76 avec un historique mixte à 1,48 avec les seules machines chaudes. Je comparerais des fenêtres de 50 et 200 relevés sur une même série, en mesurant le délai avant la première alerte et le nombre de fausses alertes en fonctionnement normal.
