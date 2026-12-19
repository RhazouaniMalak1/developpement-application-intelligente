import importlib.metadata
import subprocess
import sys

import numpy as np
import pandas as pd
import pytest
from fastapi.testclient import TestClient
from streamlit.testing.v1 import AppTest

import delivai.config as cfg
from delivai import __version__
from delivai.api import main as api_main
from delivai.client import APIError, DelivaiClient
from delivai.rag.index import construire_index
from delivai.train import main as train_main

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


def test_package_installe_et_version():
    assert importlib.metadata.version("delivai") == __version__


def test_cli_delivai_predict(tmp_path, monkeypatch):
    train_main(models_dir=tmp_path)
    monkeypatch.setenv("DELIVAI_MODELS_DIR", str(tmp_path))
    res = subprocess.run(
        [sys.executable, "-m", "delivai.cli", "--discount", "25", "--weight", "3000"],
        capture_output=True,
        text=True,
        check=True,
    )
    assert "Probabilité de retard :" in res.stdout


def test_client_predict_et_erreur_401(tmp_path, monkeypatch):
    train_main(models_dir=tmp_path)
    monkeypatch.setenv("DELIVAI_MODELS_DIR", str(tmp_path))
    monkeypatch.setenv("DELIVAI_API_KEY", "test-op-key")
    corpus = tmp_path / "corpus"
    corpus.mkdir()
    (corpus / "doc.md").write_text("Flight 24h.", encoding="utf-8")
    idx_dir = tmp_path / "index"
    construire_index(
        corpus, idx_dir, embed_fn=lambda t: np.ones((len(t), 2), dtype=np.float32)
    )
    monkeypatch.setenv("DELIVAI_INDEX_DIR", str(idx_dir))

    with TestClient(api_main.create_app()) as tc:
        client_ok = DelivaiClient(api_key="test-op-key", http=tc)
        out = client_ok.predict(VALID_SHIPMENT)
        assert "late_probability" in out

        client_ko = DelivaiClient(api_key="fausse", http=tc)
        with pytest.raises(APIError) as exc:
            client_ko.predict(VALID_SHIPMENT)
        assert exc.value.status_code == 401


def test_ui_streamlit_onglet_donnees(tmp_path, monkeypatch):
    sample_csv = tmp_path / "livraisons.csv"
    df = pd.DataFrame(
        {
            "ID": [1, 2, 3, 4],
            "Warehouse_block": ["A", "B", "D", "F"],
            "Mode_of_Shipment": ["Flight", "Road", "Ship", "Flight"],
            "Customer_care_calls": [2, 3, 4, 5],
            "Customer_rating": [4, 3, 5, 2],
            "Cost_of_the_Product": [100, 150, 200, 250],
            "Prior_purchases": [2, 3, 4, 5],
            "Product_importance": ["low", "medium", "high", "low"],
            "Gender": ["F", "M", "F", "M"],
            "Discount_offered": [5, 15, 25, 35],
            "Weight_in_gms": [1200, 2200, 3200, 4200],
            "Reached.on.Time_Y.N": [0, 1, 1, 0],
        }
    )
    df.to_csv(sample_csv, index=False)
    monkeypatch.setattr(cfg, "DATA_PATH", sample_csv)

    at = AppTest.from_file(cfg.ROOT / "ui" / "app.py").run(timeout=30)
    assert not at.exception
    assert at.metric[0].value == "4"