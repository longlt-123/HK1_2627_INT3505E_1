#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
for attempt in {1..30}; do
  if curl -fsS --max-time 3 --cacert tls/cert.pem https://localhost:8443/readyz | grep -q '"ready"' &&
     curl -fsS --max-time 3 --cacert tls/cert.pem https://localhost:8443/healthz | grep -q '"ok"' &&
     [[ $(curl -sS --max-time 3 --cacert tls/cert.pem -o /dev/null -w '%{http_code}' https://localhost:8443/posts/42) == 401 ]]; then
    echo 'OK /readyz, /healthz, /posts/42'
    exit 0
  fi
  sleep 2
done
exit 1
