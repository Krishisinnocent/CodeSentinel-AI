# CodeSentinel
AI-Powered Software Project Auditor

### Run it

```bash
docker compose up -d db redis            # PostgreSQL on :5433, Redis on :6379
cd backend
pip install -r requirements.txt          # also installs semgrep, ruff, bandit (Semgrep needs Linux/macOS/WSL)
uvicorn app.main:app --port 8000         # terminal 1
celery -A app.celery_app worker --loglevel=info --concurrency=2   # terminal 2 (needs `git`)
```

(or `docker compose up --build` to run API + worker in containers as well - needed on native Windows.)

```bash
curl -X POST localhost:8000/api/v1/audits -H 'content-type: application/json' \
     -d '{"repo_url": "https://github.com/we45/Vulnerable-Flask-App"}'
# -> {"task_id": "...", "analysis_id": 1, "repository_id": 1, "status": "queued", ...}

curl localhost:8000/api/v1/analyses/1            # status: queued -> running -> completed | failed (+ error_message)
curl localhost:8000/api/v1/analyses/1/summary    # score + counts by severity / tool / category
curl localhost:8000/api/v1/analyses/1/findings?severity=high
psql ... -c "select tool, severity, category, file_path, line_start from findings where analysis_id = 1"
```

Demo that a long analysis doesn't block FastAPI (API + worker must be running):

```bash
cd backend && python -m scripts.demo_non_blocking https://github.com/django/django
```

### AI: Security Agent V1

`POST /api/v1/findings/{id}/explain` sends **only** that finding plus its stored snippet (a few lines, secrets
masked) to the configured AI provider (Gemini / Groq / Ollama, see `backend/.env.example`) and returns
`{explanation, severity, confidence, suggested_fix}`.

### Configuration (env vars / `backend/.env`)

| Variable | Default | Meaning |
|---|---|---|
| `DATABASE_URL` | sqlite | e.g. `postgresql+psycopg2://postgres:PASSWORD@localhost:5433/codesentinel` |
| `CELERY_BROKER_URL` / `CELERY_RESULT_BACKEND` | redis db 0 / 1 | |
| `GITHUB_TOKEN` | - | only for private repositories; sent to github.com only, never put in the clone URL |
| `SEMGREP_CONFIG` | bundled rules | e.g. `p/security-audit` for the community rules (needs internet) |
| `CLONE_TIMEOUT_SECONDS`, `MAX_REPO_SIZE_MB`, `ANALYZER_TIMEOUT_SECONDS` | 300, 500, 600 | |
| `ANALYSIS_SOFT_TIME_LIMIT`, `ANALYSIS_HARD_TIME_LIMIT` | 900, 1000 | Celery limits per analysis (seconds) |

### Tests

```bash
cd backend && pytest app/tests -q
```
