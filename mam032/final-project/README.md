# FixMyCampus — Installation, Configuration and Execution

Everything needed to get the system running on a clean machine, change its
configuration, and operate it afterwards. For the project overview, architecture
and ML details, see [`README.md`](README.md).

The whole system is four Docker containers. Nothing else has to be installed.

| Service | Container | Port | Image base |
|---|---|---|---|
| Frontend (nginx + React build) | `fixmycampus_frontend` | 3000 → 80 | `nginx:alpine` |
| Backend (FastAPI) | `fixmycampus_backend` | 8000 | `python:3.11-slim` |
| ML service (FastAPI + sentence-transformers) | `fixmycampus_ml` | 8001 | `python:3.11-slim` + CPU torch |
| Database (PostgreSQL 16) | `fixmycampus_db` | 5432 | `postgres:16-alpine` |

---

## 1. Requirements

**Mandatory**

| Item | Minimum | Notes |
|---|---|---|
| Docker Desktop | 4.x, Compose v2 | Linux: Docker Engine + `docker compose` plugin |
| RAM | 8 GB | ML container peaks around 1.2 GB while loading the model |
| Free disk | 10 GB | Images ≈ 2.5 GB, plus volumes |
| Network | during the **build** only | The embedding model and pip packages are downloaded once at build time |
| Free ports | 3000, 8000, 8001, 5432 | Anything already listening must be stopped |

**Optional** — only if you want to run a service outside Docker

| Item | Version | Used for |
|---|---|---|
| Node.js | 18+ | `npm run dev` for the frontend on :5173 |
| Python | 3.11 | running backend or ML locally |
| Git | any | cloning |

Check your Docker:

```bash
docker --version           # Docker version 27.x
docker compose version     # Docker Compose version v2.x
docker info                # must not error
```

> On Windows, **Docker Desktop must be running** before any command below. If the
> whale icon is not animated, `docker` commands fail with
> `failed to connect to the docker API at npipe:////./pipe/dockerDesktopLinuxEngine`.

---

## 2. Installation

### 2.1 Get the code

```bash
git clone https://github.com/Fahim-web789/FixMyCampus.git
cd FixMyCampus
```

Use a **short path without spaces** on Windows (`D:\Course\FixMyCampus` is fine,
`C:\Users\...\My Documents\...` is not). Compose derives its project name from the
folder name, so the folder you clone into becomes the name you see in Docker
Desktop and must pass to `docker compose -p`.

### 2.2 Build and start

```bash
docker compose up -d --build
```

Expected timeline on a first run:

| Stage | Duration | What happens |
|---|---|---|
| pull base images | 1–3 min | postgres, nginx, python |
| ML image | 5–15 min | installs CPU torch (~200 MB), then bakes `all-MiniLM-L6-v2` into the image |
| backend + frontend | < 1 min | pip install, `npm install`, `vite build` |
| startup | 20–60 s | ML loads the model, backend waits for it, then seeds the admin user |

Watch it come up:

```bash
docker compose ps
docker compose logs -f ml-service backend
```

Wait until `db` and `ml-service` show **healthy** — the backend starts only after
both are healthy (`depends_on: service_healthy`).

### 2.3 Confirm the installation

```bash
curl http://localhost:8001/health     # {"status":"healthy","index_size":0}
curl http://localhost:8000/health     # {"status":"ok","ml_service":"healthy"}
```

Then open **http://127.0.0.1:3000** and log in with the seeded admin account.

> `index_size: 0` is correct on a fresh database — there are no tickets yet.

---

## 3. Configuration

All runtime configuration lives in `docker-compose.yml` under each service's
`environment:`. Edit the file and run `docker compose up -d` — no rebuild needed,
because the values are injected at container start, not baked into images.

### 3.1 Backend

| Variable | Default | What it does |
|---|---|---|
| `DATABASE_URL` | `postgresql://fixmyuser:fixmypass@db:5432/fixmycampus` | SQLAlchemy connection string; host is the compose service name `db` |
| `ML_SERVICE_URL` | `http://ml-service:8001` | Base URL the backend uses to call the ML service |
| `SECRET_KEY` | `fixmycampus-dev-secret-change-me` | HS256 signing key for JWTs. **Change before any demo** |
| `TOKEN_EXPIRE_MINUTES` | `10080` (7 days) | Login session length |
| `ADMIN_EMAIL` | `admin@fixmycampus.edu` | Seeded admin account |
| `ADMIN_PASSWORD` | `admin12345` | Seeded admin password |
| `ADMIN_NAME` | `Campus Admin` | Display name |
| `CORS_ORIGINS` | localhost variants | Comma-separated origins allowed to call the API from a browser |

The same keys are listed in `backend/.env.example` for local, non-Docker runs.

