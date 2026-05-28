#!/usr/bin/env bash
set -euo pipefail

repo_root="$(cd "$(dirname "$0")/../.." && pwd)"
bash "$repo_root/scripts/dev/port_guard.sh" 8001

cd "$repo_root/backend"
python3 -m uvicorn app.main:app --host 127.0.0.1 --port 8001
