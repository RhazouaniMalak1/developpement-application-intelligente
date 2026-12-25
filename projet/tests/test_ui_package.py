import importlib.metadata
import os
import subprocess
import sys

import pandas as pd
import pytest
from fastapi.testclient import TestClient
from streamlit.testing.v1 import AppTest

import delivai.config as cfg
from delivai import __version__
from delivai.api import main as api_main
from delivai.client import APIError, DelivaiClient
from delivai.train import main as train_main

VALID_SHIPMENT = {
    "delai_promis_jours": 24,
    "etat_client": "SP",
    "etat_vendeur": "SP",
    "meme_etat": 1,
    "categorie": "housewares",
    "nb_articles": 1,
    "prix_total": 29.99,
    "frais_port": 8.72,
    "poids_g": 500,
    "type_paiement": "credit_card",
    "jour_semaine": "lundi",
}


def test_package_installe_et_version():
    assert importlib.metadata.version("delivai") == __version__


def test_cli_delivai_predict(tmp_path, monkeypatch):
    train_main(models_dir=tmp_path, model_name="logreg")
    monkeypatch.setenv("DELIVAI_MODELS_DIR", str(tmp_path))
    env = os.environ.copy()
    env["PYTHONIOENCODING"] = "utf-8"
    res = subprocess.run(
        [sys.executable, "-m", "delivai.cli", "--delai", "18", "--poids", "800"],
        capture_output=True,
        text=True,
        encoding="utf-8",
        env=env,
        check=True,
    )
    assert "Probabilité de retard :" in res.stdout


def test_client_predict_et_erreur_401(tmp_path, monkeypatch):
    train_main(models_dir=tmp_path, model_name="logreg")
    monkeypatch.setenv("DELIVAI_MODELS_DIR", str(tmp_path))
    monkeypatch.setenv("DELIVAI_API_KEY", "test-key")

    with TestClient(api_main.create_app()) as tc:
        client_ok = DelivaiClient(api_key="test-key", http=tc)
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
            "date_achat": ["2018-01-01", "2018-01-02", "2018-01-03", "2018-01-04"],
            "delai_promis_jours": [10, 20, 30, 15],
            "etat_client": ["SP", "RJ", "MG", "SP"],
            "etat_vendeur": ["SP", "SP", "MG", "PR"],
            "meme_etat": [1, 0, 1, 0],
            "categorie": ["housewares", "toys", "auto", "baby"],
            "nb_articles": [1, 2, 1, 1],
            "prix_total": [30, 80, 120, 45],
            "frais_port": [8, 15, 22, 12],
            "poids_g": [500, 1200, 800, 640],
            "type_paiement": ["credit_card", "boleto", "voucher", "debit_card"],
            "jour_semaine": ["lundi", "mardi", "mercredi", "jeudi"],
            "retard": [0, 1, 1, 0],
        }
    )
    df.to_csv(sample_csv, index=False)
    monkeypatch.setattr(cfg, "DATA_PATH", sample_csv)

    at = AppTest.from_file(cfg.ROOT / "ui" / "app.py").run(timeout=30)
    assert not at.exception
    assert at.metric[0].value == "4"
    assert at.tabs == []
    titres = [titre.value for titre in at.title]
    assert "Tableau de bord" in titres
    assert at.text_input[1].value == ""
    navigation = (cfg.ROOT / "ui" / "app.py").read_text(encoding="utf-8")
    for page in ("Tableau de bord", "Prédiction", "Assistant RAG", "Historique", "Documents"):
        assert page in navigation
    assert 'role == "admin"' in navigation
    assert "Administration" in navigation
    historique = (cfg.ROOT / "ui" / "app.py").read_text(encoding="utf-8")
    assert "if debut != fin:" in historique


def test_phrase_alerte_identique_dans_les_deux_ecrans():
    phrase = (
        "Alerte : la commande est à vérifier. "
        "Suivez la procédure « Que faire si la commande est à vérifier »."
    )
    racine = cfg.ROOT
    streamlit = (racine / "ui" / "app.py").read_text(encoding="utf-8")
    web = (racine / "web" / "index.html").read_text(encoding="utf-8")
    assert phrase in streamlit
    assert phrase in web
    assert "cle_locale" not in streamlit
