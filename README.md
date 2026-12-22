# Notes API – From Code to Production

ESOF401 Software Deployment and Maintenance – Final Assignment

A small Flask notes service that is packaged with **Docker**, built, tested and packaged with
**GitHub Actions**, monitored with **Prometheus + Grafana** and traced with **Jaeger + OpenTelemetry**.

| Phase | Tool |
|---|---|
| Packaging | Docker, Docker Compose |
| Deployment (CI/CD) | GitHub Actions → GitHub Container Registry |
| Monitoring | Prometheus, Grafana |
| Tracing (bonus) | Jaeger, OpenTelemetry |

## Architecture

```mermaid
flowchart LR
    dev[Developer] -- git push --> gh[GitHub]
    gh --> ci[GitHub Actions<br/>build → test → package]
    ci -- push image --> ghcr[GitHub Container Registry]

    user[User / traffic script] -- HTTP --> app[Notes API]
    app -- JSON logs --> logs[docker compose logs]
    prom[Prometheus] -- scrapes /metrics --> app
    grafana[Grafana] -- queries --> prom
    app -- traces --> jaeger[Jaeger]
```

## How to run

Requirements: Docker Desktop, Git (and Python 3.11+ for the tests and the traffic script).

```bash
git clone https://github.com/menosgrande00/Software-Deployment-and-Maintaince-Homework.git
cd Software-Deployment-and-Maintaince-Homework
cp .env.example .env          # Windows: copy .env.example .env
# open .env and choose a Grafana password
docker compose up -d --build
```

| Service | Address |
|---|---|
| Notes API | http://localhost:5000/notes |
| Prometheus | http://localhost:9090 |
| Grafana | http://localhost:3000 (user `admin`, password from `.env`) |
| Jaeger | http://localhost:16686 |

Generate traffic (normal requests, 400/404/500 errors and slow requests). After about a minute the
`HighErrorRate` alert fires in Prometheus:

```bash
python scripts/generate_traffic.py 30
```

View the logs and stop the system:

```bash
docker compose logs app
docker compose down
```

## API

| Method | Path | Description |
|---|---|---|
| GET | `/notes` | List all notes |
| GET | `/notes?id=1` | Get one note (404 if it does not exist) |
| POST | `/notes` | Create a note: `{"title": "...", "content": "..."}` (400 if a field is missing) |
| GET | `/health` | Health check |
| GET | `/metrics` | Prometheus metrics |

For the demonstration, `GET /notes?delay=2` creates a slow request and `GET /notes?fail=1` returns a 500 error.

## Run the tests

```bash
python -m venv .venv
.venv\Scripts\activate        # macOS/Linux: source .venv/bin/activate
pip install -r requirements-dev.txt
pytest -v
```

## Notes

- Logs are written as JSON lines with the levels INFO, WARNING and ERROR.
- The student ID is set by Docker Compose and can be overridden with `STUDENT_ID` in `.env`; it appears in every log line and on the Grafana dashboard.
- Passwords are kept in `.env`, which is not committed. The pipeline uses GitHub's built-in `GITHUB_TOKEN`.
- Notes are stored in memory, so they are lost when the app restarts.
