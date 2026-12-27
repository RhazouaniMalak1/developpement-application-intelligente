"""Parcours Edge dans un conteneur éphémère avec clés et journaux isolés."""

import os
import secrets
import subprocess
import time
from pathlib import Path

import httpx
import pytest


def docker(*args, **opts):
    return subprocess.check_output(["docker", *args], text=True, **opts).strip()


@pytest.fixture
def isolated():
    if os.getenv("DELIVAI_E2E") != "1":
        pytest.skip("Docker, Ollama et Edge requis")
    keys = {k: secrets.token_hex(20) for k in ("DELIVAI_API_KEY", "DELIVAI_ADMIN_KEY")}
    cid = docker(
        "run",
        "--rm",
        "-d",
        "-p",
        "127.0.0.1::8000",
        "-p",
        "127.0.0.1::8501",
        "-v",
        f"{Path('models').resolve()}:/app/models:ro",
        "-v",
        f"{Path('data').resolve()}:/app/data:ro",
        "-e",
        "DELIVAI_API_KEY",
        "-e",
        "DELIVAI_ADMIN_KEY",
        "-e",
        "DELIVAI_LLM_URL=http://host.docker.internal:11434",
        "delivai:e2e",
        env={**os.environ, **keys},
    )
    try:
        docker(
            "exec",
            "-d",
            cid,
            "python",
            "-m",
            "streamlit",
            "run",
            "ui/app.py",
            "--server.address=0.0.0.0",
            "--server.headless=true",
        )

        def url(port):
            return (
                "http://127.0.0.1:" + docker("port", cid, f"{port}/tcp").split(":")[-1]
            )

        api, ui = url(8000), url(8501)
        for _ in range(60):
            try:
                if (
                    httpx.get(api + "/health").json()["model_loaded"]
                    and httpx.get(ui + "/_stcore/health").is_success
                ):
                    break
            except httpx.TransportError:
                pass
            time.sleep(1)
        else:
            pytest.fail("Démarrage impossible")
        yield ui, api, keys
    finally:
        docker("stop", cid)


def test_parcours(isolated):
    from playwright.sync_api import sync_playwright

    ui, api, keys = isolated
    with sync_playwright() as driver:
        browser = driver.chromium.launch(channel="msedge", headless=True)
        page = browser.new_page(viewport={"width": 1400, "height": 950})
        page.set_default_timeout(20000)
        page.goto(ui)

        def see(text, timeout=20000):
            page.get_by_text(text, exact=False).first.wait_for(timeout=timeout)

        def login(key, role):
            field = page.locator("input[type=password]")
            field.fill(key)
            field.press("Enter")
            see(role)

        def nav(label, title=None):
            page.get_by_role("link", name=label).first.click()
            page.get_by_role("heading", name=title or label, exact=True).first.wait_for()

        def click(label):
            page.get_by_role("button", name=label).click()

        def ask(text):
            field = page.locator("textarea")
            field.fill(text)
            field.press("Enter")

        see("96 470")
        login("invalid", "Clé non reconnue")
        login(keys["DELIVAI_API_KEY"], "Rôle : opérateur")
        assert not page.get_by_role("link", name="Administration").count()
        nav("Prédiction")
        click("Analyser la commande")
        see("Pas d'alerte")
        see("Détail des contributions", 60000)
        nav("Historique")
        see("Statut réel : Non disponible")
        click("Marquer livré à temps")
        see("Statut réel : Livré à temps")
        click("Marquer livré en retard")
        see("Statut réel : Livré en retard")
        headers = {"X-API-Key": keys["DELIVAI_API_KEY"]}
        rows = httpx.get(api + "/v1/predictions", headers=headers).json()["estimations"]
        assert len(rows) == 1 and rows[0]["statut_reel"] == 1
        print("Prédiction et historique OK", flush=True)
        nav("Documents")
        see("Accessible à l'équipe")
        login(keys["DELIVAI_ADMIN_KEY"], "Rôle : responsable")
        nav("Surveillance", "Surveillance du modèle")
        see("Alertes de dérive suspendues")
        page.get_by_text("Test historique Olist", exact=True).first.click()
        see("Variables à examiner", 60000)
        see("11,08%")
        nav("Administration")
        click("Mettre à jour les documents")
        see("Documents mis à jour", 130000)
        print("Index OK", flush=True)
        nav("Assistant RAG")
        question = "Quand le responsable peut-il arrêter le contrat ?"
        ask(question)
        see("Documents utilisés", 130000)
        see("10 commandes")
        page.get_by_text("Documents utilisés").first.click()
        see("Contrats et pénalités")
        login(keys["DELIVAI_API_KEY"], "Rôle : opérateur")
        page.get_by_text(question, exact=True).wait_for(state="hidden")
        assert not page.get_by_text("Documents utilisés").count()
        ask("Quel est le montant de la pénalité en cas de retard ?")
        see("Cette information est réservée au responsable")
        browser.close()
