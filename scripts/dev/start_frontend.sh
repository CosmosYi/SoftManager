#!/usr/bin/env bash
set -euo pipefail

repo_root="$(cd "$(dirname "$0")/../.." && pwd)"
bash "$repo_root/scripts/dev/port_guard.sh" 5174

cd "$repo_root/frontend"
npm run dev -- --host 127.0.0.1 --port 5174 --strictPort
