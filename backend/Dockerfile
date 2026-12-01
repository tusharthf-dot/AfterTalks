# Backend service: FastAPI + the hand-rolled RAG pipeline.
#
# sentence-transformers pulls in torch, which wants libgomp1 at runtime;
# psycopg2-binary wants libpq5. Both are small and worth installing explicitly
# rather than relying on what happens to be present in the base image.
FROM python:3.12-slim

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    libgomp1 \
    libpq5 \
    curl \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 8000

# The embedding model cache and the sentence-transformers cache both live
# under /app/.cache, which docker-compose mounts as a named volume so a
# container restart doesn't re-download the model or re-embed the corpus.
ENV SENTENCE_TRANSFORMERS_HOME=/app/.cache/sentence-transformers

# start_period is generous because first boot may run corpus ingestion
# (embedding ~1,300 chunks on CPU) before /health can report ready.
HEALTHCHECK --interval=10s --timeout=5s --start-period=180s --retries=6 \
    CMD curl -f http://localhost:8000/health || exit 1

CMD ["uvicorn", "app.api:app", "--host", "0.0.0.0", "--port", "8000"]
