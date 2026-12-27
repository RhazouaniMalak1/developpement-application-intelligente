"""Teste l'image construite avec le modèle et l'index montés en lecture seule."""

import os
import secrets
import subprocess
import sys
import time
from pathlib import Path

import httpx


def check():
    key = secrets.token_hex(24)
    env = dict(os.environ, DELIVAI_API_KEY=key)
    container = subprocess.check_output(
        [
            "docker",
            "run",
            "--rm",
            "-d",
            "-p",
            "127.0.0.1::8000",
            "-e",
            "DELIVAI_API_KEY",
            "-v",
            f"{Path('models').resolve()}:/app/models:ro",
            "-v",
            f"{Path('index').resolve()}:/app/index:ro",
            sys.argv[1],
        ],
        env=env,
        text=True,
    ).strip()
    try:
        port = (
            subprocess.check_output(
                ["docker", "port", container, "8000/tcp"], text=True
            )
            .strip()
            .split(":")[-1]
        )
        with httpx.Client(
            base_url=f"http://127.0.0.1:{port}", trust_env=False
        ) as client:
            for _ in range(60):
                try:
                    health = client.get("/health").raise_for_status().json()
                    break
                except httpx.TransportError:
                    time.sleep(1)
            else:
                raise RuntimeError("API indisponible")
            if not (health["model_loaded"] and health["index_loaded"]):
                raise RuntimeError(health)
            shipment = dict(
                delai_promis_jours=24,
                etat_client="SP",
                etat_vendeur="SP",
                meme_etat=1,
                categorie="housewares",
                nb_articles=1,
                prix_total=29.99,
                frais_port=8.72,
                poids_g=500,
                type_paiement="credit_card",
                jour_semaine="lundi",
            )
            if client.post("/v1/predict", json=shipment).status_code != 401:
                raise RuntimeError("Accès anonyme inattendu")
            result = (
                client.post("/v1/predict", json=shipment, headers={"X-API-Key": key})
                .raise_for_status()
                .json()
            )
            if not 0 <= result["late_probability"] <= 1 or not isinstance(
                result["is_late"], bool
            ):
                raise RuntimeError("Prédiction invalide")
            print(health, result)
    finally:
        subprocess.run(["docker", "stop", container], check=True)


if __name__ == "__main__":
    check()
