# Compte rendu · TP10 : MaintAI 1.0, mesuré, expliqué, documenté

**Groupe :** G1  ·  **Membres :** Malak rhazouani  ·  **Date :** 12/30/2026

> Remplissez chaque partie dans ce fichier, puis rendez-le avec la pull request du TP10.
> Collez les sorties du terminal entre les lignes ``` (trois accents graves).
> Quand une partie demande une **prédiction**, écrivez-la **avant** d'exécuter, et ne la corrigez pas ensuite.

---

## 1. Mise en place (dans `TP/TP10`)

Dernière ligne de `python -m pytest` avant d'écrire le moindre code :

```
======================== 1 warning, 3 errors in 26.64s ========================
```

Les 3 erreurs de collecte (`test_answer.py`, `test_assistant_api.py`, `test_securite_rag.py` : `No module named 'tests.test_llm'`) viennent du Python de la machine. Le paquet `torchvista` installe son propre dossier `tests` dans `site-packages`, et ce dossier passe avant le dossier `tests/` du projet. Pour lancer la suite quand même, j'ai déclaré d'abord le dossier `tests/` du projet, sans modifier le projet. Dernière ligne obtenue, toujours avant d'écrire le code :

```
30 failed, 102 passed, 3 warnings, 1 error in 60.16s (0:01:00)
```

## 2. Sprint 1 : mesurer, puis choisir le seuil par le coût

**Prédiction.** Avec une panne ratée à 10 000 DH et une fausse alerte à 1 500 DH, le seuil le moins cher sera-t-il plus haut ou plus bas que 0,3 ? Pourquoi ?

Plus bas. Rater une panne coûte environ 6,7 fois plus cher qu'une fausse alerte. Il vaut donc mieux alerter plus souvent, quitte à avoir plus de fausses alertes. Alerter vaut la peine dès que p × 10 000 > (1 − p) × 1 500, c'est-à-dire p > 1 500 / 11 500 ≈ 0,13.

Vos fonctions `matrice_confusion`, `metriques`, `cout`, `meilleur_seuil` et `seuil_theorique` :

```python
def matrice_confusion(y_vrai, proba, seuil: float) -> dict:
    """Les quatre cases : vrais positifs, faux positifs, faux négatifs, vrais négatifs."""
    m = {"vp": 0, "fp": 0, "fn": 0, "vn": 0}
    for y, p in zip(y_vrai, proba):
        alerte = p >= seuil
        if alerte and y == 1:
            m["vp"] += 1
        elif alerte:
            m["fp"] += 1
        elif y == 1:
            m["fn"] += 1
        else:
            m["vn"] += 1
    return m


def metriques(m: dict) -> dict:
    """Rappel, précision et F1 à partir de la matrice ; 0 quand la division est impossible."""
    vp, fp, fn = m["vp"], m["fp"], m["fn"]
    rappel = vp / (vp + fn) if vp + fn else 0.0
    precision = vp / (vp + fp) if vp + fp else 0.0
    f1 = 2 * rappel * precision / (rappel + precision) if rappel + precision else 0.0
    return {"rappel": round(rappel, 3), "precision": round(precision, 3), "f1": round(f1, 3)}


def cout(m: dict, cout_panne: float, cout_alerte: float) -> float:
    """Une panne ratée coûte cout_panne ; une fausse alerte coûte cout_alerte."""
    return m["fn"] * cout_panne + m["fp"] * cout_alerte


def meilleur_seuil(lignes: list[dict]) -> dict:
    """Le seuil de plus faible coût ; à coût égal, le plus haut (moins d'alertes)."""
    return min(lignes, key=lambda ligne: (ligne["cout"], -ligne["seuil"]))


def seuil_theorique(cout_panne: float, cout_alerte: float) -> float:
    """Le seuil qui minimise le coût si les probabilités du modèle sont justes (bien calibrées)."""
    return cout_alerte / (cout_panne + cout_alerte)
