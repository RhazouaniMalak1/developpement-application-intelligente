# Compte rendu · TP10 : MaintAI 1.0, mesuré, expliqué, documenté

**Groupe :** G1  ·  **Membres :** Najim Aya  ·  **Date :** 30/12/2026

> Remplissez chaque partie dans ce fichier, puis rendez-le avec la pull request du TP10.
> Collez les sorties du terminal entre les lignes ``` (trois accents graves).
> Quand une partie demande une **prédiction**, écrivez-la **avant** d'exécuter, et ne la corrigez pas ensuite.

---

## 1. Mise en place (dans `TP/TP10`)

Dernière ligne de `python -m pytest` avant d'écrire le moindre code :

```
============================= 29 failed, 104 passed, 4 warnings in 94.04s (0:01:34) =============================
```

Le premier lancement n'a pas pu démarrer car `pytest` n'était pas installé dans `.venv` (`No module named pytest`). Après `pip install -r requirements.txt`, ce résultat de référence a bien été obtenu avant toute modification du code. Les échecs concernaient les squelettes TP10, les tests comportementaux à écrire, la fiche modèle et le package non installé.

Génération et entraînement après implémentation (`python -m maintai.dataset`, puis `python -m maintai.train`) :

```
5000 relevés écrits dans C:\Users\ad\Downloads\Session12_TP10 (1)\data\sensors.csv (taux de panne : 13.6%)
{
  "model": {
    "accuracy": 0.864,
    "recall": 0.875,
    "precision": 0.5,
    "threshold": 0.15
  },
  "baseline": {
    "accuracy": 0.864,
    "recall": 0.0
  },
  "n_train": 4000,
  "n_test": 1000
}
Modèle sauvegardé dans C:\Users\ad\Downloads\Session12_TP10 (1)\models\model.joblib
Run MLflow : 8131442e9f854a51af72ba9a3ff481dc
```

## 2. Sprint 1 : mesurer, puis choisir le seuil par le coût

**Prédiction.** Avec une panne ratée à 10 000 DH et une fausse alerte à 1 500 DH, le seuil le moins cher sera-t-il plus haut ou plus bas que 0,3 ? Pourquoi ?

Je prédis un seuil plus bas que 0,30 : une panne ratée coûte environ 6,67 fois plus qu'une fausse alerte. Si les probabilités sont calibrées, l'équilibre théorique est 1 500 / (10 000 + 1 500) = 0,130 ; les probabilités mesurées sur le jeu de test peuvent déplacer le seuil empirique.

Vos fonctions `matrice_confusion`, `metriques`, `cout`, `meilleur_seuil` et `seuil_theorique` :

```python
def matrice_confusion(y_vrai, proba, seuil: float) -> dict:
    vp = fp = fn = vn = 0
    for vrai, probabilite in zip(y_vrai, proba, strict=True):
        alerte = probabilite >= seuil
        panne = vrai == 1
        if alerte and panne:
            vp += 1
        elif alerte:
            fp += 1
        elif panne:
            fn += 1
        else:
            vn += 1
    return {"vp": vp, "fp": fp, "fn": fn, "vn": vn}


def metriques(m: dict) -> dict:
    rappel = m["vp"] / (m["vp"] + m["fn"]) if m["vp"] + m["fn"] else 0.0
    precision = m["vp"] / (m["vp"] + m["fp"]) if m["vp"] + m["fp"] else 0.0
    f1 = 2 * rappel * precision / (rappel + precision) if rappel + precision else 0.0
    return {"rappel": round(rappel, 3), "precision": round(precision, 3), "f1": round(f1, 3)}


def cout(m: dict, cout_panne: float, cout_alerte: float) -> float:
    return m["fn"] * cout_panne + m["fp"] * cout_alerte


def meilleur_seuil(lignes: list[dict]) -> dict:
    return min(lignes, key=lambda ligne: (ligne["cout"], -ligne["seuil"]))


def seuil_theorique(cout_panne: float, cout_alerte: float) -> float:
    return cout_alerte / (cout_panne + cout_alerte)
```

Sortie de `python -m maintai.evaluation` :

Le premier lancement, avant l'implémentation, s'est arrêté sur le squelette :

```
NotImplementedError: TP10 · sprint 1 : matrice_confusion
```

Sortie de la relance réussie :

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
| F1 | 0,680 | 0,683 | 0,636 |
| coût pour 1 000 relevés (DH) | 433 000 | 459 500 | 348 500 |

Pourquoi le seuil du meilleur F1 n'est-il pas le moins cher ?

Le F1 équilibre rappel et précision sans connaître les coûts métier. À 0,35, il minimise légèrement les faux positifs par rapport au seuil 0,15, mais manque 38 pannes au lieu de 17 ; à 10 000 DH par panne manquée, le coût total monte à 459 500 DH. Le seuil 0,15 accepte plus de fausses alertes (119 au lieu de 53) pour réduire le nombre de pannes ratées, et revient à 348 500 DH.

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

Oui. Les deux méthodes classent la vibration en premier, puis la température, la charge et les heures de fonctionnement. C'est cohérent avec `maintai/dataset.py`, où la vibration a le plus grand coefficient direct de risque ; les coefficients standardisés dépendent aussi de la dispersion des variables. La permutation mesure l'effet sur l'average precision sur le jeu de test.

Vos fonctions `importance_globale`, `contributions` et la route `/v1/explain` :

```python
def importance_globale(model) -> dict:
    coefficients = model.named_steps["clf"].coef_[0]
    return {feature: round(float(coefficient), 3) for feature, coefficient in zip(FEATURES, coefficients)}


