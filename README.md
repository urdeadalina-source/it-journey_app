# IT Journey — App

Read-only IT learning web app (Flask): curated mental-model lessons, Mixed Mode / Learning Path, and search. This repository contains only what is needed to **run** the app — no tests, no development tooling.

## Run locally

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python app.py
```

Browser: http://localhost:5000

## Run with Docker

```bash
docker compose build
docker compose up -d
```

Browser: http://localhost:5000 (or `${IT_JOURNEY_PUBLIC_PORT}`, see `.env.example`).

## Public / home-server deployment

See `docs/HOME_SERVER_DEPLOYMENT.md` and `deploy/Caddyfile.example` for exposing the app behind a reverse proxy with HTTPS.

## Data

Lessons are curated JSON under `data/topics/`. The app does not invent content and stores no visitor data — no accounts, no database.