The admin account is created **only on first start**, when the `users` table has no
admin. Changing `ADMIN_EMAIL` later does not rename the existing user — either
update the row or wipe the volume (§6.3).

### 3.2 ML service

| Variable | Default | What it does |
|---|---|---|
| `SIMILAR_THRESHOLD` | `0.30` | Minimum cosine for a search hit |
| `DUPLICATE_THRESHOLD` | `0.55` | Minimum cosine to flag a duplicate |
| `INDEX_PATH` | `/data/index.pt` | Where the vector index is persisted (inside the `ml_index` volume) |
| `HF_ENDPOINT` | `https://hf-mirror.com` | Set in the Dockerfile; only matters at build time |

Raising `DUPLICATE_THRESHOLD` to ~0.70 makes the warning rarer and more precise;
lowering `SIMILAR_THRESHOLD` to ~0.20 makes search noisier. The category
abstain threshold (0.22) is **not** an env var — it is a constant in
`ml-service/app/category_model.py` and needs a rebuild to change.

### 3.3 Ports

Change the **host** side only, never the container side:

```yaml
  frontend:
    ports:
      - "3000:80"        # app on http://127.0.0.1:3000
  backend:
    ports:
      - "8000:8000"
  ml-service:
    ports:
      - "8001:8001"      # optional to publish; the backend reaches it over the network
  db:
    ports:
      - "5432:5432"      # optional to publish; needed only for external tools
```

The frontend is published on host port **3000** because port 80 is often taken on
Windows. Change the mapping only if 3000 is busy, and add the new origin to `CORS_ORIGINS`.

### 3.4 GPU (optional)

The ML workload is a few hundred short sentences, so CPU is enough. To use CUDA,
edit `ml-service/Dockerfile`: comment the CPU torch line, uncomment the `cu128`
line, then:

```yaml
  ml-service:
    gpus: all
    environment:
      NVIDIA_VISIBLE_DEVICES: all
```

Rebuild takes ~2.5 GB of downloads.

### 3.5 Security before submission

1. `SECRET_KEY` → a long random string (`openssl rand -hex 32`).
2. `ADMIN_PASSWORD` → something other than `admin12345`.
3. Database password in `DATABASE_URL` and the `db` service.
4. Do not commit a real `.env`.

---

## 4. Execution

### 4.1 Everyday commands

```bash
docker compose up -d                  # start (images already built)
docker compose up -d --build          # rebuild changed code, then start
docker compose stop                   # stop containers, keep data
docker compose restart backend        # restart one service
docker compose ps                     # status + health
docker compose logs -f backend        # follow logs
docker compose logs --tail=100 ml-service
docker compose exec backend sh        # shell inside a container
docker compose exec db psql -U fixmyuser -d fixmycampus
```

What happens on `docker compose up -d`:

1. `db` starts and passes `pg_isready`.
2. `ml-service` loads the embedded model (a few seconds — it is baked in, not
   downloaded at runtime), then passes `/health`.
3. `backend` creates missing tables, runs additive migrations, seeds the admin,
   then pulls every ticket from Postgres and rebuilds the vector index.
4. `frontend` (nginx) starts serving the built React app and proxying `/api`.

### 4.2 First 5 minutes in the app

1. **http://127.0.0.1:3000** → log in as `admin@fixmycampus.edu` / `admin12345`.
2. **Register a student** on the register screen (any email that looks real).
3. As the student, submit a report: pick campus → area → apartment → building →
   room, write something like *"the ceiling light in room 204 flickers and goes
   off"*. Submit.
4. The receipt shows the AI verdict: category, priority and the promised date.
5. Switch back to the admin account: the ticket is in the queue, the dashboard KPI
   moved, the bell shows a notification. Change the status with a note.
6. Log in as the student again — timeline and notification are there.

### 4.3 Run the ML evaluation

```bash
docker compose exec ml-service python evaluation/evaluate.py
```

Expected output:

```
[embedding] model loaded
[eval] accuracy 81.18% macro-F1 80.37%
[index] bulk indexed 85 tickets
[eval] Exact@1 95.45% Topic@1 100.00% MRR 0.970
[eval] wrote /app/evaluation/results.md
```

This uses a separate evaluation index (`evaluation/.eval_index.pt`), so it does not
touch production search.

### 4.4 Run without Docker (development)

Frontend with hot reload (proxies `/api` to `localhost:8000`):

```bash
# keep db, backend and ml-service in Docker
docker compose up -d db backend ml-service
cd frontend
npm install
npm run dev            # http://localhost:5173
```

Backend or ML outside Docker:

```bash
python -m venv .venv && .venv\Scripts\activate      # PowerShell
pip install -r backend/requirements.txt
set DATABASE_URL=postgresql://fixmyuser:fixmypass@localhost:5432/fixmycampus
uvicorn app.main:app --reload --port 8000            # from backend/
```