def contributions(model, releve: dict) -> dict:
    X = pd.DataFrame([releve])[FEATURES]
    z = model.named_steps["scale"].transform(X)[0]
    clf = model.named_steps["clf"]
    brutes = {
        feature: float(coefficient * valeur)
        for feature, coefficient, valeur in zip(FEATURES, clf.coef_[0], z)
    }
    base = float(clf.intercept_[0])
    logit = base + sum(brutes.values())
    contributions_triees = {
        feature: round(valeur, 3)
        for feature, valeur in sorted(brutes.items(), key=lambda item: abs(item[1]), reverse=True)
    }
    if logit >= 0:
        probabilite = 1 / (1 + math.exp(-logit))
    else:
        exp_logit = math.exp(logit)
        probabilite = exp_logit / (1 + exp_logit)
    return {
        "base": round(base, 3),
        "contributions": contributions_triees,
        "logit": round(logit, 3),
        "probabilite": round(probabilite, 4),
    }


@router.post("/explain", response_model=ExplicationOut)
def explain(reading: SensorReading) -> ExplicationOut:
    predictor = state.get("predictor")
    if predictor is None:
        raise HTTPException(
            status_code=503,
            detail="Modèle non chargé : lancez python -m maintai.train puis redémarrez l'API",
        )
    return ExplicationOut(**contributions(predictor.model, reading.model_dump()))
```

Un relevé de votre choix envoyé à `/v1/explain` (dans `/docs`), et ce que vous diriez au chef d'équipe en une phrase :

```
POST /v1/explain (serveur local, requête HTTP avec clé de démonstration) :
{
    "probabilite": 0.9553,
    "base": -3.728,
    "contributions": {
        "vibration_mm_s": 3.125,
        "temperature_c": 1.733,
        "load_pct": 1.313,
        "runtime_hours": 0.619
    }
}
```

Au chef d'équipe : « Ce relevé a une probabilité estimée de panne de 95,53 %, principalement tirée vers le haut par la vibration ; vérifiez la machine et ses capteurs avant de décider d'une intervention. » La requête a été envoyée au point d'accès HTTP ; l'interface Swagger `/docs` n'a pas été utilisée ni capturée.

## 4. Sprint 3 : tester le comportement, documenter, livrer

Vos tests de `tests/test_comportement.py` :

```python
"""TP10 · sprint 3 : tester le comportement du modèle, et pas seulement le code.

Trois familles :
  - la qualité minimale : le modèle doit rester au-dessus d'un niveau convenu, sinon la CI est rouge ;
  - les tests de direction : plus de vibration ne doit jamais faire baisser le risque ;
  - les tests d'invariance : ce qui ne doit rien changer ne change rien.
"""
import joblib
import pandas as pd
import pytest

from maintai.config import FEATURES, get_settings
from maintai.evaluation import matrice_confusion, metriques

NORMAL = {"temperature_c": 60.0, "vibration_mm_s": 3.0, "load_pct": 60.0, "runtime_hours": 10000}
HAUSSES = {"temperature_c": 10, "vibration_mm_s": 2, "load_pct": 20, "runtime_hours": 5000}


@pytest.fixture
def model(trained_model):
    return joblib.load(trained_model / "models" / "model.joblib")


def proba(model, releve: dict) -> float:
    return float(model.predict_proba(pd.DataFrame([releve])[FEATURES])[0, 1])


def test_qualite_minimale_au_seuil_choisi(model, trained_model):
    from maintai.data import load_data, split

    _, X_test, _, y_test = split(load_data(trained_model / "sensors.csv"))
    p = model.predict_proba(X_test)[:, 1]
    m = metriques(matrice_confusion(list(y_test), list(p), get_settings().threshold))
    assert m["rappel"] >= 0.85
    assert m["precision"] >= 0.45


@pytest.mark.parametrize("variable", FEATURES)
def test_plus_d_usure_ne_fait_jamais_baisser_le_risque(model, variable):
    hausse = {**NORMAL, variable: NORMAL[variable] + HAUSSES[variable]}
    assert proba(model, hausse) > proba(model, NORMAL)


