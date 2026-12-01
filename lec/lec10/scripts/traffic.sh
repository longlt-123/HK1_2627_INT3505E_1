#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
source .env
base=${API_BASE:-https://localhost:8443}
token=$(curl -fsS --cacert tls/cert.pem -H 'Content-Type: application/json' \
  -d "$(jq -nc --arg p "$DEMO_PASSWORD" '{username:"linh",password:$p}')" \
  "$base/auth/login" | jq -er .access_token)
end=$((SECONDS + ${1:-120}))
n=0
while (( SECONDS < end )); do
  # Alternate public and inaccessible posts, keeping below the per-user quota.
  id=42
  if (( n % 5 == 4 )); then id=44; fi
  curl -sS --cacert tls/cert.pem -o /dev/null -H "Authorization: Bearer $token" "$base/posts/$id"
  n=$((n + 1))
  if (( n % 60 < 30 )); then sleep 0.4; else sleep 1; fi
done
printf '%s requests\n' "$n"
