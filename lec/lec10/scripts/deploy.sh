#!/usr/bin/env bash
# On the VM, promote an already-built API image into the running Compose stack.
set -euo pipefail
cd "$(dirname "$0")/.."
umask 077
exec 9>.deploy.lock
flock -n 9 || { echo 'Another deployment is running' >&2; exit 1; }

target=${1:?supply a GHCR digest or --rollback}
if [[ $target == --rollback ]]; then
  read -r target < previous.env
elif [[ $target =~ ^ghcr\.io/[a-z0-9._/-]+@sha256:[0-9a-f]{64}$ ]]; then
  docker pull "$target"
elif [[ ! $target =~ ^lec10-(api|drill):[0-9a-f]{40}$ ]]; then
  echo 'Expected a GHCR digest or a local lec10-api:<git SHA> image' >&2
  exit 2
fi
docker image inspect "$target" > /dev/null
cid=$(docker compose ps -q app)
[[ -n $cid ]] || { echo 'Start the baseline stack first (README)' >&2; exit 1; }
previous_id=$(docker inspect --format '{{.Image}}' "$cid")
previous="lec10-api:rollback-${previous_id#sha256:}"
docker tag "$previous_id" "$previous"

rollout() {
  local img=$1
  APP_IMAGE=$img docker compose run --rm --no-deps init &&
  APP_IMAGE=$img docker compose up -d --wait --wait-timeout 90 --no-build --no-deps app &&
  bash scripts/smoke.sh
}
persist() {
  local new=$1
  local tmp
  tmp=$(mktemp .env.XXXXXX)
  sed '/^APP_IMAGE=/d' .env > "$tmp"
  printf 'APP_IMAGE=%s\n' "$new" >> "$tmp"
  mv "$tmp" .env
}
if rollout "$target"; then
  persist "$target"
  printf '%s\n' "$previous" > previous.env.tmp
  mv previous.env.tmp previous.env
  echo "Deployed $target"
else
  echo "Smoke or startup failed, restoring $previous" >&2
  if rollout "$previous"; then
    persist "$previous"
    echo 'Rollback verified via HTTPS' >&2
  else
    echo 'Rollback failed: inspect docker compose logs app init proxy' >&2
  fi
  exit 1
fi
