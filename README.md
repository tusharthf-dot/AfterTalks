# AfterTalks

A communication-reflection platform: replay a real conversation, get advice
grounded in retrieved communication literature, and track how you communicate
over time. The retrieval pipeline (chunking, embedding, vector search, prompt
assembly) is hand-built rather than wrapped in LangChain/LangGraph — every
stage is explicit and independently testable.

**Stack:** Python/FastAPI backend · React (Vite) frontend · PostgreSQL for
session persistence · ChromaDB for vector search · Docker Compose to run it
all together.

---

## Architecture

```mermaid
flowchart LR
    subgraph Ingestion [Offline, one-time]
        A[Corpus .txt files] --> B[Sentence-aware chunking]
        B --> C[Embed chunks<br/>all-MiniLM-L6-v2]
        C --> D[(ChromaDB)]
    end

    subgraph Serving [Per request]
        U[React frontend] -->|POST /score, /advice| API[FastAPI backend]
        API --> E[Embed query]
        E --> D
        D --> F[Retrieved context]
        F --> G[LLM: Groq]
        API -->|persist session| PG[(PostgreSQL)]
        API --> U
    end
```

Ingestion and serving are deliberately separate. Ingestion is the slow,
one-time step — chunk the corpus, embed every chunk, push it into Chroma.
Serving just connects to the already-populated store and embeds the query,
so API startup is fast regardless of corpus size. The API also runs
ingestion automatically on first boot if it finds an empty collection, so
`docker compose up` works from a clean slate without a separate manual step.

## Project structure

```
.
├── backend/
│   ├── coach/
│   │   ├── config.py           # all tunables: chunking, DB, Chroma, LLM
│   │   ├── llm.py              # Groq wrapper
│   │   ├── db/                 # SQLAlchemy models, session mgmt, repository
│   │   ├── rag/                # chunking, embeddings, Chroma store, retriever
│   │   └── coaching/           # clarity, dimension scoring, questions, advice, trend
│   ├── app/
│   │   ├── api.py              # FastAPI service (CORS, lifespan, endpoints)
│   │   └── cli.py              # interactive terminal loop
│   ├── scripts/ingest.py       # manual corpus ingestion entrypoint
│   ├── eval/                   # hand-labeled retrieval eval (hit_rate@k, MRR@k)
│   ├── tests/                  # pytest — SQLite for DB tests, live Chroma (skippable) for store tests
│   ├── data/books/             # the corpus
│   └── Dockerfile
├── frontend/
│   ├── src/
│   │   ├── App.jsx             # session flow: entry -> scored -> advised
│   │   ├── api.js              # fetch wrapper
│   │   └── components/         # ScoreBoard, AnnotationCard, SessionHistory, ...
│   └── Dockerfile              # multi-stage: vite build -> nginx
└── docker-compose.yml          # postgres + chroma + backend + frontend
```

---

## Run it: Docker Compose (recommended)

```bash
cp .env.example .env              # paste your Groq API key into .env
docker compose up --build
```

- Frontend: http://localhost:3000
- Backend docs: http://localhost:8080/docs
- Chroma (debug): http://localhost:8001
- Postgres: localhost:5432 (`coach` / `coach_dev_password` / `coach_db`)

First boot is slower than later ones — the backend embeds the ~1,300-chunk
corpus into Chroma if the collection is empty. Restarts reconnect to the
already-populated `chroma_data` and `postgres_data` volumes and start fast.

## Run it: local development (no Docker)

You'll need Postgres and a Chroma server running locally (`chroma run --path
./chroma_data`), then:

```bash
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env              # fill in GROQ_API_KEY; adjust DATABASE_URL/CHROMA_HOST if needed

