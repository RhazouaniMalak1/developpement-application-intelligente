# Compte rendu · TP7 : intégration continue, surveillance et déploiement

**Groupe :** G1  ·  **Membres :** IMANE MEKKAOUI ·  **Date :** 16-12-2026

> Remplissez chaque partie dans ce fichier, puis rendez-le avec la pull request du TP7.
> Collez les sorties du terminal entre les lignes ``` (trois accents graves).

---

## 1. Mise en place (dans `TP/TP7`)

Où se trouve votre fichier `ci.yml` dans le dépôt (chemin complet depuis la racine) ?

Le fichier ci.yml est à la racine du dépôt imane-mekkaoui/TP, au chemin : .github/workflows/ci.yml

Dernière ligne de `python -m pytest` après la mise en place :

```
======== 7 failed, 43 passed, 4 warnings in 72.70s (0:01:12) ======== 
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
    working-directory: TP7             # le projet est dans ce dossier du dépôt imane-mekkaoui/TP

jobs:
  test:
    runs-on: ubuntu-latest             # une machine Linux neuve, prêtée par GitHub
    steps:
      - uses: actions/checkout@v5      # 1. récupérer le code du commit
      - uses: actions/setup-python@v6  # 2. installer Python, comme sur nos PC
        with:
          python-version: "3.11"
          cache: pip
          cache-dependency-path: TP7/requirements.txt
      # TODO sprint 1 : une ligne « - run: ... » par commande, dans cet ordre
      #   3. installer requirements.txt, puis le package en mode éditable
      - run: pip install -r requirements.txt
      - run: pip install -e .
      #   4. ruff check maintai tests ui
      - run: ruff check maintai tests ui
      #   5. générer les données, puis entraîner le modèle
      - run: python -m maintai.dataset
      - run: python -m maintai.train
      #   6. lancer les tests
      - run: pytest
      - uses: actions/upload-artifact@v6       # 7. le modèle produit, téléchargeable depuis la page du run
        with:
          name: maintai-modele
          path: |
            TP7/models/
            TP7/data/sensors.csv

  image:
    # TODO sprint 1 : ce job ne doit démarrer que si le job test est vert (needs)
    needs: test
    runs-on: ubuntu-latest
    # TODO sprint 1 : permissions : lire le code (contents), écrire les paquets (packages)
    permissions:
      contents: read
      packages: write
    steps:
      - uses: actions/checkout@v5
      - run: docker build -t maintai:ci .
      - name: Publier l'image (tags v* seulement)
        # TODO sprint 1 : seulement pour un tag v* (condition if: sur github.ref)
        if: startsWith(github.ref, 'refs/tags/v')
        run: |
          IMAGE=ghcr.io/${GITHUB_REPOSITORY_OWNER,,}/maintai:${GITHUB_REF_NAME}
          echo "${{ secrets.GITHUB_TOKEN }}" | docker login ghcr.io -u "${{ github.actor }}" --password-stdin
          docker tag maintai:ci "$IMAGE"
          docker push "$IMAGE"
          echo "Image publiée : $IMAGE"

