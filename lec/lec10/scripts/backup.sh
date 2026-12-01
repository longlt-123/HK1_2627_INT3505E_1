#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
umask 077
mkdir -p backups
out=$(mktemp backups/lec10-XXXXXXXX.dump.tmp)
trap 'rm -f -- "$out"' EXIT
docker compose exec -T db pg_dump -U lec10 -Fc lec10 > "$out"
docker compose exec -T db pg_restore --list < "$out" >/dev/null
mv "$out" "${out%.tmp}"
printf '%s\n' "${out%.tmp}"
