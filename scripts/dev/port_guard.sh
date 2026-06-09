#!/usr/bin/env bash
set -euo pipefail

if [ "$#" -ne 1 ]; then
  echo "usage: $0 <port>" >&2
  exit 2
fi

port="$1"

pids=()
while IFS= read -r pid; do
  [ -n "$pid" ] && pids+=("$pid")
done < <(lsof -tiTCP:"$port" -sTCP:LISTEN 2>/dev/null | sort -u)

if [ "${#pids[@]}" -eq 0 ]; then
  exit 0
fi

for pid in "${pids[@]}"; do
  kill "$pid" 2>/dev/null || true
done

for _ in $(seq 1 50); do
  if ! lsof -tiTCP:"$port" -sTCP:LISTEN >/dev/null 2>&1; then
    exit 0
  fi
  sleep 0.1
done

remaining_pids=()
while IFS= read -r pid; do
  [ -n "$pid" ] && remaining_pids+=("$pid")
done < <(lsof -tiTCP:"$port" -sTCP:LISTEN 2>/dev/null | sort -u)

for pid in "${remaining_pids[@]}"; do
  kill -9 "$pid" 2>/dev/null || true
done

for _ in $(seq 1 20); do
  if ! lsof -tiTCP:"$port" -sTCP:LISTEN >/dev/null 2>&1; then
    exit 0
  fi
  sleep 0.1
done

echo "timed out waiting for port $port to become free" >&2
exit 1
