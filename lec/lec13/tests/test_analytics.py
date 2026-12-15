from datetime import timedelta

from models import ApiEvent, ReturnRequest, db, utcnow

METRICS = "/api/v1/admin/metrics"


def test_metrics_access_and_no_self_counting(client, shop, admin):
    assert client.get(METRICS).status_code == 401
    assert client.get(METRICS, headers=shop).status_code == 403
    assert client.get(METRICS, headers=admin).json["today_calls"] == 0
    client.get("/api/v1/returns", headers=shop)
    client.get("/api/v1/returns", headers=shop)
    client.get("/api/v1/returns", headers={"X-API-Key": "sk_test_c2"})
    client.get("/api/v1/returns")
    result = client.get(METRICS, headers=admin).json
    assert result["today_calls"] == 4 and result["api_mau_30d"] == 2
    assert result["p99_ms_today"] >= 0
    assert client.get(METRICS, headers=admin).json == result


def test_windows_and_business_metric(app, client, admin, order):
    now = utcnow()
    with app.app_context():
        for days, status in [(2, 200), (31, 200), (3, 500)]:
            db.session.add(ApiEvent(customer_id=str(days), endpoint="GET /api/v1/returns",
                                    latency_ms=100, status=status, billable=status == 200,
                                    created_at=now - timedelta(days=days)))
        for i, (days, hours) in enumerate([(2, 23), (3, 25), (0, 0), (35, 1)]):
            created = now - timedelta(days=days)
            db.session.add(ReturnRequest(**order, customer_id=str(i), status="approved",
                                         created_at=created, decided_at=created + timedelta(hours=hours)))
        db.session.commit()
    r = client.get(METRICS, headers=admin).json
    assert r["today_calls"] == 0 and r["p99_ms_today"] is None
    assert r["api_mau_30d"] == 1 and r["calls_30d"] == 2 and r["errors_5xx_30d"] == 1
    assert r["eligible_returns_30d"] == 2 and r["decided_in_24h_30d"] == 1
