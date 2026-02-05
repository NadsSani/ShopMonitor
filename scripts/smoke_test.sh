#!/usr/bin/env bash
set -euo pipefail

curl -fsS http://localhost:8000/health >/dev/null
curl -fsS http://localhost:8001/health >/dev/null
curl -fsS http://localhost:8002/health >/dev/null

echo "Health checks passed"
