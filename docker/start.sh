#!/bin/sh
set -eu

echo "Starting Resume Updater API on :8000 (serves /api and frontend dist at /)"
exec uvicorn resume_updater.api:app --host 0.0.0.0 --port 8000
