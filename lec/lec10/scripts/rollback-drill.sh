#!/usr/bin/env bash
# Staging exercise. Replaces the API briefly, then verifies recovery.
set -euo pipefail
cd "$(dirname "$0")/.."
good=$(docker inspect --format '{{.Image}}' "$(docker compose ps -q app)")
tag="lec10-drill:${good:7:40}"
printf 'FROM %s\nCMD ["false"]\n' "lec10-api:local" | docker build -t "$tag" -
if bash scripts/deploy.sh "$tag"; then
  echo "Expected a failed release" >&2
  exit 1
fi
after=$(docker inspect --format '{{.Image}}' "$(docker compose ps -q app)")
[[ $after == "$good" ]]
grep -Fxq "APP_IMAGE=lec10-api:rollback-${good#sha256:}" .env
bash scripts/smoke.sh
echo "Verified rollback to $after"
