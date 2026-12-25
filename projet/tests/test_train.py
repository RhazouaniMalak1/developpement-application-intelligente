import json

import pytest
from sklearn.pipeline import Pipeline

from delivai.config import MAIN_METRIC, TARGET, TEST_SIZE
from delivai.data import feature_columns, load_data, split
from delivai.models import candidates
from delivai.train import HIGHER_IS_BETTER, build_preprocessing, evaluate, main


def test_load_data_charge_et_contient_cible():
    df = load_data()
    assert len(df) > 100
    assert TARGET in df.columns
    assert df[TARGET].isna().sum() == 0


def test_feature_columns_exclut_cible_et_id():
    df = load_data()
    cols = feature_columns(df)
    assert TARGET not in cols
    assert "date_achat" not in cols
    assert "ID" not in cols


def test_split_tailles_et_reproductibilite():
    df = load_data()
    X_train1, X_test1, y_train1, y_test1 = split(df)
    X_train2, X_test2, _, _ = split(df)

    assert len(X_test1) == pytest.approx(len(df) * TEST_SIZE, abs=2)
    assert len(X_train1) + len(X_test1) == len(df)
    assert X_train1.equals(X_train2)
    assert X_test1.equals(X_test2)
    assert TARGET not in X_train1.columns


def test_candidates_contient_baseline_et_trois_modeles():
    cands = candidates()
    noms = list(cands.keys())
    assert noms[0] == "baseline"
    assert len(cands) >= 4


def test_evaluate_retourne_metriques_float():
    df = load_data()
    X_train, X_test, y_train, y_test = split(df)
    pipe = Pipeline(
        [
            ("preparation", build_preprocessing(X_train)),
            ("modele", candidates()["baseline"]),
        ]
    )
    pipe.fit(X_train, y_train)
    metrics = evaluate(pipe, X_test, y_test)
    assert MAIN_METRIC in metrics
    assert all(isinstance(v, float) for v in metrics.values())


def test_meilleur_modele_bat_baseline(tmp_path):
    table = main(models_dir=tmp_path)
    baseline_score = table.loc["baseline", MAIN_METRIC]
    autres_scores = table.drop(index="baseline")[MAIN_METRIC]
    if HIGHER_IS_BETTER[MAIN_METRIC]:
        assert autres_scores.max() > baseline_score
    else:
        assert autres_scores.min() < baseline_score


def test_main_sauvegarde_modele_et_contrat(tmp_path):
    main(models_dir=tmp_path)
    assert (tmp_path / "model.joblib").exists()
    info_path = tmp_path / "model_info.json"
    assert info_path.exists()
    info = json.loads(info_path.read_text(encoding="utf-8"))
    assert info["target"] == TARGET
    assert "features" in info and len(info["features"]) > 0


def test_load_data_fichier_absent_leve_erreur(tmp_path):
    with pytest.raises(FileNotFoundError):
        load_data(tmp_path / "inexistant.csv")