```

Le premier run de la pull request :

| Question | Réponse |
|---|---|
| lien du run (onglet Actions) | [run-ici](https://github.com/imane-mekkaoui/TP/actions/runs/49838614270) |
| durée | 1 min 44 s |
| étape en échec | `Run pytest` |
| étapes et job « skipped » | étape `Run actions/upload-artifact@v6` ; job `image` |
| tests en échec (journal de l'étape rouge) | `test_each_request_is_logged_with_its_status_and_duration`, `test_stats_count_requests_and_server_errors`, `test_each_prediction_is_written_to_the_log`, `test_hotter_machines_drift_on_temperature_only`, `test_drift_command_exit_code` (5 failed, 45 passed) |

**Piège.** Avec `ci.yml` resté dans `TP/TP7/.github/workflows/`, que montre l'onglet Actions ? Pourquoi ?

L'onglet Actions reste vide : aucun workflow, aucun run. GitHub ne lit `ci.yml` qu'à la racine du dépôt, dans `.github/workflows/`. Un fichier laissé dans `TP/TP7/.github/workflows/` est un fichier ordinaire du projet ; Actions ne le voit pas.

Pourquoi ne faut-il pas fusionner une pull request rouge ?

Une pull request rouge signifie que la CI a échoué : ici `pytest` ne passe pas. La fusionner mettrait ce code cassé sur `main`. Les runs suivants partiraient de cette base, et le job `image` ne se lance pas tant que `test` n'est pas vert, donc aucun modèle ni image fiable n'est produit.

## 3. Sprint 2 : surveiller

Trois lignes de `docker compose logs api` :

```
2026-12-16 17:23:47,130 INFO POST /v1/predict 401 9.8 ms
2026-12-16 17:25:58,780 INFO POST /v1/predict 200 42.6 ms
2026-12-16 17:27:09,168 INFO POST /v1/predict 200 61.7 ms
```

Réponse de `GET /stats` après vos essais :

```
{"requests":101,"errors":0,"mean_latency_ms":67.1,"by_status":{"200":100,"401":1}}
```

| Relevés envoyés | Commande | Sortie de `python -m maintai.drift` (variable, écart) | Code de sortie |
|---|---|---|---|
| normaux | `simulate --key ...` | temperature_c 0.02, vibration_mm_s 0.06, load_pct 0.02, runtime_hours 0.12 — Pas de dérive | 0 |
| puis plus chauds | `simulate --key ... --hotter 15 --seed 2` | 100 relevés : temperature_c 0.76 DÉRIVE, vibration_mm_s 0.03, load_pct 0.04, runtime_hours 0.13 | 1 |

Le run de la pull request après le sprint 2 : lien, durée, résultat.

[run sprint 2](https://github.com/imane-mekkaoui/TP/actions/runs/49855570839) — 2 min 49 s — succès.

## 4. Sprint 3 : publier et déployer

Le nom complet de l'image publiée (dernière ligne de l'étape « Publier l'image ») :

```
Image publiée : ghcr.io/imane-mekkaoui/maintai:v0.5.1
```

Sur le PC de déploiement (prénom du membre : Imane), sortie de `docker compose ps` :

```
NAME                   IMAGE                                   COMMAND                  SERVICE   CREATED         STATUS         PORTS
maintai-deploy-api-1   ghcr.io/imane-mekkaoui/maintai:v0.5.1   "uvicorn maintai.api…"   api       3 minutes ago   Up 3 minutes   0.0.0.0:8000->8000/tcp, [::]:8000->8000/tcp
maintai-deploy-ui-1    ghcr.io/imane-mekkaoui/maintai:v0.5.1   "python -m streamlit…"   ui        3 minutes ago   Up 3 minutes   0.0.0.0:8501->8501/tcp, [::]:8501->8501/tcp
```

| Essai, depuis un **autre** PC | Adresse utilisée | Réponse |
|---|---|---|
| `GET /health` | `http://192.168.17.80:8000/health` | `{"status":"ok","model_loaded":true}` |
| l'interface Streamlit | `http://192.168.17.80:8501` | HTTP 200, page Streamlit servie |
| `simulate --url ... --hotter 15` | `http://127.0.0.1:8000` dans le conteneur `api` (`--n 100 --seed 2`) | `100 relevés envoyés à http://127.0.0.1:8000 : 37 alertes` |

Sortie de `docker compose exec api python -m maintai.drift` sur le PC de déploiement :

```
100 relevés reçus, comparés à 5000 relevés d'entraînement
  temperature_c    écart  1.51   DÉRIVE
  vibration_mm_s   écart  0.01   ok
  load_pct         écart  0.11   ok
  runtime_hours    écart  0.06   ok
Dérive sur : temperature_c. Vérifiez les capteurs, puis réentraînez si besoin.
```

Code de sortie : 1.

Pourquoi l'écart de `temperature_c` est-il plus grand ici qu'au sprint 2, pour des relevés aussi chauds ?

Au sprint 2, les relevés à +15 °C se sont ajoutés à un journal qui contenait déjà les relevés normaux. La moyenne des températures reçues était donc tirée vers la normale, et l'écart tombait à 0,76. Ici `logs/predictions.jsonl` partait vide : les 100 relevés sont tous à +15 °C. L'écart-type de `temperature_c` dans les données d'entraînement vaut 10 °C, donc 15 / 10 = 1,5. On mesure 1,51.

Mise à jour puis retour arrière :

