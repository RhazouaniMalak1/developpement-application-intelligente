import json
import logging
import time
from collections import Counter
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Annotated

import httpx
from fastapi import APIRouter, Depends, FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware

from delivai import __version__
from delivai.api.schemas import (
    PredictionOut,
    QuestionIn,
    QuestionOut,
    ReindexOut,
    SessionOut,
    ShipmentReading,
)
from delivai.api.security import Role, require_admin
from delivai.config import get_settings
from delivai.predict import Predictor
from delivai.rag.answer import llm_ollama, repondre
from delivai.rag.index import charger_index, construire_index, embed_ollama

logger = logging.getLogger("delivai.api")
logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")


class StatsTracker:
    """Compteurs en mémoire pour /stats."""

    def __init__(self) -> None:
        self.reset()

    def reset(self) -> None:
        self.requests = 0
        self.errors = 0
        self.total_ms = 0.0
        self.by_status: Counter[str] = Counter()

    def record(self, status_code: int, ms: float) -> None:
        self.requests += 1
        if status_code >= 400:
            self.errors += 1
        self.total_ms += ms
        self.by_status[str(status_code)] += 1

    def snapshot(self) -> dict:
        mean_ms = round(self.total_ms / self.requests, 2) if self.requests else 0.0
        return {
            "requests": self.requests,
            "errors": self.errors,
            "mean_latency_ms": mean_ms,
            "by_status": dict(self.by_status),
        }


stats = StatsTracker()
state: dict[str, object] = {"predictor": None, "index": None}


def log_prediction(logs_dir: Path, reading: dict, result: dict) -> None:
    """Ajoute une prédiction dans logs/predictions.jsonl (sans données perso)."""
    logs_dir.mkdir(parents=True, exist_ok=True)
    record = {**reading, **result}
    with (logs_dir / "predictions.jsonl").open("a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    stats.reset()
    state["predictor"] = Predictor.load(settings.models_dir)
    state["index"] = charger_index(settings.index_dir)
    yield
    state["predictor"] = None
    state["index"] = None


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title="DelivAI API",
        version=__version__,
        description="API de prédiction de retard de livraison et assistant RAG",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins_list,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.middleware("http")
    async def log_requests(request: Request, call_next):
        start = time.perf_counter()
        response = await call_next(request)
        ms = (time.perf_counter() - start) * 1000
        stats.record(response.status_code, ms)
        logger.info(
            "%s %s %d %.1f ms",
            request.method,
            request.url.path,
            response.status_code,
            ms,
        )
        return response

    @app.get("/health")
    def health() -> dict:
        return {
            "status": "ok",
            "model_loaded": state.get("predictor") is not None,
            "index_loaded": state.get("index") is not None,
        }

    @app.get("/stats")
    def get_stats() -> dict:
        return stats.snapshot()

    router_v1 = APIRouter(prefix="/v1")

    @router_v1.get("/session", response_model=SessionOut)
    def session(role: Role) -> SessionOut:
        """Renvoie le rôle de la clé API (permet à l'UI d'adapter ses menus)."""
        return SessionOut(role=role, version=__version__)

    @router_v1.post("/predict", response_model=PredictionOut)
    def predict(reading: ShipmentReading, role: Role) -> PredictionOut:
        predictor = state.get("predictor")
        if predictor is None:
            raise HTTPException(
                status_code=503,
                detail="Modèle non chargé. Lancez python -m delivai.train.",
            )
        payload = reading.model_dump()
        result = predictor.predict(payload)
        log_prediction(get_settings().logs_dir, payload, result)
        return PredictionOut(**result)

    @router_v1.post("/question", response_model=QuestionOut)
    def question(body: QuestionIn, role: Role) -> QuestionOut:
        idx = state.get("index")
        if idx is None:
            raise HTTPException(
                status_code=503,
                detail="Index RAG absent. Lancez python -m delivai.rag.index.",
            )
        try:
            res = repondre(
                body.question,
                idx,
                embed_fn=embed_ollama,
                llm_fn=llm_ollama,
                role=role,
            )
        except httpx.HTTPError as exc:
            raise HTTPException(
                status_code=503,
                detail=f"Serveur Ollama indisponible : {exc}",
            ) from exc
        return QuestionOut(reponse=res.reponse, sources=res.sources)

    @router_v1.post("/reindex", response_model=ReindexOut)
    def reindex(admin: Annotated[str, Depends(require_admin)]) -> ReindexOut:
        cur = get_settings()
        try:
            nb, retirees = construire_index(
                corpus_dir=cur.corpus_dir,
                index_dir=cur.index_dir,
                embed_fn=embed_ollama,
            )
        except httpx.HTTPError as exc:
            raise HTTPException(
                status_code=503,
                detail=f"Serveur Ollama indisponible : {exc}",
            ) from exc
        state["index"] = charger_index(cur.index_dir)
        return ReindexOut(nb_morceaux=nb, phrases_retirees=retirees)

    app.include_router(router_v1)
    return app


app = create_app()