import hmac
import hashlib
from flask import Flask, request, jsonify

app = Flask(__name__)

WEBHOOK_SECRET = b"whsec_demo"
processed_event_ids = set()
revenue = 0
simulate_crash = True


@app.post("/webhooks/payments")
def payment_webhook():
    global revenue, simulate_crash

    body = request.get_data()
    expected_signature = hmac.new(WEBHOOK_SECRET, body, hashlib.sha256).hexdigest()
    received_signature = request.headers.get("X-Signature", "")
    if not hmac.compare_digest(received_signature, expected_signature):
        print("sai chu ky -> tra 401")
        return jsonify(error="invalid_signature"), 401

    event = request.get_json()
    event_id = event["id"]

    if event_id in processed_event_ids:
        print(event_id, "da xu ly roi -> bo qua, tra 200")
        return jsonify(status="duplicate"), 200

    amount = event["data"]["amount"]
    revenue = revenue + amount
    processed_event_ids.add(event_id)
    print(event_id, "cong", amount, "-> doanh thu =", revenue)

    if simulate_crash:
        simulate_crash = False
        print(event_id, "gia lap sap -> tra 500")
        return jsonify(error="internal_error"), 500

    return jsonify(status="processed"), 200


if __name__ == "__main__":
    app.run(port=5000)
