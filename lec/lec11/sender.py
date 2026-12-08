import hmac
import hashlib
import json
import time
import requests

WEBHOOK_URL = "http://127.0.0.1:5000/webhooks/payments"
WEBHOOK_SECRET = b"whsec_demo"
MAX_ATTEMPTS = 4

event = {
    "id": "evt_1001",
    "type": "payment.paid",
    "created_at": "2026-12-06T10:00:00Z",
    "data": {
        "payment_id": "pay_8f2a",
        "order_id": "ord_42",
        "amount": 150000,
        "currency": "VND",
        "status": "paid",
    },
}

body = json.dumps(event).encode()
signature = hmac.new(WEBHOOK_SECRET, body, hashlib.sha256).hexdigest()
headers = {"Content-Type": "application/json", "X-Signature": signature}

wait_seconds = 1
for attempt in range(1, MAX_ATTEMPTS + 1):
    response = requests.post(WEBHOOK_URL, data=body, headers=headers)
    status = response.status_code
    print("lan", attempt, "->", status, response.json())

    if status == 200:
        print("receiver da nhan -> dung")
        break

    if status >= 400 and status < 500:
        print("loi 4xx -> khong gui lai")
        break

    if attempt == MAX_ATTEMPTS:
        print("het", MAX_ATTEMPTS, "lan thu -> bo su kien")
        break

    print("cho", wait_seconds, "s roi gui lai")
    time.sleep(wait_seconds)
    # Exponential backoff: 1s, 2s, 4s
    wait_seconds = wait_seconds * 2
