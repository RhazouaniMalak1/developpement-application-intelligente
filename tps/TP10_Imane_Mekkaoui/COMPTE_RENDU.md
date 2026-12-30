# Compte rendu · TP10 : MaintAI 1.0, mesuré, expliqué, documenté

**Groupe :** …  ·  **Membres :** …  ·  **Date :** 30/12/2026

> Remplissez chaque partie dans ce fichier, puis rendez-le avec la pull request du TP10.
> Collez les sorties du terminal entre les lignes ``` (trois accents graves).
> Quand une partie demande une **prédiction**, écrivez-la **avant** d'exécuter, et ne la corrigez pas ensuite.

---

## 1. Mise en place (dans `TP/TP10`)

Dernière ligne de `python -m pytest` avant d'écrire le moindre code :

```
======= 28 failed, 105 passed, 4 warnings =======
(échecs attendus : NotImplementedError dans evaluation/explain/api, pytest.fail dans test_comportement, TODO dans model_card)
```

## 2. Sprint 1 : mesurer, puis choisir le seuil par le coût

**Prédiction.** Avec une panne ratée à 10 000 DH et une fausse alerte à 1 500 DH, le seuil le moins cher sera-t-il plus haut ou plus bas que 0,3 ? Pourquoi ?

Plus bas que 0,3. Une panne ratée coûte ~6,7× plus qu'une fausse alerte, donc il vaut mieux alerter plus souvent (seuil plus bas) pour rater moins de pannes. Le seuil théorique `1500/(10000+1500) ≈ 0,13` confirme qu'on doit descendre sous 0,3.

Vos fonctions `matrice_confusion`, `metriques`, `cout`, `meilleur_seuil` et `seuil_theorique` :

```python
def matrice_confusion(y_vrai, proba, seuil: float) -> dict:
    vp = fp = fn = vn = 0
    for y, p in zip(y_vrai, proba):
        alerte = p >= seuil
        if alerte and y == 1:
            vp += 1
        elif alerte and y == 0:
            fp += 1
        elif not alerte and y == 1:
            fn += 1
        else:
            vn += 1
    return {"vp": vp, "fp": fp, "fn": fn, "vn": vn}


def metriques(m: dict) -> dict:
    vp, fp, fn = m["vp"], m["fp"], m["fn"]
    rappel = vp / (vp + fn) if (vp + fn) else 0.0
    precision = vp / (vp + fp) if (vp + fp) else 0.0
    f1 = (2 * rappel * precision / (rappel + precision)) if (rappel + precision) else 0.0
    return {"rappel": round(rappel, 3), "precision": round(precision, 3), "f1": round(f1, 3)}


def cout(m: dict, cout_panne: float, cout_alerte: float) -> float:
    return m["fn"] * cout_panne + m["fp"] * cout_alerte


def meilleur_seuil(lignes: list[dict]) -> dict:
    return min(lignes, key=lambda ligne: (ligne["cout"], -ligne["seuil"]))


def seuil_theorique(cout_panne: float, cout_alerte: float) -> float:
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

Parce que le F1 traite rappel et précision de façon symétrique, alors que le coût ne l'est pas : rater une panne (10 000 DH) coûte beaucoup plus qu'une fausse alerte (1 500 DH). Le meilleur F1 (0,35) accepte plus de FN et finit plus cher (459 500 DH) que le seuil 0,15 (348 500 DH).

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

Oui, le même ordre : vibration > température > charge > heures. C'est cohérent avec `dataset.py`, où le coefficient de risque sur la vibration (0,6) domine largement ceux de la température (0,08), de la charge (0,03) et des heures (0,00008).

Vos fonctions `importance_globale`, `contributions` et la route `/v1/explain` :

```python
def importance_globale(model) -> dict:
    clf = model.named_steps["clf"]
    return {f: round(float(c), 3) for f, c in zip(FEATURES, clf.coef_[0])}


def contributions(model, releve: dict) -> dict:
    clf = model.named_steps["clf"]
    z = model.named_steps["scale"].transform(pd.DataFrame([releve])[FEATURES])[0]
    contrib = {f: round(float(c * zi), 3) for f, c, zi in zip(FEATURES, clf.coef_[0], z)}
    contrib = dict(sorted(contrib.items(), key=lambda kv: abs(kv[1]), reverse=True))
    base = round(float(clf.intercept_[0]), 3)
    logit = round(base + sum(contrib.values()), 3)
    probabilite = round(1 / (1 + math.exp(-logit)), 4)
    return {"base": base, "contributions": contrib, "logit": logit, "probabilite": probabilite}


@router.post("/explain", response_model=ExplicationOut)
def explain(reading: SensorReading) -> ExplicationOut:
    predictor = state.get("predictor")
    if predictor is None:
        raise HTTPException(status_code=503, detail="Modèle non chargé : lancez python -m maintai.train puis redémarrez l'API")
    e = contributions(predictor.model, reading.model_dump())
    return ExplicationOut(**e)
```

Un relevé de votre choix envoyé à `/v1/explain` (dans `/docs`), et ce que vous diriez au chef d'équipe en une phrase :

```
POST /v1/explain
{"temperature_c": 85.0, "vibration_mm_s": 9.0, "load_pct": 95.0, "runtime_hours": 19000}
→ {"probabilite": 0.9998, "base": -3.728, "contributions": {"vibration_mm_s": 6.06, "temperature_c": 3.447, "load_pct": 1.846, "runtime_hours": 1.115}}
```

