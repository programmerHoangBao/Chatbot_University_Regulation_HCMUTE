# Backend setup

The backend starts a minimal FastAPI application. Python 3.11 or newer is required. The dependency configuration includes PostgreSQL and Gemini client libraries for later integration. Startup does not connect to either service.

From the repository root in PowerShell, run

```powershell
py -3 -m venv backend/.venv
Set-Location backend
./.venv/Scripts/python.exe -m pip install -e ".[test]"
./.venv/Scripts/python.exe -m pytest
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
```

Set the database URL and all three model IDs in `.env` as described below. Start the API from `backend` with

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

FastAPI validates the environment at startup and stores the resulting settings on `app.state.settings`. Use [`.env.example`](.env.example) as a template. Uvicorn reads the local file with `--env-file .env`. Process variables take precedence. For deployments that supply the environment directly, omit `--env-file .env`. Restart the process after changes.

| Required variable | Value |
| --- | --- |
| `HCMUTE_DATABASE_URL` | PostgreSQL URL with a host and database name. Use `postgresql+psycopg://` for SQLAlchemy with psycopg 3 or `postgresql://` for a PostgreSQL DSN. Percent-encode special characters in credentials. |
| `HCMUTE_EMBEDDING_MODEL_ID` | Embedding model shared by document indexing and query retrieval. |
| `HCMUTE_REWRITING_MODEL_ID` | Model for rewriting follow-up questions. |
| `HCMUTE_GENERATION_MODEL_ID` | Model for generating answers. |

Supply nonblank model IDs without spaces. Verify model access and compatibility for the target environment before use. Startup validates the format locally and never substitutes a model. Keep credentials in the deployment environment or the ignored `.env` file.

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

## Service contracts

Reusable typed records for document blocks, chunks, retrieval results, messages, citations, and usage events are defined in `src/hcmute_backend/contracts.py`. They validate source references, retrieval limits, and usage ownership while remaining independent of API routes and database persistence.

Cross-component JSON examples are in `examples/service_contracts.json`. The sample values are synthetic and do not describe an actual HCMUTE regulation.

## Record identifiers

Use `hcmute_backend.identifiers.new_id()` for new UUID primary keys. It generates UUIDv7 using Python's standard library on Python 3.14+ and `uuid-utils` on Python 3.11–3.13. Run the editable install above when updating an existing environment.

New chunks, messages, usage events, PDF pages and extracted blocks allocate their own IDs when omitted. Pass existing IDs when loading records or retrying a write. Foreign keys and retrieval references always come from the referenced record. Keep provider model names, sequence numbers and citation labels in their existing formats.
