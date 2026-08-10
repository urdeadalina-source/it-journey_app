FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    GUNICORN_WORKERS=4 \
    GUNICORN_THREADS=4 \
    GUNICORN_TIMEOUT=60

WORKDIR /app

RUN addgroup --system app && adduser --system --ingroup app app

COPY requirements.txt requirements-prod.txt ./
RUN pip install --no-cache-dir -r requirements-prod.txt

COPY --chown=app:app . ./

USER app

EXPOSE 5000

# Gunicorn rather than `flask run`: the Flask development server is not built
# to face real traffic. Worker/thread counts can be tuned from .env; access
# logs go to stdout so `docker compose logs` shows them.
# Gunicorn writes worker heartbeat files under /tmp, which docker-compose.yml
# provides as tmpfs since the container filesystem is read-only. The control
# socket is off for the same reason: it defaults to $HOME, which is not
# writable here, and nothing manages this container over that interface.
CMD ["sh", "-c", "exec gunicorn --bind 0.0.0.0:5000 --workers \"${GUNICORN_WORKERS}\" --threads \"${GUNICORN_THREADS}\" --timeout \"${GUNICORN_TIMEOUT}\" --access-logfile - --no-control-socket app:app"]
