import mlflow
import pandas as pd
from sklearn.linear_model import LogisticRegression

from delivai.tracking import file_md5, log_run


def test_file_md5_deterministe(tmp_path):
    f = tmp_path / "sample.csv"
    f.write_text("a,b\n1,2\n", encoding="utf-8")
    assert file_md5(f) == file_md5(f)
    assert len(file_md5(f)) == 32


def test_log_run_enregistre_data_md5_et_metriques(tmp_path):
    csv_file = tmp_path / "data.csv"
    csv_file.write_text("x,y\n1,0\n2,1\n", encoding="utf-8")

    X = pd.DataFrame({"x": [1.0, 2.0, 3.0, 4.0]})
    y = pd.Series([0, 0, 1, 1])
    clf = LogisticRegression().fit(X, y)

    db_uri = f"sqlite:///{(tmp_path / 'mlflow.db').as_posix()}"
    run_id = log_run(
        model=clf,
        params={"model": "logreg", "threshold": 0.5},
        metrics={"f1_macro": 0.75},
        data_path=csv_file,
        X_example=X.head(2),
        tracking_uri=db_uri,
    )
    assert run_id

    run = mlflow.get_run(run_id)
    assert run.data.params["data_md5"] == file_md5(csv_file)
    assert run.data.metrics["f1_macro"] == 0.75