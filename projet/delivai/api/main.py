"""API de prédiction des retards de livraison et assistant RAG.

Lancement : uvicorn delivai.api.main:app --reload
"""
from contextlib import asynccontextmanager
from typing import Annotated, Literal

import httpx
from fastapi import APIRouter, Depends, FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware

from delivai import __version__
from delivai.api.schemas import (
    DocumentsOut,
    EstimationOut,
    HealthOut,
    PredictionOut,
    PredictionsOut,
    QuestionIn,
    QuestionOut,
    ReindexOut,
    SessionOut,
    ShipmentReading,
    StatutReelIn,
)
from delivai.api.security import Role, require_admin, role_pour_journal
from delivai.config import get_settings
from delivai.journal import (
    enregistrer_acces,
    enregistrer_prediction,
    enregistrer_statut_reel,
    lire_predictions,
)
from delivai.predict import Predictor
from delivai.monitoring import explain, historical, monitor
from delivai.rag.answer import TourConversation, llm_ollama, repondre
from delivai.rag.index import charger_index, construire_index, embed_ollama, lister_documents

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
        description="Estime si une commande Olist arrivera après la date promise, et répond aux questions sur les procédures.",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins_list,
        allow_methods=["GET", "POST"],
        allow_headers=["Content-Type", "X-API-Key"],
    )

    @app.middleware("http")
    async def journaliser_acces(request: Request, call_next):
        response = await call_next(request)
        role = role_pour_journal(request.headers.get("x-api-key"))
        if request.url.path == "/health" and role == "absent":
            role = "public"
        enregistrer_acces(
            get_settings().journal_dir,
            request.method,
            request.url.path,
            role,
            response.status_code,
        )
        return response

    @app.get("/health", response_model=HealthOut)
    def health() -> HealthOut:
        return HealthOut(
            status="ok",
            model_loaded=state.get("predictor") is not None,
            index_loaded=state.get("index") is not None,
        )

    router_v1 = APIRouter(prefix="/v1")

    @router_v1.post("/predict", response_model=PredictionOut)
    def predict(reading: ShipmentReading, role: Role) -> PredictionOut:
        predictor = state.get("predictor")
        if predictor is None:
            raise HTTPException(
                status_code=503,
                detail="Modèle non chargé. Lancez python -m delivai.train.",
            )
        commande = reading.model_dump()
        result = predictor.predict(commande)
        enregistrer_prediction(get_settings().journal_dir, role, commande, result)
        return PredictionOut(**result)

    @router_v1.post("/explain")
    def explanation(reading: ShipmentReading, _role: Role) -> dict:
        """Explique une commande sans ajouter d'estimation à l'historique."""
        predictor = state.get("predictor")
        if predictor is None:
            raise HTTPException(503, "Modèle absent.")
        try:
            return explain(predictor.model, reading.model_dump())
        except (OSError, ValueError) as exc:
            raise HTTPException(503, "Modèle ou référence SHAP indisponible.") from exc

    @router_v1.get("/monitoring")
    def monitoring(
        _admin: Annotated[str, Depends(require_admin)],
        source: Literal["journal", "olist"] = "journal",
        days: int = 30,
    ) -> dict:
        """Indicateurs du journal ou comparaison historique indépendante."""
        if days not in (0, 7, 30, 90):
            raise HTTPException(422, "Période attendue en jours : 0, 7, 30 ou 90.")
        try:
            if source == "olist":
                predictor = state.get("predictor")
                if predictor is None:
                    raise HTTPException(503, "Modèle absent.")
                return historical(predictor)
            return monitor(lire_predictions(get_settings().journal_dir), days)
        except (OSError, ValueError) as exc:
            raise HTTPException(503, "Données de surveillance indisponibles.") from exc

    @router_v1.get("/predictions", response_model=PredictionsOut)
    def predictions(_role: Role, alerte: bool | None = None) -> PredictionsOut:
        lignes = lire_predictions(get_settings().journal_dir, alerte)
        return PredictionsOut(estimations=lignes)

    @router_v1.post("/predictions/{prediction_id}/statut", response_model=EstimationOut)
    def statut_reel(prediction_id: str, body: StatutReelIn, role: Role) -> EstimationOut:
        dossier = get_settings().journal_dir
        lignes = lire_predictions(dossier)
        connue = next((ligne for ligne in lignes if ligne["id"] == prediction_id), None)
        if connue is None:
            raise HTTPException(status_code=404, detail="Estimation introuvable.")
        enregistrer_statut_reel(dossier, prediction_id, body.retard, role)
        connue["statut_reel"] = body.retard
        return EstimationOut(**connue)

    @router_v1.get("/session", response_model=SessionOut)
    def session(role: Role) -> SessionOut:
        return SessionOut(role=role)

    @router_v1.get("/documents", response_model=DocumentsOut)
    def documents(role: Role) -> DocumentsOut:
        return DocumentsOut(documents=lister_documents(get_settings().corpus_dir, role))

    @router_v1.post("/question", response_model=QuestionOut)
    def question(body: QuestionIn, role: Role) -> QuestionOut:
        idx = state.get("index")
        if idx is None:
            raise HTTPException(
                status_code=503,
                detail="L'assistant n'est pas prêt. Demandez à un responsable de préparer les documents.",
            )
        try:
            res = repondre(
                body.question,
                idx,
                embed_fn=embed_ollama,
                llm_fn=llm_ollama,
                role=role,
                historique=[
                    TourConversation(question=tour.question, reponse=tour.reponse)
                    for tour in body.historique
                ],
            )
        except httpx.HTTPError as exc:
            raise HTTPException(
                status_code=503,
                detail="L'assistant n'a pas pu chercher dans les documents. Réessayez dans un instant.",
            ) from exc
        return QuestionOut(
            reponse=res.reponse,
            sources=res.sources,
            citations=[citation.model_dump() for citation in res.citations],
        )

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
                detail="La mise à jour des documents a échoué. Réessayez dans un instant.",
            ) from exc
        state["index"] = charger_index(cur.index_dir)
        return ReindexOut(nb_morceaux=nb, phrases_retirees=retirees)

    app.include_router(router_v1)
    return app


app = create_app()