def test_l_ordre_des_champs_ne_change_rien(model):
    releve_inverse = dict(reversed(list(NORMAL.items())))
    assert proba(model, releve_inverse) == pytest.approx(proba(model, NORMAL))


def test_une_machine_tres_usee_declenche_une_alerte(model):
    tres_usee = {"temperature_c": 85.0, "vibration_mm_s": 9.0, "load_pct": 95.0, "runtime_hours": 19000}
    assert proba(model, tres_usee) >= get_settings().threshold
```

Classez les fichiers de `tests/` par niveau (un fichier peut apparaître deux fois) :

| Niveau | Fichiers |
|---|---|
| données (colonnes attendues, fichier refusé, découpage stratifié) | `test_data.py` |
| modèle (meilleur que la baseline, qualité minimale, direction, invariance, explications) | `test_train.py`, `test_comportement.py`, `test_evaluation.py`, `test_explain.py` |
| API (une requête HTTP, son code et sa réponse : 200, 401, 403, 422, 503) | `test_api.py`, `test_assistant_api.py`, `test_explain_api.py`, `test_security.py` |
| client et interface (le client Python, l'application Streamlit) | `test_client.py`, `test_cli.py`, `test_ui.py` |
| RAG et LLM (recherche, réponses citées, injections, avec un faux LLM) | `test_rag.py`, `test_answer.py`, `test_llm.py`, `test_securite_rag.py`, `test_assistant_api.py` |
| livraison (paquet, Docker, CI, fiche du modèle) | `test_package.py`, `test_docker.py`, `test_ci.py`, `test_model_card.py`, `test_tracking.py`, `test_monitoring.py` |

La fiche `docs/model_card.md` est remplie (`tests/test_model_card.py` passe) : oui, les cinq tests passent.

Le tag `v1.0.0` et l'image publiée sur `ghcr.io` (lien) :

Non créés/publiés : aucune opération Git n'a été effectuée, conformément à la consigne ; il n'y a donc ni tag, ni run CI GitHub, ni image GHCR.

## 5. Décision : l'ADR 009 « le seuil par le coût »

`docs/adr/009-seuil-par-le-cout.md` consigne le choix empirique 0,15, contre un seuil théorique de 0,1304. Avec 10 000 DH par panne ratée et 1 500 DH par fausse alerte, le coût du test est de 348 500 DH/1 000 relevés : 238 alertes au total (119 vraies, 119 fausses) et 17 pannes ratées. À 0,30, on aurait 164 alertes, 34 pannes ratées et 433 000 DH de coût mesuré.

## 6. Questions de compréhension

1. Non. L'exactitude cache le déséquilibre des classes : « jamais de panne » ne détecte aucune panne (rappel 0), alors qu'au seuil 0,15 le modèle détecte 119 des 136 pannes (rappel 0,875), avec une précision de 0,500. L'égalité d'exactitude à 0,864 ne signifie pas que leurs erreurs ont la même gravité.
2. Le seuil 0,5 donne rappel 0,574, précision 0,736, 58 pannes ratées et 28 fausses alertes, pour 622 000 DH. Le seuil 0,15 donne rappel 0,875, précision 0,500, 17 pannes ratées et 119 fausses alertes, pour 348 500 DH. Avec le coût des pannes retenu, le seuil « milieu » coûte 273 500 DH de plus par 1 000 relevés.
3. Pour une régression logistique, le logit est affine dans les variables standardisées : intercept + somme des coefficients multipliés par les variables. Une forêt combine des arbres et des découpages non linéaires ; elle n'a pas un unique intercept et des coefficients globaux qui permettent cette identité. Il faut une méthode d'explication adaptée aux arbres, telle que TreeSHAP, et non coefficient × variable.
4. Le nouvel entraînement a probablement changé le modèle effectivement testé : autre graine ou répartition, données, paramètres, seuil ou version d'artefact. Les tests unitaires peuvent vérifier séparément le code tout en passant sur des comportements différents ; il faut inspecter les métriques, les données et l'artefact, puis traiter le seuil comportemental comme une régression de modèle.

## 7. Le rendu Git

Branche, commits, lien de la pull request, état de la CI (verte ?), tag :

Aucune opération Git n'a été lancée, donc branche/commits/PR, état de CI distante et tag ne sont pas disponibles. La version locale du package est 1.0.0 ; tests et lint locaux passent. Le tag et la publication de l'image GHCR restent à faire dans le workflow GitHub après création de la PR/tag par l'équipe.

## 8. Ce qui reste flou

Les métriques et coûts sont issus d'un jeu synthétique de 5 000 relevés et d'un seul découpage train/test ; ils ne suffisent pas pour choisir un seuil de production. L'atelier doit confirmer les coûts, les volumes d'alertes supportables et la calibration sur des données réelles, puis décider de la surveillance de dérive et de la validation périodique. L'appel `/v1/explain` a été vérifié par HTTP sur le serveur local, mais aucune capture de l'interface Swagger `/docs` n'a été réalisée.