Cette machine est en alerte quasi certaine (p ≈ 1) surtout à cause de la vibration, puis de la température : il faut l'inspecter en priorité.

## 4. Sprint 3 : tester le comportement, documenter, livrer

Vos tests de `tests/test_comportement.py` :

```python
@pytest.mark.parametrize("variable", FEATURES)
def test_plus_d_usure_ne_fait_jamais_baisser_le_risque(model, variable):
    apres = {**NORMAL, variable: NORMAL[variable] + HAUSSES[variable]}
    assert proba(model, apres) >= proba(model, NORMAL)


def test_l_ordre_des_champs_ne_change_rien(model):
    inverse = dict(reversed(list(NORMAL.items())))
    assert proba(model, inverse) == pytest.approx(proba(model, NORMAL))


def test_une_machine_tres_usee_declenche_une_alerte(model):
    usee = {"temperature_c": 85.0, "vibration_mm_s": 9.0, "load_pct": 95.0, "runtime_hours": 19000}
    assert proba(model, usee) >= get_settings().threshold
```

Classez les fichiers de `tests/` par niveau (un fichier peut apparaître deux fois) :

| Niveau | Fichiers |
|---|---|
| données (colonnes attendues, fichier refusé, découpage stratifié) | test_data.py |
| modèle (meilleur que la baseline, qualité minimale, direction, invariance, explications) | test_train.py, test_comportement.py, test_evaluation.py, test_explain.py |
| API (une requête HTTP, son code et sa réponse : 200, 401, 403, 422, 503) | test_api.py, test_security.py, test_explain_api.py, test_assistant_api.py, test_monitoring.py |
| client et interface (le client Python, l'application Streamlit) | test_client.py, test_ui.py |
| RAG et LLM (recherche, réponses citées, injections, avec un faux LLM) | test_rag.py, test_llm.py, test_answer.py, test_securite_rag.py, test_assistant_api.py |
| livraison (paquet, Docker, CI, fiche du modèle) | test_package.py, test_cli.py, test_docker.py, test_ci.py, test_model_card.py, test_tracking.py |

La fiche `docs/model_card.md` est remplie (`tests/test_model_card.py` passe) : oui.

Le tag `v1.0.0` et l'image publiée sur `ghcr.io` (lien) :

À faire au rendu Git : `git tag v1.0.0 && git push origin v1.0.0` → image `ghcr.io/<compte>/maintai:v1.0.0` (CI du workflow).

## 5. Décision : l'ADR 009 « le seuil par le coût »

Copiez `docs/adr/000-modele.md` en `docs/adr/009-seuil-par-le-cout.md`. Les coûts retenus, le seuil choisi, ce qu'il coûte et ce qu'il change pour l'atelier (nombre d'alertes, pannes encore ratées).

Fait : `docs/adr/009-seuil-par-le-cout.md`. Coûts 10 000 / 1 500 DH → seuil **0,15** (348 500 DH / 1 000 relevés). Sur le test : 238 alertes (119 VP + 119 FP), 17 pannes encore ratées (FN), rappel 0,875.

## 6. Questions de compréhension

1. Le modèle a une exactitude de 0,864, exactement comme la méthode qui ne prédit jamais de panne. Est-il inutile ?
Non. La baseline « jamais de panne » a un rappel nul : elle ne détecte aucune panne. Notre modèle, au seuil 0,15, a le même taux de bonnes réponses global mais un rappel de 0,875 : il trouve la grande majorité des pannes. L'exactitude est trompeuse sur un jeu déséquilibré (~13,6 % de pannes).

2. Un collègue propose le seuil 0,5 « parce que c'est le milieu ». Que lui répondez-vous, chiffres à l'appui ?
Au seuil 0,5 : rappel 0,574, coût 622 000 DH / 1 000 relevés. Au seuil 0,15 : rappel 0,875, coût 348 500 DH. Le « milieu » rate près de la moitié des pannes et coûte presque le double. Avec une panne 6,7× plus chère qu'une fausse alerte, le milieu n'a aucun sens économique.

3. Pour ce modèle, base + contributions = logit. Pourquoi ce calcul exact ne marcherait-il pas tel quel pour une forêt aléatoire ?
Parce que la régression logistique est linéaire sur les variables standardisées : chaque coefficient × z_i est une contribution additive exacte (SHAP analytique). Une forêt combine des arbres non linéaires ; il n'y a pas de décomposition exacte coefficient × valeur, il faudrait une approximation (SHAP TreeExplainer, permutation, etc.).

4. Un test de comportement échoue après un nouvel entraînement, alors que tous les tests unitaires passent. Que s'est-il probablement passé ?
Le code est encore correct, mais le **comportement du modèle** a changé (autres données, autre seed, autre hyperparamètre, autre seuil). Les tests unitaires vérifient la logique ; les tests de comportement vérifient des propriétés du modèle entraîné (rappel mini, monotonicité, alerte sur machine usée).

## 7. Le rendu Git

Branche, commits, lien de la pull request, état de la CI (verte ?), tag :

```
pytest final : 133 passed, 4 warnings in 51.62s
version : 1.0.0
seuil : 0.15 (config + train)
PR / tag v1.0.0 / CI : à pousser sur le dépôt du cours
```

## 8. Ce qui reste flou

Rien de bloquant sur le code TP10. Le rendu Git (branche, PR, tag `v1.0.0`, publication ghcr.io) dépend du dépôt distant du cours.
