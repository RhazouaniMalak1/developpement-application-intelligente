from delivai.config import ROOT


def test_dockerfile_et_dockerignore_conformes():
    df = (ROOT / "Dockerfile").read_text(encoding="utf-8")
    assert "FROM python:3.11-slim" in df
    assert "requirements-docker.txt" in df
    assert "--host" in df and "0.0.0.0" in df

    di = (ROOT / ".dockerignore").read_text(encoding="utf-8")
    for attendu in [".env", ".venv/", "models/", "data/", "mlflow.db"]:
        assert attendu in di


def test_compose_contient_api_et_ui():
    comp = (ROOT / "compose.yaml").read_text(encoding="utf-8")
    assert "api:" in comp
    assert "ui:" in comp
    assert "http://api:8000" in comp
    assert "./models:/app/models:ro" in comp


def test_ci_workflow_a_la_racine():
    ci_path = ROOT.parent / ".github" / "workflows" / "ci.yml"
    assert ci_path.exists(), "ci.yml doit être dans .github/workflows à la racine"
    ci = ci_path.read_text(encoding="utf-8")
    assert "working-directory: projet" in ci
    assert "ruff check" in ci
    assert "pytest" in ci
    assert "docker build" in ci