FROM python:3.11-slim

WORKDIR /app

COPY requirements-docker.txt .
RUN pip install --no-cache-dir -r requirements-docker.txt

COPY delivai ./delivai
COPY ui ./ui
COPY .streamlit ./.streamlit
COPY corpus ./corpus

ENV DELIVAI_MODELS_DIR=/app/models
ENV DELIVAI_INDEX_DIR=/app/index
ENV DELIVAI_LOGS_DIR=/app/logs
ENV DELIVAI_CORPUS_DIR=/app/corpus

EXPOSE 8000

CMD ["uvicorn", "delivai.api.main:app", "--host", "0.0.0.0", "--port", "8000"]