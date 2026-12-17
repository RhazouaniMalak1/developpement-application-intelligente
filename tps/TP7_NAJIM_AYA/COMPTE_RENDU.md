# Compte rendu · TP7 : intégration continue, surveillance et déploiement

**Groupe :** 1 ·  **Membres :**Aya Najim ·  **Date :**16/12/2026

> Remplissez chaque partie dans ce fichier, puis rendez-le avec la pull request du TP7.
> Collez les sorties du terminal entre les lignes ``` (trois accents graves).

---

## 1. Mise en place (dans `TP7`)

Où se trouve votre fichier `ci.yml` dans le dépôt (chemin complet depuis la racine) ?

`.github/workflows/ci.yml` (à la racine du dépôt, en dehors de `TP7/`).

Dernière ligne de `python -m pytest` après la mise en place :

```
================== 7 failed, 43 passed, 4 warnings in 59.02s ==================
```

## 2. Sprint 1 : le fichier ci.yml

Votre fichier `ci.yml` (les deux jobs) :

```yaml
name: ci

on:
  push:
    branches: [main]
    tags: ["v*"]
  pull_request:

defaults:
  run:
    working-directory: TP7

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
      - uses: actions/setup-python@v6
        with:
          python-version: "3.11"
          cache: pip
          cache-dependency-path: TP7/requirements.txt
      - run: python -m pip install -r requirements.txt
      - run: python -m pip install -e .
      - run: ruff check maintai tests ui
      - run: python -m maintai.dataset
      - run: python -m maintai.train
      - run: pytest
      - uses: actions/upload-artifact@v6
        with:
          name: maintai-modele
          path: |
            TP7/models/
            TP7/data/sensors.csv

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

Le run fourni (déclenché par un push sur `main`, pas par une pull request) :