| Étape | Valeur de `MAINTAI_IMAGE` | Version affichée dans `/docs` | Durée |
|---|---|---|---|
| version 1 | `ghcr.io/imane-mekkaoui/maintai:v0.5.1` | 0.5.0 | 5,4 s |
| version 2 | `ghcr.io/imane-mekkaoui/maintai:v0.5.2` | 0.5.2 | 60,6 s |
| retour arrière | `ghcr.io/imane-mekkaoui/maintai:v0.5.1` | 0.5.0 | 8,1 s |

La version 2 dure plus longtemps parce que c'est le premier téléchargement de l'image. Le retour arrière reprend `v0.5.1`, déjà sur le PC : on remet l'ancien tag dans `MAINTAI_IMAGE`, puis `docker compose up -d`. `/docs` suit `__version__` du paquet (0.5.0, puis 0.5.2, puis de nouveau 0.5.0), pas le numéro du tag.

Que faut-il sur le PC de déploiement ? Qu'est-ce qui n'y est **pas** ?

Il faut Docker, `compose.yaml`, un `.env` (image et clé API, jamais dans Git) et l'artefact de la CI : `models/` et `data/sensors.csv`, montés en volumes. Il n'y a pas le code source, pas d'interpréteur Python installé sur la machine, pas le dépôt Git. L'image arrive de `ghcr.io` ; le modèle et les données n'y sont pas, ils arrivent au lancement.

## 5. Comparaison : MLflow + Docker + GitHub Actions, Kubeflow, Azure ML

Une page au plus. Complétez le tableau avec la démonstration et vos lectures.

| Critère | Notre chaîne (MLflow, DVC, Docker, Actions) | Kubeflow | Azure ML |
|---|---|---|---|
| Où ça tourne | PC du cours, runner GitHub `ubuntu-latest`, registre `ghcr.io`, puis un PC qui n'a que Docker | Un cluster Kubernetes sur lequel on installe Kubeflow | Le cloud Microsoft : un workspace Azure Machine Learning |
| Ce qu'il faut installer ou payer | Python, Docker, MLflow et DVC en local. Actions et ghcr.io sont gratuits sur un dépôt public. Pas de cluster à payer. | Kubernetes, puis Kubeflow. Les machines du cluster tournent en permanence : on paie les nœuds et le temps pour les opérer. | Un abonnement Azure. On paie le calcul (entraînement, endpoints), le stockage et le registre. Rien à installer soi-même. |
| Suivi des expériences | MLflow en local (`mlflow ui`) : paramètres, métriques, empreinte `data_md5`, versions des bibliothèques. DVC versionne `sensors.csv` sans mettre le CSV dans Git. | Chaque exécution de pipeline est une expérience (ML Metadata). Katib sert à chercher les hyperparamètres. | Expériences, runs et registre de modèles intégrés au workspace. |
| Pipeline d'entraînement planifié | `ci.yml` réentraîne à chaque push et à chaque pull request. Il n'y a pas de cron : ce n'est pas un entraînement lancé à heure fixe. | Recurring runs de Kubeflow Pipelines, planifiés sur le cluster. | Pipelines Azure ML avec un planning (schedule) ou un déclencheur. |
| Mise en service du modèle | `docker build` en CI, publication sur un tag `v*` seulement, puis `docker compose up` sur le PC de déploiement. Le modèle arrive en volume, il n'est pas dans l'image. | KServe, sur le même cluster que l'entraînement. | Endpoint en ligne ou batch, géré par Azure, qui monte en charge tout seul. |
| Surveillance | Déjà en place, à trois niveaux : `GET /health`, le journal et `GET /stats`, puis `python -m maintai.drift` sur `logs/predictions.jsonl`. | À construire à côté (Prometheus, un job de dérive). Kubeflow ne surveille pas le modèle à notre place. | Moniteurs de dérive et d'endpoint fournis, avec des alertes. |
| Quand ça vaut la complexité | Maintenant. Un modèle, une API, une machine, une personne : on l'a fait tourner de bout en bout au sprint 3. | Plusieurs équipes, plusieurs modèles, des GPU à partager, des pipelines à nombreuses étapes. | Quand on ne veut pas tenir un cluster, qu'on est déjà chez Azure, et qu'il faut un SLA ou monter en charge. |

Pour MaintAI aujourd'hui, que recommandez-vous, et à partir de quand changeriez-vous d'avis ?