```

Sortie de `python -m maintai.evaluation` :

```
 seuil   VP   FP   FN   VN  rappel précision     F1   coût (DH)
  0.05  132  229    4  635   0.971     0.366  0.531     383,500
  0.10  125  163   11  701   0.919     0.434  0.590     354,500
  0.15  119  119   17  745   0.875     0.500  0.636     348,500  <- le moins cher
  0.20  114   96   22  768   0.838     0.543  0.659     364,000
  0.25  108   78   28  786   0.794     0.581  0.671     397,000
  0.30  102   62   34  802   0.750     0.622  0.680     433,000
  0.35   98   53   38  811   0.721     0.649  0.683     459,500
  0.40   93   47   43  817   0.684     0.664  0.674     500,500
  0.45   87   37   49  827   0.640     0.702  0.669     545,500
  0.50   78   28   58  836   0.574     0.736  0.645     622,000
  0.55   72   22   64  842   0.529     0.766  0.626     673,000
  0.60   65   18   71  846   0.478     0.783  0.594     737,000
  0.65   62   15   74  849   0.456     0.805  0.582     762,500
  0.70   55   10   81  854   0.404     0.846  0.547     825,000
  0.75   49    5   87  859   0.360     0.907  0.516     877,500
  0.80   37    4   99  860   0.272     0.902  0.418     996,000
  0.85   33    2  103  862   0.243     0.943  0.386   1,033,000
  0.90   22    1  114  863   0.162     0.957  0.277   1,141,500
  0.95   13    0  123  864   0.096     1.000  0.174   1,230,000
