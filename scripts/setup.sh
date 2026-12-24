#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
command -v python3 >/dev/null || { echo "Python 3 is required to generate passwords." >&2; exit 1; }
# Keep the host directory private. The files must be readable by both
# container UIDs because local Compose bind-mounts file-backed secrets.
umask 077
mkdir -p .secrets
chmod 700 .secrets
for name in db_password db_admin_password; do
  file=".secrets/$name"
  if [ ! -e "$file" ]; then
    python3 -c 'import secrets; print(secrets.token_urlsafe(36))' > "$file"
    chmod 644 "$file"
  elif [ ! -s "$file" ]; then
    echo "Empty secret: $file. Restore the original before proceeding." >&2
    exit 1
  fi
done
[ -e .env ] || cp .env.example .env
echo "Configuration ready. Run docker compose up --build --wait."
