#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

for required_command in docker python3 node npm curl; do
  if ! command -v "$required_command" >/dev/null 2>&1; then
    echo "Required command not found: $required_command" >&2
    exit 1
  fi
done

if [ ! -x .venv/bin/python ]; then
  python3 -m venv .venv
fi

if ! .venv/bin/python -c 'import boto3, fastapi, uvicorn' >/dev/null 2>&1; then
  .venv/bin/python -m pip install -r data-model/requirements.txt -r backend/requirements.txt
fi

if [ ! -d frontend/node_modules ]; then
  npm ci --prefix frontend
fi

docker compose -f infra/local/docker-compose.yml up -d

database_ready=0
for _ in $(seq 1 30); do
  if curl --silent --output /dev/null --max-time 1 http://127.0.0.1:8000; then
    database_ready=1
    break
  fi
  sleep 1
done

if [ "$database_ready" -ne 1 ]; then
  echo "DynamoDB Local did not become ready at http://127.0.0.1:8000" >&2
  exit 1
fi

.venv/bin/python -m data_model.initialize_local

(.venv/bin/python -m backend.app) &
API_PID=$!
(cd frontend && npm run dev) &
WEB_PID=$!

cleanup() {
  kill "$API_PID" "$WEB_PID" 2>/dev/null || true
  wait "$API_PID" "$WEB_PID" 2>/dev/null || true
}
trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM

echo "Apartment Management is starting. Open http://127.0.0.1:5173"
echo "Press Ctrl+C to stop the API and web app; DynamoDB Local remains running."
wait -n "$API_PID" "$WEB_PID"