Seuil théorique : 0.130 ; seuil mesuré le moins cher : 0.15
Pour l'adopter : python -m maintai.train --threshold 0.15
```

| | Seuil 0,3 (avant) | Meilleur F1 | Le moins cher |
|---|---|---|---|
| seuil | 0,30 | 0,35 | 0,15 |
| rappel / précision | 0,750 / 0,622 | 0,721 / 0,649 | 0,875 / 0,500 |
| coût pour 1 000 relevés (DH) | 433 000 | 459 500 | 348 500 |

Pourquoi le seuil du meilleur F1 n'est-il pas le moins cher ?

Le F1 donne le même poids au rappel et à la précision, donc aux pannes ratées et aux fausses alertes. Ici, une panne ratée (10 000 DH) coûte 6,7 fois plus qu'une fausse alerte (1 500 DH). Au seuil 0,35 (meilleur F1), il reste 38 pannes ratées. Au seuil 0,15, il n'en reste que 17, au prix de 66 fausses alertes de plus (119 au lieu de 53). Les 21 pannes évitées font gagner 210 000 DH et les fausses alertes en plus coûtent 99 000 DH : le seuil 0,15 revient donc 111 000 DH moins cher.

## 3. Sprint 2 : expliquer le modèle

Sortie de `python -m maintai.explain` :

```
Coefficients (effet d'un écart-type sur le logit) : {'temperature_c': 1.37, 'vibration_mm_s': 2.164, 'load_pct': 1.248, 'runtime_hours': 0.718}
Importance par permutation (baisse de l'average precision) : {'temperature_c': 0.171, 'vibration_mm_s': 0.519, 'load_pct': 0.162, 'runtime_hours': 0.055}
Relevé : {'temperature_c': 72.5, 'vibration_mm_s': 6.1, 'load_pct': 85.0, 'runtime_hours': 15000}
  base (relevé moyen) : -3.728
  vibration_mm_s   +3.125
  temperature_c    +1.733
  load_pct         +1.313
  runtime_hours    +0.619
  logit = +3.062  ->  probabilité 0.9553
  le modèle donne : 0.9553
```

L'ordre des variables (coefficients, puis permutation) est-il le même ? Est-il celui que vous attendiez en lisant `maintai/dataset.py` ?

Oui, l'ordre est le même avec les deux méthodes : vibration > température > charge > heures. La vibration arrive loin devant avec la permutation (0,519 contre 0,171). C'est aussi l'ordre attendu à la lecture de `dataset.py`, à condition de multiplier chaque poids du risque par l'écart-type de sa variable, puisque le modèle travaille sur des variables standardisées :
- vibration : 0,6 × 2,12 (gamma(2 ; 1,5)) ≈ 1,27
- température : 0,08 × 10 = 0,8
- charge : 0,03 × 23,1 (uniforme 20–100) ≈ 0,69
- heures : 0,00008 × 5 774 (uniforme 0–20 000) ≈ 0,46

Lus sans les écarts-types, les poids bruts (0,00008 pour les heures) donneraient une fausse idée de l'ordre.

Vos fonctions `importance_globale`, `contributions` et la route `/v1/explain` :

```python
def importance_globale(model) -> dict:
    """Le coefficient de chaque variable standardisée : l'effet d'un écart-type sur le logit."""
    clf = model.named_steps["clf"]
    return {f: round(float(c), 3) for f, c in zip(FEATURES, clf.coef_[0])}


def contributions(model, releve: dict) -> dict:
    """Valeurs SHAP exactes d'un relevé, sur l'échelle du logit."""
    clf = model.named_steps["clf"]
    z = model.named_steps["scale"].transform(pd.DataFrame([releve])[FEATURES])[0]
    contrib = {f: float(c * v) for f, c, v in zip(FEATURES, clf.coef_[0], z)}
    base = float(clf.intercept_[0])
    logit = base + sum(contrib.values())
    proba = 1 / (1 + math.exp(-logit))
    triees = dict(sorted(contrib.items(), key=lambda kv: abs(kv[1]), reverse=True))
    return {
        "base": round(base, 3),
        "contributions": {f: round(v, 3) for f, v in triees.items()},
        "logit": round(logit, 3),
        "probabilite": round(proba, 4),
    }


# maintai/api/main.py
@router.post("/explain", response_model=ExplicationOut)
def explain(reading: SensorReading) -> ExplicationOut:
    """TP10 : la probabilité, et ce que chaque variable y a contribué."""
    predictor = state.get("predictor")
    if predictor is None:
        raise HTTPException(
            status_code=503,
            detail="Modèle non chargé : lancez python -m maintai.train puis redémarrez l'API",
        )
    e = contributions(predictor.model, reading.model_dump())
    return ExplicationOut(probabilite=e["probabilite"], base=e["base"], contributions=e["contributions"])
```

Un relevé de votre choix envoyé à `/v1/explain` (dans `/docs`), et ce que vous diriez au chef d'équipe en une phrase :

Requête envoyée avec le `TestClient` de FastAPI (même route et même clé que dans `/docs`) :

```
POST /v1/explain {"temperature_c": 68.0, "vibration_mm_s": 7.5, "load_pct": 55.0, "runtime_hours": 4000}
200
{
  "probabilite": 0.7105,
  "base": -3.728,
  "contributions": {
    "vibration_mm_s": 4.542,
    "temperature_c": 1.116,
    "runtime_hours": -0.746,
    "load_pct": -0.286
  }
}
```

« Cette machine est jeune (4 000 h) et peu chargée (55 %), ce qui fait baisser son risque, mais sa vibration de 7,5 mm/s suffit à faire monter la probabilité de panne à 71 % : il faut l'inspecter, en commençant par la vibration. »

## 4. Sprint 3 : tester le comportement, documenter, livrer

Vos tests de `tests/test_comportement.py` :

```python
@pytest.mark.parametrize("variable", FEATURES)
def test_plus_d_usure_ne_fait_jamais_baisser_le_risque(model, variable):
    plus_use = {**NORMAL, variable: NORMAL[variable] + HAUSSES[variable]}
    assert proba(model, plus_use) > proba(model, NORMAL)


def test_l_ordre_des_champs_ne_change_rien(model):
    inverse = dict(reversed(list(NORMAL.items())))
    assert list(inverse) != list(NORMAL)
    assert proba(model, inverse) == pytest.approx(proba(model, NORMAL))


def test_une_machine_tres_usee_declenche_une_alerte(model):
    use = {"temperature_c": 85.0, "vibration_mm_s": 9.0, "load_pct": 95.0, "runtime_hours": 19000}
    assert proba(model, use) >= get_settings().threshold
```

Classez les fichiers de `tests/` par niveau (un fichier peut apparaître deux fois) :

| Niveau | Fichiers |
|---|---|
| données (colonnes attendues, fichier refusé, découpage stratifié) | `test_data.py` |
| modèle (meilleur que la baseline, qualité minimale, direction, invariance, explications) | `test_train.py`, `test_comportement.py`, `test_evaluation.py`, `test_explain.py`, `test_tracking.py`, `test_monitoring.py` (dérive) |
| API (une requête HTTP, son code et sa réponse : 200, 401, 403, 422, 503) | `test_api.py`, `test_security.py`, `test_explain_api.py`, `test_assistant_api.py`, `test_monitoring.py` (journal des requêtes, `/stats`) |
| client et interface (le client Python, l'application Streamlit) | `test_client.py`, `test_cli.py`, `test_ui.py` |
| RAG et LLM (recherche, réponses citées, injections, avec un faux LLM) | `test_llm.py`, `test_rag.py`, `test_answer.py`, `test_securite_rag.py`, `test_assistant_api.py` |
| livraison (paquet, Docker, CI, fiche du modèle) | `test_package.py`, `test_docker.py`, `test_ci.py`, `test_model_card.py` |

La fiche `docs/model_card.md` est remplie (`tests/test_model_card.py` passe) : oui (5 tests sur 5).

Résultat de toute la suite après le TP10 (même contournement qu'en partie 1) :

```
FAILED tests/test_package.py::test_installed_version_matches_the_code - Asser...
FAILED tests/test_tracking.py::test_run_stores_the_model - mlflow.exceptions....
FAILED tests/test_tracking.py::test_options_change_the_run - OSError: [WinErr...
ERROR tests/test_api.py::test_health - OSError: [WinError 1114] Une routine d...
3 failed, 129 passed, 3 warnings, 1 error in 55.14s
```

Tous les tests du TP10 passent (`test_evaluation`, `test_explain`, `test_explain_api`, `test_comportement`, `test_model_card`). Les 4 échecs restants viennent de l'environnement local, pas du code :
- `OSError: [WinError 1114]` : la DLL `torch\lib\c10.dll` ne se charge pas, et MLflow importe `torch`.
- `test_package` : l'ancienne installation `maintai 0.5.0` est encore active (`assert '0.5.0' == ...`). Un `pip install -e .` la remplacerait, mais pip n'avait pas accès au réseau.

`ruff check .` : `All checks passed!`

Le tag `v1.0.0` et l'image publiée sur `ghcr.io` (lien) :

À compléter. Le dossier de travail n'est pas un dépôt Git : le tag n'a pas été créé et l'image n'a pas été publiée depuis cette machine. Le code est prêt : `__version__ = "1.0.0"`, et les images de `Dockerfile` et `compose.yaml` s'appellent `maintai:1.0.0`.

## 5. Décision : l'ADR 009 « le seuil par le coût »

Écrit dans `docs/adr/009-seuil-par-le-cout.md`, à partir du modèle de `docs/adr/000-modele.md`.
- **Coûts retenus** : une panne ratée coûte 10 000 DH, une fausse alerte 1 500 DH.
- **Seuil choisi** : 0,15, désormais la valeur par défaut de `MAINTAI_THRESHOLD` dans `maintai/config.py`. Le seuil théorique est 0,130.
- **Ce qu'il coûte** : 348 500 DH pour 1 000 relevés, contre 433 000 DH au seuil 0,30, soit 84 500 DH de moins.
- **Ce qu'il change pour l'atelier** : 238 alertes au lieu de 164, dont une sur deux est fausse (119). Les pannes encore ratées passent de 34 à 17 sur 136. Rappel 0,875, précision 0,500.

Après le réentraînement au seuil 0,15 (`python -m maintai.train`) : exactitude 0,864, rappel 0,875, précision 0,5.

## 6. Questions de compréhension

1. **Le modèle a une exactitude de 0,864, exactement comme la méthode qui ne prédit jamais de panne. Est-il inutile ?**
   Non. Au seuil 0,15, son exactitude est bien 0,864, comme celle de la baseline. Mais la baseline rate les 136 pannes du jeu de test (rappel 0), ce qui coûte 1 360 000 DH. Le modèle en détecte 119 (rappel 0,875) et coûte 348 500 DH. Comme 86,4 % des relevés sont sans panne, l'exactitude ne mesure presque que les machines saines : il faut regarder le rappel, la précision et le coût.

2. **Un collègue propose le seuil 0,5 « parce que c'est le milieu ». Que lui répondez-vous, chiffres à l'appui ?**
   Que 0,5 n'est le bon seuil que si les deux erreurs coûtent la même chose, ce qui n'est pas le cas ici. Au seuil 0,5, on rate 58 pannes sur 136 (rappel 0,574) et on paie 622 000 DH pour 1 000 relevés. Au seuil 0,15, on rate 17 pannes et on paie 348 500 DH, soit 273 500 DH de moins. Le seuil se déduit des coûts : 1 500 / (10 000 + 1 500) ≈ 0,13 en théorie, et 0,15 mesuré.

3. **Pour ce modèle, base + contributions = logit. Pourquoi ce calcul exact ne marcherait-il pas tel quel pour une forêt aléatoire ?**
   La régression logistique est linéaire sur le logit : le logit est une somme de termes coefficient × valeur standardisée, et chaque terme est la contribution d'une variable. Une forêt aléatoire n'a ni coefficients ni logit linéaire. Elle fait la moyenne de nombreux arbres, et chaque arbre découpe l'espace par seuils successifs. L'effet d'une variable dépend donc des valeurs des autres variables (interactions) et n'est pas constant. Il faut alors une autre méthode pour répartir la prédiction entre les variables, par exemple SHAP pour les arbres (TreeSHAP).

4. **Un test de comportement échoue après un nouvel entraînement, alors que tous les tests unitaires passent. Que s'est-il probablement passé ?**
   Le code est correct, c'est le modèle appris qui a changé. Les données ont pu changer (une nouvelle version, une autre graine, une dérive), ou bien un réglage (`C`, le type de modèle, le seuil). Le nouveau modèle ne respecte plus une attente métier : par exemple plus de vibration ne fait plus monter le risque, une machine très usée ne déclenche plus d'alerte, ou le rappel passe sous 0,85. Les tests unitaires vérifient les fonctions, pas ce que le modèle a appris. Il faut regarder les données et les paramètres de ce run dans MLflow avant de livrer le modèle.

## 7. Le rendu Git

Branche, commits, lien de la pull request, état de la CI (verte ?), tag :

À compléter. Le dossier `maintai-starter-tp10` n'est pas un dépôt Git sur cette machine : il n'y a donc encore ni branche, ni commit, ni pull request, ni CI, ni tag `v1.0.0`.

Fichiers modifiés ou créés pour le TP10, à committer :
- `maintai/evaluation.py`
- `maintai/explain.py`
- `maintai/api/main.py`
- `maintai/config.py` (seuil 0,15)
- `maintai/__init__.py` (version 1.0.0)
- `Dockerfile` et `compose.yaml` (image `maintai:1.0.0`)
- `tests/test_comportement.py`
- `docs/model_card.md`
- `docs/adr/009-seuil-par-le-cout.md`
- `COMPTE_RENDU.md`

## 8. Ce qui reste flou

…