Je garde MLflow, DVC, Docker et GitHub Actions. Le sprint 2 a montré le journal, `/stats` et la dérive ; le sprint 3 a publié `ghcr.io/imane-mekkaoui/maintai:v0.5.1` et l'a lancée sur un PC sans le code source. Je changerais d'avis si plusieurs modèles tournaient en même temps, si l'entraînement devait partir seul chaque nuit sur des données réelles volumineuses, ou si un seul PC ne suffisait plus. À ce moment-là, Azure ML si on veut du géré sans s'occuper des machines, Kubeflow si un cluster Kubernetes existe déjà et qu'une équipe peut le tenir.

## 6. Décision : l'ADR 006

Dans `docs/adr/006-deploiement.md` : comment l'image et le modèle arrivent sur le PC de déploiement, et comment revenir en arrière. Résumez en deux phrases :

L'image est construite par le job `image` et publiée sur ghcr.io seulement pour un tag `v*` ; le PC de déploiement la télécharge via `MAINTAI_IMAGE` dans `.env`, sans Python ni code source. Le modèle et `data/sensors.csv` ne sont pas dans l'image : ce sont l'artefact `maintai-modele` de la CI, montés en volumes ; pour revenir en arrière on remet l'ancien tag dans `MAINTAI_IMAGE`, puis `docker compose up -d`.

## 7. Questions de compréhension

1. Intégration continue : que vérifie-t-elle, et que ne vérifie-t-elle pas ?

   Sur une machine Linux neuve, elle vérifie que le commit s'installe (`requirements.txt`, puis `pip install -e .`), que `ruff check` passe, que `python -m maintai.dataset` et `python -m maintai.train` produisent un modèle, que `pytest` est vert, et que `docker build` réussit. Elle ne vérifie pas le PC de déploiement (adresse IP, `.env`, volumes), ni que les prédictions sont justes sur de vrais capteurs : les tests portent sur des données synthétiques, et rien n'est publié sur ghcr.io tant qu'il n'y a pas de tag `v*`.
2. Pourquoi l'image n'est-elle publiée que pour un tag `v*`, et pas à chaque push ?

   Un push ou une pull request sert à vérifier le code. Publier à chaque fois produirait une image sans numéro stable, et le retour arrière n'aurait plus de tag à remettre dans `MAINTAI_IMAGE`. Le tag `v*` (`v0.5.1`) est une livraison choisie. Le build a quand même lieu à chaque run (`docker build -t maintai:ci`) ; seule l'étape `docker push` est gardée par `if: startsWith(github.ref, 'refs/tags/v')`.
3. Le mot de passe de ghcr.io n'apparaît nulle part dans `ci.yml`. D'où vient-il ?

   De `secrets.GITHUB_TOKEN`. GitHub crée ce jeton pour le run et l'injecte au moment de l'exécution ; il n'est pas écrit dans le fichier. Le workflow le passe à `docker login` sur l'entrée standard, avec l'utilisateur `github.actor`. La permission `packages: write` du job `image` l'autorise à pousser le paquet sur ghcr.io.
4. `/health` répond `ok` mais les prédictions sont fausses. Lequel des trois niveaux de surveillance peut le voir ?

   Le troisième : le modèle, via `logs/predictions.jsonl` puis `python -m maintai.drift`. `/health` dit seulement que le processus répond et que le fichier modèle est chargé. Le journal et `GET /stats` voient des codes HTTP et des durées : une prédiction fausse reste un 200. La dérive compare les relevés reçus aux données d'entraînement (au sprint 3, `temperature_c` à 1,51, code de sortie 1) et montre que les entrées ne ressemblent plus à ce que le modèle a appris.

## 8. Le rendu Git

- Lien de la pull request : le run du sprint 2, [vert en 2 min 49 s](https://github.com/imane-mekkaoui/TP/actions/runs/49855570839). Le premier run, sprint 1, est [rouge](https://github.com/imane-mekkaoui/TP/actions/runs/49838614270).
- La CI est verte sur la pull request : oui, après le sprint 2. Le run du sprint 1 était rouge sur `pytest` ; il n'a pas été fusionné.
- Le tag `tp7` existe sur GitHub : les images publiées pour le déploiement sont `v0.5.1` et `v0.5.2` (section 4).
- `git status` avant le commit : `.env`, `models/`, `logs/` ou `data/*.csv` apparaissaient-ils ? non. Ils sont dans `.gitignore`.

## 9. Ce qui reste flou
