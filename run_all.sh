#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "$0")" && pwd)"
BACKEND_DIR="$ROOT_DIR/backend"
FRONTEND_DIR="$ROOT_DIR/frontend"
BACKEND_LOG="$ROOT_DIR/.backend-dev.log"
FRONTEND_LOG="$ROOT_DIR/.frontend-dev.log"

BACKEND_PID=""
FRONTEND_PID=""

cleanup() {
	if [[ -n "$BACKEND_PID" ]] && kill -0 "$BACKEND_PID" 2>/dev/null; then
		kill "$BACKEND_PID" 2>/dev/null || true
	fi
	if [[ -n "$FRONTEND_PID" ]] && kill -0 "$FRONTEND_PID" 2>/dev/null; then
		kill "$FRONTEND_PID" 2>/dev/null || true
	fi
}

trap cleanup EXIT INT TERM

echo "[1/6] Activating backend virtual environment"
if [[ ! -f "$BACKEND_DIR/.venv/bin/activate" ]]; then
	echo "Missing backend virtual environment at $BACKEND_DIR/.venv"
	echo "Create it first and install backend dependencies."
	exit 1
fi
source "$BACKEND_DIR/.venv/bin/activate"

echo "[2/6] Running backend unit tests"
cd "$BACKEND_DIR"
pytest tests/unit/test_rules.py tests/unit/test_scorer.py

echo "[3/6] Starting backend API"
uvicorn api.main:app --reload --port 8000 >"$BACKEND_LOG" 2>&1 &
BACKEND_PID=$!

for i in {1..40}; do
	if curl -sS -o /dev/null "http://127.0.0.1:8000/health"; then
		break
	fi
	sleep 0.5
done

if ! curl -sS -o /dev/null "http://127.0.0.1:8000/health"; then
	echo "Backend did not become healthy. Check $BACKEND_LOG"
	exit 1
fi

echo "[4/6] Starting frontend dev server"
cd "$FRONTEND_DIR"
if [[ ! -d "$FRONTEND_DIR/node_modules" ]]; then
	npm install
fi
npm run dev >"$FRONTEND_LOG" 2>&1 &
FRONTEND_PID=$!

echo "[5/6] Seeding insights data"
cd "$ROOT_DIR"
python backend/scripts/seed_insights.py

echo "[6/6] Ready"
echo "Backend:  http://127.0.0.1:8000"
echo "Frontend: http://127.0.0.1:3000"
echo "Logs:"
echo "  Backend  -> $BACKEND_LOG"
echo "  Frontend -> $FRONTEND_LOG"
echo "Press Ctrl+C to stop both servers."

wait "$FRONTEND_PID"
