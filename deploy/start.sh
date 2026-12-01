#!/bin/sh
set -eu
exec python -m uvicorn app.web_api:app --host 0.0.0.0 --port "${PORT:-10000}" --workers 1 --no-access-log
