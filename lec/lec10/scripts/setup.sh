#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
umask 077
if [[ ! -e .env ]]; then
  for key in JWT_SECRET DB_PASSWORD DEMO_PASSWORD GRAFANA_PASSWORD; do
    printf '%s=%s\n' "$key" "$(openssl rand -hex 32)"
  done > .env
fi
mkdir -p tls
if [[ ! -s tls/key.pem || ! -s tls/cert.pem ]]; then
  ip=${1:-127.0.0.1}
  openssl req -x509 -newkey rsa:2048 -nodes -days 365 -subj '/CN=lec10' \
    -addext "subjectAltName=DNS:localhost,IP:127.0.0.1,IP:$ip" \
    -keyout tls/key.pem -out tls/cert.pem
fi
