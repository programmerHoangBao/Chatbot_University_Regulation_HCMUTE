# Backend setup

The backend starts a minimal FastAPI application and requires Python 3.11 or newer. Application startup validates settings locally. Database connections and embedding requests belong to the operations that use them.

From the repository root in PowerShell, run

```powershell
py -3 -m venv backend/.venv
Set-Location backend
./.venv/Scripts/python.exe -m pip install -e ".[test]"
./.venv/Scripts/python.exe -m pytest
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
```

Set the database URL, model IDs, and providers in `.env` as described below. Start the API from `backend` with

```powershell
./.venv/Scripts/python.exe -m uvicorn hcmute_backend.main:app --env-file .env --reload
```

Open [the health endpoint](http://127.0.0.1:8000/api/v1/health) to confirm the API responds with `{"status":"ok"}`. Interactive API documentation is available at [the FastAPI docs](http://127.0.0.1:8000/docs). Stop the development server with `Ctrl+C`.

On macOS or Linux, create the environment with `python3 -m venv backend/.venv`, enter `backend`, and use `./.venv/bin/python` for the Python commands. Use `cp -n .env.example .env` to create the local configuration.

The health response indicates that the application process is responding. Database connectivity and model availability are not checked by this initial endpoint.

## Run backend tests

After installing `.[test]`, run `python -m pytest` from `backend` with the virtual environment active. Use `python -m pytest -m smoke` for the offline smoke checks. They require no `.env`, database, API key or running server.

Tests can request the function-scoped fixtures in [conftest.py](tests/conftest.py). `test_settings` supplies synthetic settings, `service_examples` reads a fresh copy of the [shared contracts](examples/service_contracts.json), and `mock_models` returns SDK-shaped embedding, rewrite and answer responses. Inject the mock in place of the client's `models` interface. The three-value vector is synthetic and does not specify a storage dimension.

## Application settings

FastAPI validates the environment at startup and stores the resulting settings on `app.state.settings`. Use [`.env.example`](.env.example) as a template. Uvicorn reads the local file with `--env-file .env`. Process variables take precedence for the same variable name. For deployments that supply the environment directly, omit `--env-file .env`. Restart the process after changes.

| Required variable | Value |
| --- | --- |
| `HCMUTE_DATABASE_URL` | PostgreSQL URL with a host and database name. Use `postgresql+psycopg://` for SQLAlchemy with psycopg 3 or `postgresql://` for a PostgreSQL DSN. Percent-encode special characters in credentials. |

| Stage | Required model ID | Required provider | Optional API key |
| --- | --- | --- | --- |
| Document indexing and query retrieval | `EMBEDDING_MODEL` | `EMBEDDING_PROVIDER` | `API_KEY_EMBEDDING` |
| Rewriting follow-up questions | `REWRITING_MODEL` | `REWRITING_PROVIDER` | `API_KEY_REWRITING` |
| Generating answers | `GENERATION_MODEL` | `GENERATION_PROVIDER` | `API_KEY_GENERATION` |

Supply nonblank model IDs and provider names without spaces. For offline startup, use `LOCAL` for the providers and placeholder model IDs. Leave the API keys blank. Store any credentials in the deployment environment or the ignored `.env` file. Startup validates the format locally.

When migrating an existing environment, rename `EMBEDDING_TYPE`, `REWRITING_TYPE`, and `GENERATION_TYPE` to the corresponding `*_PROVIDER` names. Startup reads each old name only when its replacement is absent. If you still use `HCMUTE_EMBEDDING_MODEL_ID`, `HCMUTE_REWRITING_MODEL_ID`, or `HCMUTE_GENERATION_MODEL_ID`, replace them with the corresponding model names in the table and supply a provider for each stage.

| Optional variable | Default | Constraint |
| --- | ---: | --- |
| `HCMUTE_CHUNK_SIZE_TOKENS` | 512 | Positive integer |
| `HCMUTE_CHUNK_OVERLAP_TOKENS` | 64 | Integer from zero to one less than the chunk size |
| `HCMUTE_TOP_K` | 5 | Positive integer |
| `HCMUTE_DATABASE_CONNECT_TIMEOUT_SECONDS` | 5 | Positive integer |
| `HCMUTE_MODEL_TIMEOUT_SECONDS` | 30 | Positive finite number |
| `HCMUTE_CASUAL_SESSION_QUOTA_TOKENS` | 10,000 | Positive integer per session |
| `HCMUTE_REGISTERED_SESSION_QUOTA_TOKENS` | 50,000 | Positive integer per session |

Missing required values, invalid values and unknown `HCMUTE_` keys stop startup. Correct the named variables and restart. The session defaults follow FR-024. Chunking, retrieval and timeout defaults are starting values for tuning.

## Gemini embedding adapter

The [embedding adapter](src/hcmute_backend/embeddings.py) uses `EMBEDDING_PROVIDER=GEMINI`, `EMBEDDING_MODEL=gemini-embedding-001`, and `API_KEY_EMBEDDING`. Uvicorn loads the env file selected by `--env-file`. From the repository root, select `.env` or `backend/.env.local` as appropriate. See [Google's Gemini API eligibility requirements](https://ai.google.dev/gemini-api/terms#age-requirements) before using the service.

Use `GeminiEmbeddingAdapter` as a context manager and supply the token counter used for embeddings. `embed_documents(passages)` sends a synthetic availability probe before consuming the supplied passages. To put the probe before extraction and chunking, the ingestion caller can supply those stages as a lazy iterable. Consume the returned vectors within the context manager. `embed_query(query)` embeds a search query using the same model. Both methods enforce the 2,048-token input limit and return normalized vectors with exactly 1,536 values. Provider failures include the HTTP status and sanitized error message when available.

The [vector schema](../docs/design/database-schema.md#vector-storage-and-retrieval) uses the same 1,536 dimensions. Adapter tests run offline with mocked Gemini responses. Live Gemini availability, credential validity, and response dimensions are unverified.

## Service contracts

Reusable typed records for document blocks, chunks, retrieval results, messages, citations, and usage events are defined in `src/hcmute_backend/contracts.py`. They validate source references, retrieval limits, and usage ownership while remaining independent of API routes and database persistence.

Cross-component JSON examples are in `examples/service_contracts.json`. The sample values are synthetic and do not describe an actual HCMUTE regulation.

## Record identifiers

Use `hcmute_backend.identifiers.new_id()` for new UUID primary keys. It generates UUIDv7 using Python's standard library on Python 3.14+ and `uuid-utils` on Python 3.11–3.13. Run the editable install above when updating an existing environment.

New chunks, messages, usage events, PDF pages and extracted blocks allocate their own IDs when omitted. Pass existing IDs when loading records or retrying a write. Foreign keys and retrieval references always come from the referenced record. Keep provider model names, sequence numbers and citation labels in their existing formats.

## Scheduling embedding requests

The [scheduler](src/hcmute_backend/embedding_scheduler.py) accepts a token counter and an async consumer. It runs independently of application startup and model settings. The following offline example uses a temporary SQLite database and counts words as synthetic tokens.

```python
import asyncio
from pathlib import Path
from tempfile import TemporaryDirectory

from sqlalchemy import create_engine

from hcmute_backend.embedding_quota_store import SqlQuotaStore
from hcmute_backend.embedding_scheduler import EmbeddingResult, EmbeddingScheduler, SchedulerLimits


async def consume(text: str) -> EmbeddingResult[str]:
    return EmbeddingResult(text.upper(), actual_tokens=len(text.split()))


async def run(store: SqlQuotaStore) -> None:
    scheduler = EmbeddingScheduler(
        count_tokens=lambda text: len(text.split()),
        store=store,
        limits=SchedulerLimits(concurrency=2),
    )
    jobs = [scheduler.schedule(text, consume) for text in ("first job", "second job")]
    print(await asyncio.gather(*jobs))


with TemporaryDirectory() as directory:
    engine = create_engine(f"sqlite:///{Path(directory) / 'quota.db'}")
    try:
        store = SqlQuotaStore(engine, scope="offline-example")
        store.initialize()
        asyncio.run(run(store))
    finally:
        engine.dispose()
```

For restart recovery, use a persistent database and a stable scope. Run `store.initialize()` once before starting workers to create `embedding_quotas` on a transactional PostgreSQL or file-backed SQLite engine. The [store](src/hcmute_backend/embedding_quota_store.py) saves the daily count and rolling reservations without input text or results. Schedulers sharing a scope must use the same limits and timezone. They share quotas across processes. FIFO admission, concurrency and queued jobs belong to one scheduler on one event loop. Only usage survives restarts.

- `SchedulerLimits` defaults to one concurrent consumer, 15 starts and 250,000 tokens per rolling 60 seconds, and 500 starts per calendar day. Set `timezone` to a Python `tzinfo` object to change the midnight reset from UTC. Midnight leaves the rolling minute intact.
- Supply a positive token estimate for the entire request. The scheduler waits automatically for capacity. An estimate above the minute budget raises `RequestTooLarge`. The consumer's `actual_tokens` replaces the reservation, including a reported zero. An overrun blocks further admissions until capacity returns. Missing counts, failures and cancellations after dispatch retain the estimate.
- Use `asyncio.create_task(scheduler.schedule(...))` and cancel the task to withdraw a job. Cancelling before dispatch releases its reservation. Every dispatched attempt counts, including retries.
- Raise `RetryableError` for temporary consumer failures. `RetryPolicy` defaults to three total attempts with a one-second initial delay that doubles up to 60 seconds. Pass the provider's minimum wait as `retry_after_seconds` when available. `parse_retry_after` accepts an HTTP delay in seconds or an HTTP date. The scheduler waits for the longer of the minimum and the local backoff. It propagates the failure immediately if the minimum exceeds the configured maximum delay. Retries rejoin the queue after backoff and reserve quota for each attempt. Other exceptions propagate immediately. Waiting for local quota uses no retry attempts.

From `backend`, run `python -m pytest --noconftest tests/test_embedding_scheduler.py` to test scheduling without loading the shared SDK fixtures.

### Record failures for document embedding

Initialize [`SqlEmbeddingFailureStore`](src/hcmute_backend/embedding_failures.py) once during worker setup, using a persistent PostgreSQL or file-backed SQLite engine. Construct [`EmbeddingJobs`](src/hcmute_backend/embedding_jobs.py) with the scheduler and failure store. Call `await jobs.embed_chunk(run_id, chunk, consume)` with an existing chunk and an async consumer that makes one attempt per call. The same boundary works with a synthetic consumer for offline development.

For a terminal failure, `embed_chunk` records the run ID, chunk ID, failure category and any provider-specified retry deadline, then raises the error. It does not store passage text, vectors or provider error messages. Caller cancellation propagates without creating a failure record. Repeated failures for the same run and chunk update one record.

On resumption, call `failure_store.list_failed(run_id, ready_only=True)` to exclude chunks whose retry deadline has not passed. Review non-transient failures before resubmitting. Load the original chunks by ID and reuse the same run ID. After a recovered result has been durably handled, call `failure_store.resolve(run_id, chunk_id)`. This keeps a chunk recoverable if the caller stops before committing the result. The failure store methods are synchronous, so call them outside the event loop or use `asyncio.to_thread`.

## Store embedded chunks

Start the local database using the [project setup](../README.md#start-postgresql-and-fastapi). On a fresh local database, apply the baseline in one transaction as the application user. Run this from the repository root.

```powershell
Get-Content -Raw -Encoding utf8 docs/design/database/schema.sql |
    docker compose exec -T db sh -c 'PGPASSWORD="$LOCAL_APP_PASSWORD" psql -h 127.0.0.1 -U hcmute -d hcmute -v ON_ERROR_STOP=1 --single-transaction -f -'
```

For a database with existing application tables, see the [dimension and provenance upgrades](../docs/design/database-schema.md#vector-storage-and-retrieval). Set the engine's search path to include the application schema and the schema that contains pgvector. The local `hcmute` login uses `hcmute, public` by default.

Construct [`PgVectorStore`](src/hcmute_backend/vector_store.py) with a PostgreSQL SQLAlchemy engine. Register the document and its staged version before calling `store.write(chunk)` with a populated `Chunk.embedding` and `Chunk.embedding_model`. The write validates the 1,536-dimensional vector and commits the chunk, source references and vector together. Use `store.get(chunk_id, model_id)` to load the stored record. Vector components are stored at float32 precision. This interface does not activate document versions or run similarity searches.

### Verify vector search

From the repository root, use the backend virtual environment and a local
PostgreSQL database with the baseline schema applied as shown above.

```powershell
.\backend\.venv\Scripts\python.exe -X utf8 backend/examples/verify_vector_search.py --env-file .env
```

Omit `--env-file .env` if `HCMUTE_DATABASE_URL` is already set. The verification
uses two Vietnamese queries with fixed synthetic vectors to check exact cosine
ordering, exclusion of retired versions and other model IDs, and round trips
for document, chunk, table and source span metadata. It rolls back its sample
rows after each run. Model relevance and HNSW recall require separate evaluation.

## Index revised documents

Register the document once, initialize the quota and failure stores, and construct [`IncrementalIndexer`](src/hcmute_backend/incremental_indexing.py) with the PostgreSQL engine, scheduler and failure store. Use it from an ingestion worker with an async embedding consumer. Allow at least two checkout slots if the worker and scheduler share an engine. One PostgreSQL connection holds a per-document advisory lock for the duration of indexing. The worker closes transactions before waiting for embeddings.

Call `await indexer.index(document_id, pdf_path, model_id, prepare_reviewed_chunks, consume, max_tokens=settings.chunk_size_tokens)`. Preparation receives the stored version ID. It must return already reviewed chunks for that PDF and version or raise when review is incomplete. Keep table and source block IDs from the original extraction when resuming. The indexer reuses the stored chunk IDs by ordinal and rejects conflicting metadata. The durable review approval workflow is separate from this preparation boundary.

The same PDF and model configuration skip an already complete active index. A revised PDF reuses vectors for exact matching chunk text under the same model ID while retaining the revised source spans. Interrupted runs resume with their saved chunk IDs, skip committed vectors and respect recorded retry deadlines. The worker activates the revision only after every staged chunk has a vector and retains superseded versions for citations. A retired PDF cannot replace a newer active revision by repetition.
