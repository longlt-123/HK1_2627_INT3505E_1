#!/usr/bin/env bash
# Run in Ubuntu, curl credentials stay out of the captured output.
set -euo pipefail
cd "$(dirname "$0")/.."
source .env
base=${API_BASE:-https://localhost:8443}
tmp=$(mktemp -d)
trap 'rm -rf -- "$tmp"' EXIT
req() {
  local want=$1 label=$2 path=$3
  shift 3
  local got
  got=$(curl -sS --cacert tls/cert.pem -D "$tmp/headers" -o "$tmp/body" -w '%{http_code}' "$@" "$base$path")
  printf '%-45s %s (mong đợi %s)\n' "$label" "$got" "$want"
  [[ "$got" == "$want" ]]
}
json=(-H 'Content-Type: application/json')
req 200 'Readiness TLS' /readyz
req 404 'Metrics ẩn sau proxy' /metrics
req 200 'Đăng nhập alice' /auth/login "${json[@]}" -d "$(jq -nc --arg p "$DEMO_PASSWORD" '{username:"alice",password:$p}')"
access=$(jq -er .access_token "$tmp/body")
refresh=$(jq -er .refresh_token "$tmp/body")
auth=(-H "Authorization: Bearer $access")
for header in Strict-Transport-Security Content-Security-Policy X-Content-Type-Options Cache-Control; do
  grep -i "^$header:" "$tmp/headers"
done
req 401 'Thiếu JWT' /items "${json[@]}" -d '{"name":"book"}'
req 401 'Bearer sai' /posts/42 -H 'Authorization: Bearer invalid'
req 200 'Đọc bài public bằng JWT' /posts/42 "${auth[@]}"
req 400 'Login có trường scope tự gán' /auth/login "${json[@]}" -d '{"username":"alice","password":"x","scope":"admin"}'
req 415 'Sai Content-Type' /auth/refresh -d 'refresh_token=x'
req 400 'Sai kiểu name' /items "${auth[@]}" "${json[@]}" -d '{"name":17}'
req 201 'Item ghi DB thành công' /items "${auth[@]}" "${json[@]}" -d '{"name":"book"}'
jq -e '.id > 0 and .name == "book"' "$tmp/body" >/dev/null
req 201 'Tạo đơn hàng' /api/orders "${auth[@]}" "${json[@]}" -d '{"name":"book","quantity":1}'
oid=$(jq -er .id "$tmp/body")
req 200 'Sửa đơn hàng của chính mình' "/api/orders/$oid" "${auth[@]}" "${json[@]}" -X PATCH -d '{"quantity":2}'
req 200 'Đọc lại đơn hàng' "/api/orders/$oid" "${auth[@]}"
jq -e '.quantity == 2' "$tmp/body" >/dev/null
req 200 'Đăng nhập bob' /auth/login "${json[@]}" -d "$(jq -nc --arg p "$DEMO_PASSWORD" '{username:"bob",password:$p}')"
bob=(-H "Authorization: Bearer $(jq -er .access_token "$tmp/body")")
req 404 'Bob đọc đơn của Alice' "/api/orders/$oid" "${bob[@]}"
req 404 'Bob sửa đơn của Alice' "/api/orders/$oid" "${bob[@]}" "${json[@]}" -X PATCH -d '{"quantity":2}'
req 200 'Bạn đã chấp nhận đọc bài friends' /posts/43 "${bob[@]}"
req 404 'Bạn bè đọc bài private' /posts/44 "${bob[@]}"
req 201 'CRUD tạo bài' /posts "${auth[@]}" "${json[@]}" -d '{"content":"Xin chào","visibility":"public"}'
pid=$(jq -er .id "$tmp/body")
req 200 'CRUD đọc bài' "/posts/$pid" "${bob[@]}"
req 404 'Chỉ tác giả được sửa' "/posts/$pid" "${bob[@]}" "${json[@]}" -X PATCH -d '{"visibility":"private"}'
req 200 'CRUD sửa bài' "/posts/$pid" "${auth[@]}" "${json[@]}" -X PATCH -d '{"visibility":"private"}'
req 204 'CRUD xóa bài' "/posts/$pid" "${auth[@]}" -X DELETE
req 404 'Đọc lại sau khi xóa' "/posts/$pid" "${auth[@]}"
# The two authenticated item requests above already count toward the limit.
for i in {1..8}; do
  req 201 "Items cùng user ($i/8)" /items "${auth[@]}" "${json[@]}" -d '{"name":"book"}'
done
req 429 'Vượt 10 POST /items/phút' /items "${auth[@]}" "${json[@]}" -d '{"name":"book"}'
grep -i '^Retry-After:' "$tmp/headers"
req 200 'Rotate refresh token' /auth/refresh "${json[@]}" -d "$(jq -nc --arg t "$refresh" '{refresh_token:$t}')"
new=$(jq -er .refresh_token "$tmp/body")
req 401 'Dùng lại token cũ' /auth/refresh "${json[@]}" -d "$(jq -nc --arg t "$refresh" '{refresh_token:$t}')"
req 401 'Family đã bị thu hồi' /auth/refresh "${json[@]}" -d "$(jq -nc --arg t "$new" '{refresh_token:$t}')"
