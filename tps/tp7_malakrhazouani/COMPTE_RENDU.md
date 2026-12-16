# Compte rendu · TP7 : intégration continue, surveillance et déploiement

**Groupe :** G1  ·  **Membres :** Malak Rhazouani  ·  **Date :** 16/12/2026

> Remplissez chaque partie dans ce fichier, puis rendez-le avec la pull request du TP7.
> Collez les sorties du terminal entre les lignes ``` (trois accents graves).

---

## 1. Mise en place (dans `TP/TP7`)

Où se trouve votre fichier `ci.yml` dans le dépôt (chemin complet depuis la racine) ?

`.github/workflows/ci.yml`, à la racine du dépôt Git. Dans notre dépôt dédié `tp7`, les fichiers du projet sont directement à la racine.

Dernière ligne de `python -m pytest` après la mise en place :

```
======================= 7 failed ,43 passed, 4 warnings in 11.05s ========================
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

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
      - uses: actions/setup-python@v6
        with:
          python-version: "3.11"
          cache: pip
          cache-dependency-path: requirements.txt
      - run: pip install -r requirements.txt && pip install -e .
      - run: ruff check maintai tests ui
      - run: python -m maintai.dataset && python -m maintai.train
      - run: python -m pytest
      - uses: actions/upload-artifact@v6
        with:
          name: maintai-modele
          path: |
            models/
            data/sensors.csv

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

Le premier run de la pull request :

