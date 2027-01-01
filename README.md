# Chatbot_University_Regulation_HCMUTE

## Run the local services

Use Docker with Linux containers and Compose v2 supporting `up --wait`, Python 3.11 or newer, and Node.js 20.19+ on the 20.x line or 22.12+. Start Docker first. Run each command block from the repository root in PowerShell.

### Prepare a fresh checkout

```powershell
py -3 local/init_env.py
py -3 -m venv backend/.venv
./backend/.venv/Scripts/python.exe -m pip install -e "./backend[test]"
npm.cmd --prefix frontend ci
```

The first command creates an ignored root `.env` from [the local template](.env.example) with separate random database passwords. It preserves an existing file. If one already exists, check that it defines the template variables. Keep this file private and retain it with the database volume.

The model IDs and `LOCAL` provider values are placeholders for offline startup. Leave the three model API keys blank for this workflow. If you already have a root `.env`, migrate the model entries using the [backend settings guide](backend/README.md#application-settings). This workflow uses the root `.env` and leaves `backend/.env` untouched. Existing process variables take precedence for the same variable name.

### Start PostgreSQL and FastAPI

```powershell
docker compose up -d --wait db
./backend/.venv/Scripts/python.exe -m uvicorn hcmute_backend.main:app --env-file .env --reload --reload-dir backend/src
```

Compose publishes PostgreSQL 17 on `127.0.0.1:55432`. If the port is busy, change `LOCAL_DB_PORT` in the root `.env` before starting. The backend URL uses the same value. On first initialization, [the SQL script](local/init.sql) enables pgvector and creates a non-superuser login and schema named `hcmute`. The health check connects over TCP as that login and runs a vector query. Application tables and embedding dimensions remain separate from local setup.

### Start the frontend in another terminal

```powershell
npm.cmd --prefix frontend run dev -- --host 127.0.0.1 --port 5173 --strictPort
```

Open [the Vietnamese question form](http://127.0.0.1:5173/) and [the API health endpoint](http://127.0.0.1:8000/api/v1/health). The API should return `{"status":"ok"}`. Check the database separately in a third terminal.

```powershell
docker compose ps db
docker compose exec -T db psql -U hcmute -d hcmute -v ON_ERROR_STOP=1 -c "SELECT extversion FROM pg_extension WHERE extname = 'vector';"
```

Expect a healthy database and pgvector version `1.0.0`. For startup errors, check `docker compose logs db`. The [backend guide](backend/README.md) describes the configuration options and the [frontend guide](frontend/README.md) covers the production build.

### Stop and restart

Press `Ctrl+C` in the frontend and API terminals, then run `docker compose down`. The named `pgdata` volume keeps the database. Repeat the two start steps to resume. Initialization runs only on an empty volume, so editing passwords in `.env` alone does not rotate existing database credentials.

On macOS or Linux, use `python3` instead of `py -3`, `./backend/.venv/bin/python` for the virtual environment and `npm` for `npm.cmd`.
