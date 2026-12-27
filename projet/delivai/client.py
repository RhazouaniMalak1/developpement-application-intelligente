"""Client Python de l'API : prédiction et question à l'assistant."""
import httpx


class APIError(Exception):
    """L'API a répondu, mais pas 200 : on garde le code et le message."""

    def __init__(self, status_code: int, detail: str) -> None:
        self.status_code = status_code
        self.detail = detail
        super().__init__(f"Erreur {status_code} : {detail}")


class DelivaiClient:
    """Client HTTP pour appeler l'API DelivAI."""

    def __init__(
        self,
        base_url: str = "http://127.0.0.1:8000",
        api_key: str = "",
        http: httpx.Client | None = None,
    ) -> None:
        self.api_key = api_key
        self.http = http or httpx.Client(
            base_url=base_url.rstrip("/"),
            timeout=120.0,
        )

    def _headers(self) -> dict[str, str]:
        return {"X-API-Key": self.api_key} if self.api_key else {}

    def _lire(self, resp: httpx.Response) -> dict:
        if resp.status_code != 200:
            try:
                detail = resp.json().get("detail", resp.text)
            except Exception:
                detail = resp.text
            raise APIError(resp.status_code, str(detail))
        return resp.json()

    def _post(self, path: str, payload: dict | None = None) -> dict:
        resp = self.http.post(path, json=payload, headers=self._headers())
        return self._lire(resp)

    def predict(self, shipment: dict) -> dict:
        return self._post("/v1/predict", shipment)

    def explain(self, shipment: dict) -> dict:
        return self._post("/v1/explain", shipment)

    def monitoring(self, source: str = "journal", days: int = 30) -> dict:
        return self._lire(self.http.get(
            "/v1/monitoring", params={"source": source, "days": days}, headers=self._headers()
        ))

    def ask(self, question: str, historique: list[dict] | None = None) -> dict:
        payload = {"question": question, "historique": historique or []}
        return self._post("/v1/question", payload)

    def predictions(self, alerte: bool | None = None) -> list[dict]:
        params = {} if alerte is None else {"alerte": str(alerte).lower()}
        resp = self.http.get("/v1/predictions", params=params, headers=self._headers())
        return self._lire(resp)["estimations"]

    def enregistrer_statut(self, prediction_id: str, retard: int) -> dict:
        return self._post(f"/v1/predictions/{prediction_id}/statut", {"retard": retard})

    def session(self) -> dict:
        resp = self.http.get("/v1/session", headers=self._headers())
        return self._lire(resp)

    def documents(self) -> list[dict]:
        resp = self.http.get("/v1/documents", headers=self._headers())
        return self._lire(resp)["documents"]

    def reindex(self) -> dict:
        return self._post("/v1/reindex")
