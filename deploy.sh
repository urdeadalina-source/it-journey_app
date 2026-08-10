#!/usr/bin/env bash
set -euo pipefail

VERSION_FILE="VERSION"
APP_NAME="it-journey"
IMAGE_NAME="it-journey"
CONTAINER_PORT="5000"
PUBLIC_PORT="${IT_JOURNEY_PUBLIC_PORT:-8004}"

if [ $# -ge 1 ]; then
  VERSION="$1"
else
  if [ ! -f "${VERSION_FILE}" ]; then
    echo "0" > "${VERSION_FILE}"
  fi
  CURRENT_VERSION="$(cat "${VERSION_FILE}")"
  if ! [[ "${CURRENT_VERSION}" =~ ^[0-9]+$ ]]; then
    echo "Invalid VERSION file. Expected an integer." >&2
    exit 1
  fi
  VERSION="$((CURRENT_VERSION + 1))"
fi

if [ ! -f .env ]; then
  if [ ! -f .env.example ]; then
    echo "Missing .env and .env.example. Cannot create environment file." >&2
    exit 1
  fi
  cp .env.example .env
  echo "Created .env from .env.example"
fi

set -a
# shellcheck disable=SC1091
source .env
set +a
PUBLIC_PORT="${IT_JOURNEY_PUBLIC_PORT:-8004}"

if [ ! -s .env ]; then
  echo ".env is empty. Check your environment settings before deploy." >&2
  exit 1
fi

if ! [[ "${VERSION}" =~ ^[0-9]+$ ]]; then
  echo "Invalid version '${VERSION}'. Expected an integer." >&2
  exit 1
fi

if ! [[ "${PUBLIC_PORT}" =~ ^[0-9]+$ ]]; then
  echo "Invalid IT_JOURNEY_PUBLIC_PORT '${PUBLIC_PORT}'. Expected a port number." >&2
  exit 1
fi

for VAR_NAME in GUNICORN_WORKERS GUNICORN_THREADS GUNICORN_TIMEOUT; do
  VAR_VALUE="${!VAR_NAME:-}"
  if [ -n "${VAR_VALUE}" ] && ! [[ "${VAR_VALUE}" =~ ^[1-9][0-9]*$ ]]; then
    echo "Invalid ${VAR_NAME} '${VAR_VALUE}'. Expected a positive integer." >&2
    exit 1
  fi
done

if docker info >/dev/null 2>&1; then
  DOCKER="docker"
else
  DOCKER="sudo docker"
fi

git pull

${DOCKER} build -t "${IMAGE_NAME}:${VERSION}" -t "${IMAGE_NAME}:latest" .
${DOCKER} rm -f "${APP_NAME}" >/dev/null 2>&1 || true
${DOCKER} run -d \
  --name "${APP_NAME}" \
  -p "127.0.0.1:${PUBLIC_PORT}:${CONTAINER_PORT}" \
  --env-file .env \
  --read-only \
  --tmpfs /tmp \
  --security-opt no-new-privileges:true \
  --restart unless-stopped \
  "${IMAGE_NAME}:${VERSION}"

echo "${VERSION}" > "${VERSION_FILE}"
echo "Deployed version ${VERSION} on 127.0.0.1:${PUBLIC_PORT}"
