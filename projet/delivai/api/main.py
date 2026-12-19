from contextlib import asynccontextmanager

from fastapi import APIRouter, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from delivai import __version__
from delivai.api.schemas import PredictionOut, ShipmentReading
from delivai.api.security import Role
from delivai.config import get_settings
from delivai.predict import Predictor

state: dict[str, Predictor | None] = {"predictor": None}


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    state["predictor"] = Predictor.load(settings.models_dir)
    yield
    state["predictor"] = None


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

    app.include_router(router_v1)
    return app


app = create_app()