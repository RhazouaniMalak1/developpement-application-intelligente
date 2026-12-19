import json

import pandas as pd
from fastapi.testclient import TestClient

from delivai.api.main import create_app
from delivai.drift import detect_drift, mean_shift
from delivai.train import main as train_main

HEADERS = {"X-API-Key": "test-op-key"}
VALID_SHIPMENT = {
    "Warehouse_block": "D",
    "Mode_of_Shipment": "Flight",
    "Customer_care_calls": 3,
    "Customer_rating": 4,
    "Cost_of_the_Product": 200.0,
    "Prior_purchases": 3,
    "Product_importance": "medium",
    "Gender": "F",
    "Discount_offered": 15.0,
    "Weight_in_gms": 2500.0,
}


def test_stats_et_journal_predictions(tmp_path, monkeypatch):
    models_dir = tmp_path / "models"
    logs_dir = tmp_path / "logs"
    train_main(models_dir=models_dir)
    monkeypatch.setenv("DELIVAI_MODELS_DIR", str(models_dir))
    monkeypatch.setenv("DELIVAI_LOGS_DIR", str(logs_dir))
    monkeypatch.setenv("DELIVAI_API_KEY", "test-op-key")

    with TestClient(create_app()) as c:
        c.get("/health")
        c.post("/v1/predict", json=VALID_SHIPMENT, headers=HEADERS)
        c.post("/v1/predict", json=VALID_SHIPMENT)  # 401
        r = c.get("/stats")
        assert r.status_code == 200
        data = r.json()
        assert data["requests"] == 3
        assert data["errors"] == 1
        assert "mean_latency_ms" in data

    log_file = logs_dir / "predictions.jsonl"
    assert log_file.exists()
    lignes = log_file.read_text(encoding="utf-8").splitlines()
    assert len(lignes) == 1
    assert "late_probability" in json.loads(lignes[0])


def test_mean_shift_et_detect_drift(tmp_path):
    ref = pd.Series([10.0, 12.0, 14.0, 10.0, 12.0, 14.0])
    cur_ok = pd.Series([11.0, 12.0, 13.0])
    cur_drift = pd.Series([50.0, 52.0, 54.0])
    assert mean_shift(ref, cur_ok) < 0.5
    assert mean_shift(ref, cur_drift) > 0.5

    ref_df = pd.DataFrame({"Discount_offered": [10.0, 12.0, 14.0] * 10})
    logs_path = tmp_path / "predictions.jsonl"
    logs_path.write_text(
        "\n".join(json.dumps({"Discount_offered": 60.0}) for _ in range(30)),
        encoding="utf-8",
    )
    drifted, shifts = detect_drift(ref_df, logs_path, threshold=0.5, min_samples=30)
    assert drifted is True
    assert shifts["Discount_offered"] > 0.5