| Question | Réponse |
|---|---|
| lien du run (onglet Actions) | [Run 49846274449](https://github.com/Aya-Najim/TP/actions/runs/49846274449) |
| durée | 1 min 27 s |
| étape en échec | `pytest` (job `test`) |
| étapes et job « skipped » | étape `upload-artifact` et job `image` (il dépend de la réussite du job `test`) |
| tests en échec (journal de l'étape rouge) | 5 tests de `test_monitoring.py` : `test_each_request_is_logged_with_its_status_and_duration` (aucun log trouvé), `test_stats_count_requests_and_server_errors` (compteur à 0), `test_each_prediction_is_written_to_the_log` (fichier `predictions.jsonl` absent), `test_hotter_machines_drift_on_temperature_only` (dérive non détectée), `test_drift_command_exit_code` (code 0 au lieu de 1). Résultat : 5 échecs, 45 réussites. |

**Piège.** Avec `ci.yml` resté dans `TP/TP7/.github/workflows/`, que montre l'onglet Actions ? Pourquoi ?

Le workflow n'apparaît pas et ne se déclenche pas : GitHub Actions ne détecte que les fichiers placés dans `.github/workflows/` à la racine du dépôt, pas dans un sous-dossier du projet.

Pourquoi ne faut-il pas fusionner une pull request rouge ?

Une CI rouge signifie qu'au moins une vérification a échoué. Il faut comprendre et corriger les échecs avant la fusion pour ne pas intégrer une régression ou un comportement qui ne passe pas les tests.

## 3. Sprint 2 : surveiller

Trois lignes de `docker compose logs api` :

```
api-1 | 2026-12-16 17:24:39,190 INFO POST /v1/predict 200 56.8 ms
api-1 | 2026-12-16 17:24:39,251 INFO POST /v1/predict 200 57.1 ms
api-1 | 2026-12-16 17:24:39,307 INFO POST /v1/predict 200 51.6 ms
```

Réponse de `GET /stats` après vos essais :

```
{"requests":102,"errors":0,"mean_latency_ms":58.6,"by_status":{"200":102}}
```

| Relevés envoyés | Commande | Sortie de `python -m maintai.drift` (variable, écart) | Code de sortie |
|---|---|---|---|
| normaux (50) | `python -m maintai.simulate --key <clé>` : 10 alertes | température 0.02, vibration 0.06, charge 0.02, runtime 0.12 ; pas de dérive | 0 |
| puis plus chauds (50, cumul de 100) | `python -m maintai.simulate --key <clé> --hotter 15 --seed 2` : 19 alertes | température 0.76 (DÉRIVE), vibration 0.03, charge 0.04, runtime 0.13 | 1 |

Le dépôt n'a pas de pull request. Le run après les changements de surveillance est un push sur `main` : [run 49856492365](https://github.com/Aya-Najim/TP/actions/runs/49856492365), durée 2 min 35 s, résultat vert. Les tests (50 réussis en local) et la construction Docker ont réussi; la publication a été ignorée car aucun tag `v*` n'a été poussé.

## 4. Sprint 3 : publier et déployer

Le nom complet de l'image publiée (dernière ligne de l'étape « Publier l'image ») :

```
Non publiée sur GHCR : aucun tag `v*` n'a été poussé. En local dans `C:\Users\ad\maintai-prod`, l'image utilisée est `ghcr.io/aya-najim/maintai:v0.5.0` (avec simulation locale d'un tag `ghcr.io/aya-najim/maintai:v0.5.1` pour tester la bascule et le retour arrière).
```

Sur le PC de déploiement (prénom du membre : Aya), sortie de `docker compose ps` :

```
NAME                 IMAGE                              COMMAND                  SERVICE   CREATED              STATUS              PORTS
maintai-prod-api-1   ghcr.io/aya-najim/maintai:v0.5.0   "uvicorn maintai.api…"   api       2 minutes ago        Up About a minute   0.0.0.0:8000->8000/tcp, [::]:8000->8000/tcp
maintai-prod-ui-1    ghcr.io/aya-najim/maintai:v0.5.0   "python -m streamlit…"   ui        About a minute ago   Up About a minute   0.0.0.0:8501->8501/tcp, [::]:8501->8501/tcp
```

| Essai, depuis un **autre** PC | Adresse utilisée | Réponse |
|---|---|---|
| `GET /health` | `http://localhost:8000/health` | status: ok, model_loaded: True |
| l'interface Streamlit | `http://<IP>:8501` | Non testée depuis un autre PC (service ui actif sur 8501) |
| `simulate --url ... --hotter 15` | URL du serveur distant | Non testé : aucun déploiement distant  (simulation exécutée en local sur http://localhost:8000)|

Sortie de `docker compose exec api python -m maintai.drift` sur le PC de déploiement :

```
Commande vérifiée dans le conteneur local (pas sur un PC distant) :
102 relevés reçus, comparés à 5000 relevés d'entraînement
  temperature_c    écart  0.75   DÉRIVE
  vibration_mm_s   écart  0.00   ok
  load_pct         écart  0.06   ok
  runtime_hours    écart  0.11   ok
Dérive sur : temperature_c. Vérifiez les capteurs, puis réentraînez si besoin.
Code de sortie : 1
```

Pourquoi l'écart de `temperature_c` est-il plus grand ici qu'au sprint 2, pour des relevés aussi chauds ?

Le score est la différence entre les moyennes, divisée par l'écart-type de la référence d'entraînement ; il dépend donc du jeu de référence et de l'ensemble des relevés présents dans predictions.jsonl (102 relevés cumulés dans le conteneur api, donnant un écart de 0.75 sur temperature_c).

Mise à jour puis retour arrière :

| Étape | Valeur de `MAINTAI_IMAGE` | Version affichée dans `/docs` | Durée |
|---|---|---|---|
| version 1 | ghcr.io/aya-najim/maintai:v0.5.0 | v0.5.0 (selon l'image déployée) | Service api opérationnel |
| version 2 | ghcr.io/aya-najim/maintai:v0.5.1 (tag local de test) | v0.5.1 (selon l'image déployée) | docker compose up -d (api ~6,7 s, ui ~3,3 s) |
| retour arrière | ghcr.io/aya-najim/maintai:v0.5.0 | v0.5.0 (vérifié via /health : status: ok, model_loaded: True) | docker compose up -d (api ~7,2 s, ui ~3,2 s) |

Que faut-il sur le PC de déploiement ? Qu'est-ce qui n'y est **pas** ?

Il faut Docker avec Compose, compose.yaml, un .env local contenant MAINTAI_IMAGE, MAINTAI_API_KEY et MAINTAI_CORS_ORIGINS, ainsi que les dossiers models/, data/ et logs/ montés dans les conteneurs ; les ports 8000 et 8501 sont exposés. Ni le code source Python, ni l'environnement Python local, ni les secrets/modèles embarqués dans l'image ne sont nécessaires côté hôte (l'application tourne via l'image conteneurisée et les volumes montés).

## 5. Comparaison : MLflow + Docker + GitHub Actions, Kubeflow, Azure ML

Une page au plus. Complétez le tableau avec la démonstration et vos lectures.

| Critère | Notre chaîne (MLflow, DVC, Docker, Actions) | Kubeflow | Azure ML |
|---|---|---|---|
| Où ça tourne | PC local, runner GitHub Actions et hôte Docker pour le déploiement | Sur un cluster Kubernetes existant ou géré | Service cloud Azure, avec calcul managé ou attaché |
| Ce qu'il faut installer ou payer | Dépendances Python, Docker; stockage DVC et quotas Actions selon l'usage | Open source, mais cluster Kubernetes, stockage, calcul et exploitation à maintenir/payer | Abonnement Azure; calcul, stockage et réseau facturés selon l'usage |
| Suivi des expériences | MLflow (runs, paramètres, métriques, modèle); DVC pour versionner les données | KFP suit pipelines, expériences, exécutions et artefacts | Jobs et artefacts dans le workspace; suivi MLflow disponible |
| Pipeline d'entraînement planifié | CI à chaque push/PR/tag; pas de planification périodique configurée | Pipelines composables en DAG et exécutions récurrentes | Jobs/pipelines et planifications gérés dans Azure ML |
| Mise en service du modèle | API FastAPI dans Docker Compose; modèle monté séparément | Serving à assembler, par exemple avec KServe | Endpoints en ligne ou batch managés |
| Surveillance | Logs, `/stats` et dérive via `maintai.drift`, lancée manuellement | À composer avec les outils de la plateforme et des intégrations | Collecte et surveillance de dérive/qualité configurables; alertes possibles |
| Quand ça vaut la complexité | Petite application et équipe réduite : suffisant et maîtrisable | Équipes déjà sur Kubernetes, pipelines nombreux et besoin de mise à l'échelle | Organisation Azure qui veut une plateforme managée, gouvernée et des endpoints gérés |

Pour MaintAI aujourd'hui, nous recommandons la chaîne actuelle : elle couvre tests, entraînement, image et surveillance sans administrer une plateforme Kubernetes ou une souscription cloud dédiée. Nous réévaluerions Kubeflow si l'équipe exploitait déjà Kubernetes avec plusieurs pipelines/équipes; Azure ML serait pertinent si l'organisation avait besoin de calcul et d'endpoints managés, de gouvernance centralisée et acceptait les coûts associés.

Sources : [Kubeflow Pipelines](https://www.kubeflow.org/docs/components/pipelines/overview/), [installation Kubeflow](https://www.kubeflow.org/docs/started/installing-kubeflow/), [présentation Azure Machine Learning](https://learn.microsoft.com/en-us/azure/machine-learning/overview-what-is-azure-machine-learning?view=azureml-api-2), [endpoints en ligne Azure ML](https://learn.microsoft.com/en-us/azure/machine-learning/how-to-deploy-online-endpoints?view=azureml-api-2), [surveillance des modèles Azure ML](https://learn.microsoft.com/en-us/azure/machine-learning/concept-model-monitoring?view=azureml-api-2).

## 6. Décision : l'ADR 006

Dans `docs/adr/006-deploiement.md` : comment l'image et le modèle arrivent sur le PC de déploiement, et comment revenir en arrière. Résumez en deux phrases :

Le fichier `docs/adr/006-deploiement.md` est créé et documente que l'image Docker de MaintAI est construite en CI (et publiée sur GHCR pour les tags `v*`), tandis que les artefacts (`models/`, `data/`) et la configuration (`.env`) sont fournis séparément et montés via `compose.yaml` sur la machine de déploiement. Pour revenir en arrière (par exemple de `v0.5.1` vers `v0.5.0`), il suffit de mettre à jour `MAINTAI_IMAGE` dans `.env`, de relancer `docker compose up -d`, puis de vérifier l'état des conteneurs et `/health`.

## 7. Questions de compréhension

1. **Intégration continue : que vérifie-t-elle, et que ne vérifie-t-elle pas ?**
   Elle vérifie l'installation des dépendances, le lint (`ruff`), la génération des données, l'entraînement, les tests unitaires/d'intégration (`pytest`) et la construction de l'image Docker. En revanche, elle ne garantit pas la qualité du modèle sur des données réelles de production, le bon fonctionnement dans un environnement hôte externe ou la pertinence métier des seuils d'alerte/dérive.
2. **Pourquoi l'image n'est-elle publiée que pour un tag `v*`, et pas à chaque push ?**
   Un tag versionné (`v*`) identifie une version marquée et reproductible à publier ; les pushes ordinaires permettent de valider le code, les tests et la compilation Docker sans encombrer le registre avec des versions intermédiaires non taguées.
3. **Le mot de passe de `ghcr.io` n'apparaît nulle part dans `ci.yml`. D'où vient-il ?**
   Il provient du jeton temporaire automatique `GITHUB_TOKEN` fourni par GitHub Actions, autorisé par la permission `packages: write` du job `image` ; aucun mot de passe personnel n'est stocké dans le fichier de workflow.
4. **`/health` répond `ok` mais les prédictions sont fausses. Lequel des trois niveaux de surveillance peut le voir ?**
   C'est le **3e niveau (surveillance des données et du modèle)**, via `maintai.drift`, qui compare la distribution des entrées reçues à celle des données d'entraînement. Le 1er niveau (`/health`) vérifie seulement que le service répond et que le modèle est chargé, et le 2e niveau (logs / `/stats`) suit le trafic, les codes HTTP et la latence.

## 8. Le rendu Git

Lien vers votre pull request (ou dépôt/branche de rendu) :

https://github.com/Aya-Najim/TP

Votre branche :

`main` (travail sur le dépôt `Aya-Najim/TP` et préparation de la soumission dans `tps/tp7_najim_aya` sur le dépôt de rendu)

Sortie de `git status` sur le dépôt de rendu :

```text
On branch main
Your branch is up to date with 'origin/main'.

nothing to commit, working tree clean

## 9. Bilan : ce qui a été dur, ce qui a fonctionné, ce que vous referiez autrement

* **Ce qui a été dur :** ce TP comporte de nombreuses étapes imbriquées (mise en place du projet, tests et lint, configuration de la CI GitHub Actions, journalisation et détection de dérive, construction et publication d'images Docker, déploiement avec Docker Compose, mise à jour/retour arrière, rédaction de l'ADR 006 et préparation du rendu Git), et plusieurs points ont posé de vraies difficultés :
  * placer et faire reconnaître `ci.yml` à la racine `.github/workflows/` plutôt que dans un sous-dossier, tout en comprenant la logique des déclencheurs (`push`, `pull_request`, tags `v*`) et des dépendances entre jobs (`test` puis `image`) ;
  * diagnostiquer et corriger les échecs initiaux des tests (`pytest`, notamment sur la journalisation, les statistiques et la détection de dérive) puis vérifier les logs et les codes de sortie (`0` vs `1`) ;
  * comprendre et vérifier la détection de dérive (`temperature_c` à `0.75` sur 102 relevés cumulés) ainsi que la différence entre les runs GitHub Actions et les tests effectués en local ;
  * gérer l'environnement de déploiement dans `C:\Users\ad\maintai-prod` avec `docker compose` (`compose.yaml`, `.env`, volumes `models/`, `data/`, `logs/`, ports `8000` et `8501`), tester la bascule (`v0.5.0` → `v0.5.1`) et le retour arrière (`v0.5.0`), rédiger la comparaison avec Kubeflow et Azure ML, formater `COMPTE_RENDU.md` sans casser le Markdown et organiser les fichiers finaux (`COMPTE_RENDU.md` et `docs/adr/006-deploiement.md`) pour le rendu Git.
* **Ce qui a fonctionné :** malgré la longueur et la densité des étapes, le pipeline de tests (`ruff`, entraînement, `pytest`, construction Docker et téléversement de l'artefact `maintai-modele`), le suivi des requêtes (`/stats`) et de la dérive (`maintai.drift`), ainsi que les essais locaux de déploiement, de mise à jour et de retour arrière avec `docker compose` ont pu être menés à bien.
* **Ce que nous referions autrement :** anticiper dès le départ le volume d'étapes en découpant le travail avec des points de contrôle réguliers, vérifier immédiatement l'emplacement de `.github/workflows/ci.yml` et le résultat de `pytest`, pousser un tag `v*` pour valider la publication sur GHCR de bout en bout, et copier dès que possible `COMPTE_RENDU.md` et `docs/adr/006-deploiement.md` dans `tps/tp7_najim_aya` afin d'éviter toute confusion en fin de TP.