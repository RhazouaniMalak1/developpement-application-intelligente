from contextlib import asynccontextmanager
from typing import Annotated

import httpx
from fastapi import APIRouter, Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from delivai import __version__
from delivai.api.schemas import (
    PredictionOut,
    QuestionIn,
    QuestionOut,
    ReindexOut,
    ShipmentReading,
)
from delivai.api.security import Role, require_admin
from delivai.config import get_settings
from delivai.predict import Predictor
from delivai.rag.answer import llm_ollama, repondre
from delivai.rag.index import charger_index, construire_index, embed_ollama

state: dict[str, object] = {"predictor": None, "index": None}


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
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

    @app.get("/health")
    def health() -> dict:
        return {
            "status": "ok",
            "model_loaded": state.get("predictor") is not None,
            "index_loaded": state.get("index") is not None,
        }

    router_v1 = APIRouter(prefix="/v1")

    @router_v1.post("/predict", response_model=PredictionOut)
    def predict(reading: ShipmentReading, role: Role) -> PredictionOut:
        predictor = state.get("predictor")
        if predictor is None:
            raise HTTPException(
                status_code=503,
                detail="Modèle non chargé. Lancez python -m delivai.train.",
            )
        result = predictor.predict(reading.model_dump())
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