```bash
pip install -r ml-service/requirements.txt
uvicorn app.main:app --reload --port 8001            # from ml-service/
```

### 4.5 Shutdown and cleanup

```bash
docker compose down            # stop and remove containers, KEEP data
docker compose down -v         # also delete db_data and ml_index volumes
docker compose down --rmi local  # also delete the built images
docker system prune -f         # reclaim dangling layers (safe)
```

---

## 5. Verification checklist

| # | Command / action | Expected |
|---|---|---|
| 1 | `docker compose ps` | 4 containers; `db` and `ml-service` (healthy) |
| 2 | `curl localhost:8001/health` | `{"status":"healthy","index_size":N}` |
| 3 | `curl localhost:8000/health` | `{"status":"ok","ml_service":"healthy"}` |
| 4 | `http://127.0.0.1:3000` loads | login screen, ivory background, no console errors |
| 5 | admin login | dashboard KPIs, report queue, user list |
| 6 | submit a report as a student | category, priority, ETA in the receipt |
| 7 | submit a near-identical report | duplicate warning with similarity %, submit blocked |
| 8 | search `light` | lamp ticket first with a similarity badge |
| 9 | `docker compose down && up -d` | login still works, tickets still there, search still returns hits |
| 10 | `docker compose exec ml-service python evaluation/evaluate.py` | 81.18 % / MRR 0.970 |

---

## 6. Data, persistence and backup

### 6.1 Where state lives

| Volume | Mounted at | Holds |
|---|---|---|
| `postgres_data` | `/var/lib/postgresql/data` | users, tickets, timeline events, notifications |
| `ml_index` | `/data` | `index.pt`, the persisted vector index |

Both survive `docker compose down` and container recreation. Only `down -v` or a
manual volume delete removes them.

### 6.2 Backup and restore

```bash
# backup
docker compose exec -T db pg_dump -U fixmyuser fixmycampus > backup.sql

# restore into a running stack
docker compose exec -T db psql -U fixmyuser -d fixmycampus < backup.sql
```

After a restore, restart the backend so it rebuilds the index from the restored
tickets: `docker compose restart backend`.

### 6.3 Reset to a clean state

```bash
docker compose down -v
docker compose up -d
```

This deletes all tickets and users, then recreates the admin account from
`ADMIN_EMAIL` / `ADMIN_PASSWORD`. Useful before a demo, destructive otherwise.

---

## 7. Troubleshooting

| Symptom | Cause | Fix |
|---|---|---|
| `failed to connect to the docker API at npipe:////./pipe/dockerDesktopLinuxEngine` | Docker Desktop engine stopped | Launch Docker Desktop and wait for the whale icon; if it stays broken, `wsl --shutdown` then reopen it |
| Two `fixmycampus-*` entries in Docker Desktop | Compose project name comes from the folder name; two clones = two stacks | `docker compose -p <old-project> down` — **never** with `-v`, it deletes the data |
| `ports are not available: 0.0.0.0:8001: bind: ...` | Another stack or app holds the port | `netstat -ano \| findstr :8001` → stop that process, or move the host port |
| `ml-service` unhealthy, backend never starts | Model load failed, or first start still running | `docker compose logs ml-service`; wait for `start_period: 60s` to elapse |
| `Warning: unauthenticated requests to the HF Hub` | Sentence-transformers checks the Hub on load | Harmless — weights are baked in. Set `HF_TOKEN` to silence it |
| Search returns nothing after a rebuild | `ml_index` volume was wiped | Restart the backend: it reindexes from Postgres automatically |
| `docker compose build` re-downloads torch | `--no-cache`, or `requirements.txt` changed (layer invalidation) | Expected behaviour, not a bug |
| Every ticket says "No summary available" | Old image from v1 | `docker compose build backend ml-service && docker compose up -d` |
| `curl -d '{"...":"..."}'` → `json_invalid` on PowerShell 5.1 | PowerShell strips inner double quotes | `Invoke-RestMethod -Uri ... -Method Post -ContentType "application/json" -Body ($obj \| ConvertTo-Json)` |
| `405 Method Not Allowed` on `POST /tickets` | v1 route registered as `post("/")` under the `/tickets` prefix | Fixed — update the backend image |
| Frontend loads but every call 404s | nginx proxy or backend down | `docker compose ps`, `docker compose logs frontend backend` |
| Login works, then everything 401s | `SECRET_KEY` changed, or token older than `TOKEN_EXPIRE_MINUTES` | Log out and in again |

Healthy startup log lines, for reference:

```
ml-service  | INFO:     Application startup complete.
backend     | [ml] index synced: N tickets
backend     | INFO:     Uvicorn running on http://0.0.0.0:8000
frontend    | nginx: configuration file /etc/nginx/nginx.conf test is successful
```
