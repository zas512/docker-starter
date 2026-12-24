#!/usr/bin/env bash
# Isolate a database outage in a disposable Compose lab, not a live project.
set -euo pipefail
cd "$(dirname "$0")/.."
port="${DEMO_PORT:-18080}"
[[ "$port" =~ ^[0-9]{4,5}$ ]] && (( 10#$port >= 1024 && 10#$port <= 65535 )) || {
  echo "DEMO_PORT must be 1024-65535" >&2; exit 1;
}
project="docker-starter-demo-$$-$RANDOM"
compose() { APP_PORT="$port" docker compose -p "$project" "$@"; }
# This project gets its own network and data volume; cleanup deletes demo data only.
cleanup() { compose down -v --remove-orphans; }
trap cleanup EXIT
bash scripts/setup.sh
compose up --build --wait --wait-timeout 120
url="http://127.0.0.1:$port"
note="persist-through-outage-$project"
python3 scripts/check.py smoke --url "$url" --note "$note"
compose stop db
python3 scripts/check.py unready --url "$url"
compose start db
python3 scripts/check.py verify --url "$url" --note "$note"
compose down
compose up --wait --wait-timeout 120
python3 scripts/check.py verify --url "$url" --note "$note"
echo "Outage recovery and persistence check passed."