| Question | Réponse |
|---|---|
| lien du run (onglet Actions) | https://github.com/RhazouaniMalak1/tp7/actions/runs/49838251658 |
| durée | 2 min 20 s (run n° 2 ; 2 min 46 s pour le run n° 1) |
| étape en échec | Aucune dans notre cas : le sprint 2 était déjà fait, donc tout est vert. Sur un projet sans le sprint 2, c'est l'étape `python -m pytest` qui échoue. |
| étapes et job « skipped » | Si `pytest` échoue : l'étape `actions/upload-artifact@v6` et tout le job `image` (à cause de `needs: test`) sont « skipped ». Sur un run vert hors tag, seule l'étape « Publier l'image (tags v* seulement) » est « skipped ». |
| tests en échec (journal de l'étape rouge) | Aucun ici (50 passed). Sans le sprint 2, ce sont les tests de `tests/test_monitoring.py` (journal des requêtes, `/stats`, journal des prédictions). |

**Piège.** Avec `ci.yml` resté dans `TP/TP7/.github/workflows/`, que montre l'onglet Actions ? Pourquoi ?

L'onglet Actions reste vide : aucun workflow n'est détecté. GitHub ne lit les workflows que dans le dossier `.github/workflows/` à la racine du dépôt, jamais dans un sous-dossier.

Pourquoi ne faut-il pas fusionner une pull request rouge ?

Une pull request rouge signifie que le code casse le style, l'entraînement, les tests ou la construction de l'image Docker. La fusionner casserait `main` pour toute l'équipe, et une version défaillante pourrait être publiée au prochain tag.

## 3. Sprint 2 : surveiller

Trois lignes de `docker compose logs api` :

```
api-1  | 2026-12-16 16:57:39,645 INFO POST /v1/predict 200 65.7 ms
api-1  | 2026-12-16 16:58:00,340 INFO POST /v1/predict 401 6.7 ms
api-1  | 2026-12-16 16:58:00,595 INFO GET /stats 200 2.7 ms
```

Réponse de `GET /stats` après vos essais :

```
{"requests":54,"errors":0,"mean_latency_ms":58.2,"by_status":{"200":52,"401":2}}
```

*(52 réponses 200 : `/health`, 50 prédictions et un premier `/stats` ; 2 réponses 401 : une requête sans clé et une avec une mauvaise clé. `errors` compte les erreurs serveur 5xx, d'où 0.)*

| Relevés envoyés | Commande | Sortie de `python -m maintai.drift` (variable, écart) | Code de sortie |
|---|---|---|---|
| normaux | `python -m maintai.simulate --key ...` | 50 relevés reçus, comparés à 5000 ; `temperature_c` 0.02, `vibration_mm_s` 0.06, `load_pct` 0.02, `runtime_hours` 0.12 : « Pas de dérive. » | 0 |
| puis plus chauds | `python -m maintai.simulate --key ... --hotter 15 --seed 2` | 100 relevés reçus ; `temperature_c` écart 0.76 : DÉRIVE (les autres variables restent ok : 0.03, 0.04, 0.13) | 1 |

Le run de la pull request après le sprint 2 : lien, durée, résultat.

https://github.com/RhazouaniMalak1/tp7/actions/runs/49838251658 : 2 min 20 s, vert (`pytest` : 50 passed ; jobs `test` et `image` réussis).

## 4. Sprint 3 : publier et déployer

Le nom complet de l'image publiée (dernière ligne de l'étape « Publier l'image ») :

```
Image publiée : ghcr.io/rhazouanimalak1/maintai:v0.5.0
```

Sur le PC de déploiement (prénom du membre : Malak), sortie de `docker compose ps` :

```
NAME                 IMAGE                                    COMMAND                  SERVICE   CREATED          STATUS         PORTS
maintai-prod-api-1   ghcr.io/rhazouanimalak1/maintai:v0.5.0   "uvicorn maintai.api…"   api       10 seconds ago   Up 7 seconds   0.0.0.0:8000->8000/tcp, [::]:8000->8000/tcp
maintai-prod-ui-1    ghcr.io/rhazouanimalak1/maintai:v0.5.0   "python -m streamlit…"   ui        8 seconds ago    Up 6 seconds   0.0.0.0:8501->8501/tcp, [::]:8501->8501/tcp
```

| Essai, depuis un **autre** PC | Adresse utilisée | Réponse |
|---|---|---|
| `GET /health` | `http://192.168.26.244:8000/health` | `{"status":"ok","model_loaded":true}` |
| l'interface Streamlit | `http://192.168.26.244:8501` | Page Streamlit servie (HTTP 200), interface MaintAI affichée |
| `simulate --url ... --hotter 15` | `http://192.168.26.244:8000` | `50 relevés envoyés à http://192.168.26.244:8000 : 16 alertes` |

Sortie de `docker compose exec api python -m maintai.drift` sur le PC de déploiement :

```
50 relevés reçus, comparés à 5000 relevés d'entraînement
  temperature_c    écart  1.48   DÉRIVE
  vibration_mm_s   écart  0.06   ok
  load_pct         écart  0.02   ok
  runtime_hours    écart  0.12   ok
Dérive sur : temperature_c. Vérifiez les capteurs, puis réentraînez si besoin.
```

Pourquoi l'écart de `temperature_c` est-il plus grand ici qu'au sprint 2, pour des relevés aussi chauds ?

Au sprint 2, le journal contenait d'abord 50 relevés normaux puis 50 relevés plus chauds (+15 °C) : la moyenne observée mélangeait les deux, donc l'écart ne correspondait qu'à environ +7,5 °C (écart mesuré : 0.76). Sur le PC de déploiement, le dossier `logs/` était vide au départ et on n'a envoyé que des relevés chauds : la moyenne observée est donc décalée de +15 °C entiers par rapport à l'entraînement, et l'écart double presque (1.48 contre 0.76).

Mise à jour puis retour arrière :

| Étape | Valeur de `MAINTAI_IMAGE` | Version affichée dans `/docs` | Durée |
|---|---|---|---|
| version 1 | `ghcr.io/rhazouanimalak1/maintai:v0.5.0` | 0.5.0 | ~1 min (téléchargement initial de l'image) |
| version 2 | `ghcr.io/rhazouanimalak1/maintai:v0.5.1` | [À COMPLÉTER : 0.5.1] | [À COMPLÉTER] |
| retour arrière | `ghcr.io/rhazouanimalak1/maintai:v0.5.0` | [À COMPLÉTER : 0.5.0] | [À COMPLÉTER : quelques secondes, image déjà présente] |

Que faut-il sur le PC de déploiement ? Qu'est-ce qui n'y est **pas** ?

Il faut seulement Docker (avec `docker compose`), le dossier `deploy/` (`compose.yaml` et `.env`) et l'artefact `maintai-modele` (`models/` et `data/sensors.csv`). Il n'y a ni Python, ni les bibliothèques pip, ni le code source, ni Git.

## 5. Comparaison : MLflow + Docker + GitHub Actions, Kubeflow, Azure ML

| Critère | Notre chaîne (MLflow, DVC, Docker, Actions) | Kubeflow | Azure ML |
|---|---|---|---|
| Où ça tourne | Sur nos PC, les runners GitHub Actions et une machine avec Docker | Sur un cluster Kubernetes (chez soi ou dans un cloud) | Sur le cloud Microsoft Azure, service géré |
| Ce qu'il faut installer ou payer | Outils open source gratuits ; GitHub Actions gratuit dans les limites du quota | Logiciel gratuit, mais il faut un cluster Kubernetes et quelqu'un pour l'administrer | Rien à installer côté serveur, mais facturation à l'usage (calcul, stockage) |
| Suivi des expériences | MLflow Tracking, et DVC pour versionner les données | Kubeflow Pipelines (métadonnées des runs), souvent couplé à MLflow | Expériences, runs et registre de modèles intégrés au service |
| Pipeline d'entraînement planifié | Workflow GitHub Actions (déclenché par push, tag ou `schedule`) | Kubeflow Pipelines : chaque étape tourne dans un pod Kubernetes | Azure ML Pipelines, avec planification intégrée |
| Mise en service du modèle | Image Docker (API uvicorn + Streamlit) lancée par `docker compose` | KServe : mise à l'échelle automatique, déploiement progressif (canary) | Endpoints en ligne ou batch gérés, mise à l'échelle automatique |
| Surveillance | Journal de l'API, endpoint `/stats`, script `maintai.drift` | À brancher soi-même : Prometheus, Grafana, Evidently… | Azure Monitor et détection de dérive des données intégrés |
| Quand ça vaut la complexité | Petit projet, petite équipe, déploiement sur une seule machine | Grande équipe MLOps, gros volumes, GPU, volonté de ne pas dépendre d'un fournisseur cloud | Entreprise déjà sur Azure qui veut un service clé en main, avec SLA et gouvernance |

Pour MaintAI aujourd'hui, que recommandez-vous, et à partir de quand changeriez-vous d'avis ?

Pour MaintAI aujourd'hui (un seul modèle léger, une petite équipe, peu de requêtes), notre chaîne MLflow + DVC + Docker + GitHub Actions suffit : elle est simple, gratuite et entièrement maîtrisée. Nous passerions à Kubeflow ou Azure ML le jour où il faudrait entraîner sur de gros volumes ou des GPU, gérer plusieurs modèles en parallèle, garantir une haute disponibilité avec mise à l'échelle automatique, ou répondre à des exigences d'entreprise (sécurité, audit, SLA).

## 6. Décision : l'ADR 006

Dans `docs/adr/006-deploiement.md` : comment l'image et le modèle arrivent sur le PC de déploiement, et comment revenir en arrière. Résumez en deux phrases :

À chaque tag `v*`, GitHub Actions publie une image Docker versionnée sur ghcr.io et garde le modèle entraîné (`models/` et `data/sensors.csv`) en artefact du run : le PC de déploiement n'a qu'à tirer l'image et monter le modèle en volume via `deploy/compose.yaml`. Pour revenir en arrière, on remet l'ancien tag dans `MAINTAI_IMAGE` du fichier `.env` puis on relance `docker compose up -d`, ce qui prend quelques secondes puisque l'ancienne image est déjà sur la machine.

## 7. Questions de compréhension

1. Intégration continue : que vérifie-t-elle, et que ne vérifie-t-elle pas ?
   Elle vérifie automatiquement, à chaque push et pull request, le style (`ruff`), que l'entraînement aboutit, que les tests passent (`pytest`) et que l'image Docker se construit. Elle ne vérifie pas la qualité du modèle sur les vraies données de production, ni le comportement en conditions réelles (réseau, machine de déploiement, charge), ni la dérive des données dans le temps.
2. Pourquoi l'image n'est-elle publiée que pour un tag `v*`, et pas à chaque push ?
   Pour ne publier que des versions officielles, testées et numérotées (v0.5.0, v0.5.1…), qu'on peut retrouver et redéployer. Publier à chaque push remplirait le registre d'images intermédiaires sans nom clair.
3. Le mot de passe de ghcr.io n'apparaît nulle part dans `ci.yml`. D'où vient-il ?
   De `${{ secrets.GITHUB_TOKEN }}` : un jeton temporaire créé automatiquement par GitHub Actions pour chaque run, avec les droits déclarés dans `permissions:` (`packages: write`). Il expire à la fin du run.
4. `/health` répond `ok` mais les prédictions sont fausses. Lequel des trois niveaux de surveillance peut le voir ?
   Le niveau 3, la surveillance des données (`python -m maintai.drift`) : il vérifie si les relevés reçus ressemblent encore aux données d'entraînement. Le niveau 1 (`/health`) dit seulement que l'API tourne, et le niveau 2 (journal et `/stats`) ne suit que les requêtes, les codes HTTP et les durées.

## 8. Le rendu Git

- Lien de la pull request : [À COMPLÉTER]
- La CI est verte sur la pull request : oui
- Le tag `tp7` existe sur GitHub : [À COMPLÉTER : oui / non ; à faire à la fin avec `git tag tp7` puis `git push --tags`]
- `git status` avant le commit : `.env`, `models/`, `logs/` ou `data/*.csv` apparaissaient-ils ? non

## 9. Ce qui reste flou

