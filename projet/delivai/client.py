import httpx


class APIError(Exception):
    """Erreur renvoyée par l'API DelivAI (code != 200)."""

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
        timeout: float = 120.0,
    ) -> None:
        self.api_key = api_key
        self.http = http or httpx.Client(
            base_url=base_url.rstrip("/"),
            timeout=timeout,
        )

    def _headers(self) -> dict[str, str]:
        return {"X-API-Key": self.api_key} if self.api_key else {}

    @staticmethod
    def _check(resp: httpx.Response) -> dict:
        if resp.status_code != 200:
            try:
                detail = resp.json().get("detail", resp.text)
            except Exception:
                detail = resp.text
            raise APIError(resp.status_code, str(detail))
        return resp.json()

    def _post(self, path: str, payload: dict) -> dict:
        resp = self.http.post(path, json=payload, headers=self._headers())
        return self._check(resp)

    def _get(self, path: str) -> dict:
        resp = self.http.get(path, headers=self._headers())
        return self._check(resp)

    def predict(self, shipment: dict) -> dict:
        return self._post("/v1/predict", shipment)

    def ask(self, question: str) -> dict:
        return self._post("/v1/question", {"question": question})

    def session(self) -> dict:
        """Rôle associé à la clé API ('admin' ou 'operateur')."""
        return self._get("/v1/session")

    def reindex(self) -> dict:
        """Reconstruit l'index RAG (réservé à l'administrateur)."""
        return self._post("/v1/reindex", {})

    def health(self) -> dict:
        return self._get("/health")

    def stats(self) -> dict:
        return self._get("/stats")
