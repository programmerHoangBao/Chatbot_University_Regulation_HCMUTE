# Backend setup

The backend starts a minimal FastAPI application. Python 3.11 or newer is required. The dependency configuration includes PostgreSQL and Gemini client libraries for later integration. Startup does not connect to either service.

From the repository root in PowerShell, run

```powershell
py -3 -m venv backend/.venv
Set-Location backend
./.venv/Scripts/python.exe -m pip install -e ".[test]"
./.venv/Scripts/python.exe -m pytest
./.venv/Scripts/python.exe -m uvicorn hcmute_backend.main:app --reload
```

Open [the health endpoint](http://127.0.0.1:8000/api/v1/health) to confirm the API responds with `{"status":"ok"}`. Interactive API documentation is available at [the FastAPI docs](http://127.0.0.1:8000/docs). Stop the development server with `Ctrl+C`.

On macOS or Linux, create the environment with `python3 -m venv backend/.venv` and use `./.venv/bin/python` for the commands after entering `backend`.

The health response indicates that the application process is responding. Database connectivity and model availability are not checked by this initial endpoint.

## Service contracts

Reusable typed records for document blocks, chunks, retrieval results, messages, citations, and usage events are defined in `src/hcmute_backend/contracts.py`. They validate source references, retrieval limits, and usage ownership while remaining independent of API routes and database persistence.

Cross-component JSON examples are in `examples/service_contracts.json`. The sample values are synthetic and do not describe an actual HCMUTE regulation.
