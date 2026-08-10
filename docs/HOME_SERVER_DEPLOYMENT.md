# Public anonymous deployment

The public version serves `app.py` (Flask) through **gunicorn** inside the
container — the same application code used for local development, but not the
Flask development server. It does not use accounts, profiles, personal notes,
progress tracking, SQLite, or external services.

## Before deployment

On the home server, clone the private repository and run:

```bash
bash scripts/server-preflight.sh
```

Confirm all of the following before making the app public:

- The server has current OS security updates.
- SSH uses keys and root SSH login is disabled.
- A firewall is enabled.
- Docker and Docker Compose are installed.
- The server has enough disk space and memory.
- You control the router or have selected a tunnel provider if the ISP uses
  CGNAT.

Do not forward router ports or publish the app's own port directly.

For a small public deployment, the default `.env.example` uses 4 Gunicorn
workers and 4 threads per worker. If the server has limited RAM, lower
`GUNICORN_WORKERS`; if CPU and RAM are available, raise it gradually and watch
`docker stats` and response times.

## Build and local network test

```bash
docker compose build
IT_JOURNEY_PUBLIC_PORT=8004 docker compose up -d
```

Open `http://<server-local-ip>:8004` from a device on the home network. Then
stop the test container:

```bash
docker compose down
```

## Public exposure

Use a reverse proxy such as Caddy with HTTPS. Copy
`deploy/Caddyfile.example` to the server only after choosing a domain, replace
`IT_JOURNEY_DOMAIN`, and set that domain as an environment variable for Caddy.

The Docker Compose file publishes gunicorn only to `127.0.0.1:8004`. Caddy is
the only service that may accept public HTTPS traffic.

Never expose these paths or services:

- Docker socket or Docker API
- SSH to the internet without key-only access and firewall rules
- `.git/`, `.venv/`, `.env`, backups, logs, or `data/`
- The app's own port 8004, bypassing the reverse proxy

## Operation and rollback

Start the public container:

```bash
docker compose up -d
```

Inspect its status and logs:

```bash
docker compose ps
docker compose logs --tail=100
```

Stop it immediately if needed:

```bash
docker compose down
```

To roll back after pulling a bad Git revision, check out the last known good
commit, rebuild, and restart:

```bash
git log --oneline
git checkout <known-good-commit>
docker compose build
docker compose up -d
```
