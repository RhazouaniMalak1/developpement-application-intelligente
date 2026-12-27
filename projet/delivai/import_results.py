"""Import local et répétable des résultats enregistrés aux étapes 6.1 à 6.4."""

import csv
import hashlib
import json

import mlflow

from delivai.config import ROOT


def folds(values):
    if len(values) != 3:
        raise ValueError("Trois fenêtres attendues")
    return {f"f1_fold_{i}": float(v) for i, v in enumerate(values, 1)}


def records(base):
    def read(file):
        return json.loads((base / file).read_text(encoding="utf-8"))

    def table(file):
        with (base / file).open(encoding="utf-8", newline="") as stream:
            yield from csv.DictReader(stream)

    for group, values in read("validation_features.json").items():
        yield (
            "61-features",
            group,
            dict(model="logreg", features=group, threshold=values.pop("threshold")),
            values,
        )
    for stage, file in [
        ("62-boost", "validation_boost.csv"),
        ("63-imbalance", "validation_imbalance.csv"),
    ]:
        for row in table(file):
            scores = {
                k: float(row.pop(k))
                for k in ("f1", "precision", "recall", "average_precision")
            }
            name = " · ".join(
                row[k] for k in ("model", "features", "sampling", "weight") if k in row
            )
            yield stage, name, row, scores
    for model in ("logreg", "lightgbm"):
        for row in table(f"optuna/{model}.csv"):
            if row["state"] != "COMPLETE":
                continue
            params = {k[7:]: v for k, v in row.items() if k.startswith("params_")}
            params.update(
                model=model, threshold=row["user_attrs_threshold"], trial=row["number"]
            )
            yield (
                "64-optuna",
                model + " #" + row["number"],
                params,
                dict(
                    mean_f1=float(row["value"]),
                    **folds(json.loads(row["user_attrs_fold_f1"])),
                ),
            )
    for row in read("optuna/results.json"):
        model = row.pop("model")
        params = row.pop("params")
        params.update(model=model, threshold=row.pop("threshold"))
        label = {"balanced": "balanced", 6: "weight 6"}.get(params["weight"], "Optuna")
        row.update(folds(row.pop("fold_f1")))
        yield "64-validation", model + " · " + label, params, row


def publish(rows, uri):
    mlflow.set_tracking_uri(uri)
    client = mlflow.MlflowClient()
    stages = {}
    added = 0
    for stage, name, params, scores in rows:
        if stage not in stages:
            experiment = mlflow.set_experiment("delivai-" + stage)
            eid = experiment.experiment_id
            previous = client.search_runs(
                [eid], "attributes.status = 'FINISHED'", max_results=1000
            )
            stages[stage] = (eid, {r.data.tags.get("result_id") for r in previous})
        eid, seen = stages[stage]
        key = hashlib.sha256(
            json.dumps(
                [stage, name, params, scores], sort_keys=True, allow_nan=False
            ).encode()
        ).hexdigest()
        if key in seen:
            continue
        with mlflow.start_run(
            experiment_id=eid,
            run_name=name,
            tags={"result_id": key, "source": "imported_metrics"},
        ):
            mlflow.log_params(params, synchronous=True)
            mlflow.log_metrics(scores, synchronous=True)
        seen.add(key)
        added += 1
    print({stage: eid for stage, (eid, _) in stages.items()}, added)
    return added


if __name__ == "__main__":
    publish(
        list(records(ROOT / "build")), f"sqlite:///{(ROOT / 'mlflow.db').as_posix()}"
    )