python -m scripts.ingest           # one-time: embed the corpus into Chroma
uvicorn app.api:app --reload       # or: python -m app.cli
```

```bash
cd frontend
npm install
cp .env.example .env
npm run dev                        # http://localhost:5173
```

## Evaluate retrieval

```bash
cd backend
python -m eval.evaluate_retrieval --top-k 4
```

Reports **hit_rate@k** and **MRR@k** against a hand-labeled query set, each
tied to a distinctive marker phrase rather than a fixed chunk index so labels
survive chunking-parameter changes.

## Test

```bash
cd backend && pytest
```

36 tests. Repository tests run against an isolated in-memory SQLite database
(same SQLAlchemy code path Postgres uses). Chroma-store tests are true
integration tests against a live server and **skip automatically** (not fail)
if none is reachable — set `CHROMA_TEST_HOST` / `CHROMA_TEST_PORT` to point
them at one.

---

## What's been verified, and how

This was built against real, running infrastructure, not written blind:

- **Postgres**: the repository layer (models, session management, CRUD,
  the JSON `trend` column) was tested against an actual PostgreSQL instance,
  not just the SQLite test double.
- **ChromaDB**: `ChromaVectorStore` was validated against a live Chroma
  server — first with synthetic orthonormal vectors (to check exact ranking
  math), then by running the *real* ingestion pipeline (chunking → embedding
  call → upsert) over the full ~1,300-chunk corpus and confirming retrieval
  came back correctly.
- **Frontend**: `npm run build` compiles cleanly with no errors.
- **Docker**: the Dockerfiles and `docker-compose.yml` were written carefully
  against verified official images (`postgres:16-alpine`, `chromadb/chroma`,
  `nginx:1.27-alpine`, `node:20-slim`) and correct env-var wiring, but
  **`docker compose up` itself has not been run** — no Docker daemon was
  available in the environment this was built in. If something doesn't come
  up cleanly on your machine, the first places to check are the healthcheck
  ordering in `docker-compose.yml` and the `DATABASE_URL`/`CHROMA_HOST`
  env vars the backend receives.
- **Retrieval quality numbers**: the actual sentence-transformers model
  (`all-MiniLM-L6-v2`) downloads from Hugging Face, which the build
  environment couldn't reach. The full pipeline was proven correct at real
  scale using a deterministic stand-in embedding (bag-of-words feature
  hashing) — that validates the *plumbing*, not retrieval *quality*. Run
  `python -m eval.evaluate_retrieval` yourself once the real model is in use
  to get meaningful hit_rate/MRR numbers.

---

## Design decisions & trade-offs

**Ingestion split from serving.** The earlier prototype embedded the whole
corpus at every process start. Now ingestion is an explicit, idempotent,
offline step (`scripts/ingest.py` or automatic-if-empty on API startup);
serving only ever connects and embeds the query. This mirrors how production
RAG systems are actually structured — offline batch pipeline, fast online
path — and removes any per-request or per-restart embedding cost.

**Chroma as a store, not an embedder.** Chroma has a built-in embedding
function option; this project doesn't use it. Embeddings are computed by our
own `Embedder` (sentence-transformers) and passed to Chroma as vectors, so
the embedding model stays an explicit, swappable choice rather than something
implicit in the database — and the same `VectorStore` interface (`search(query_vector,
top_k)`) is satisfied by both the in-memory index used in fast unit tests
and the live Chroma store used in production, without either side knowing
which one it's talking to.

**Postgres over a flat file.** Sessions are now real rows with typed columns,
not a JSON blob rewritten in full on every save. The `trend` field stays a
JSON column deliberately — its shape (per-dimension deltas, some nullable) is
exactly what a JSON column is for; everything queried or filtered on is a
first-class column.

**Server-side session assembly.** `/advice` recomputes clarity, dimension
scores, and questions itself rather than trusting the client to send back
values it already received from `/score` — the persisted session is always
internally consistent.

## Known limitations & next steps

- **No reranking** — retrieval is single-stage cosine top-k against Chroma. A
  cross-encoder reranker over the top-N candidates would likely improve
  precision.
- **No answer-quality eval** — the harness measures retrieval, not whether
  the generated advice is actually grounded in what was retrieved
  (faithfulness/groundedness scoring is the natural next addition).
- **Corpus imbalance** — the public-speaking book contributes far more chunks
  than the interpersonal-principles file, so it can dominate retrieval unless
  a query is clearly interpersonal. Per-source retrieval quotas would help.
- **No auth** — sessions aren't scoped to a user account; anyone hitting the
  API sees the same session log. Fine for a single-user demo, not for
  multi-tenant use.
- **Alembic isn't wired up** — schema changes currently rely on
  `Base.metadata.create_all`, which creates missing tables but doesn't
  migrate existing ones. Real migrations (Alembic) would be the next
  addition if the schema needs to evolve after data exists.
