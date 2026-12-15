from datetime import timedelta

from models import ApiEvent, db, utcnow


def test_pricing_200(client):
    r = client.get("/api/v1/pricing")
    assert r.status_code == 200
    assert r.headers["Cache-Control"] == "public, max-age=60"
    assert r.json["tiers"] == {"free": [10000, 0.5], "pro": [1000000, 0.3], "ent": [None, 0.1]}


def test_version_match(client):
    r = client.get("/api/v1/pricing")
    assert r.headers["X-Pricing-Version"] == r.json["v"] == "2026-08-31"


def test_free_zero(client, shop):
    client.get("/api/v1/returns", headers=shop)
    r = client.get("/api/v1/usage/c1?tier=free", headers=shop)
    assert r.json["calls"] == 1
    assert r.json["cost_usd"] == r.json["total_usd"] == 0
    assert r.headers["X-Pricing-Version"] == r.json["v"]
    assert r.headers["Cache-Control"] == "no-store"


def test_overage_and_month_boundary(app, client, shop):
    with app.app_context():
        event = dict(customer_id="c1", billable=True, status=200, latency_ms=1, endpoint="GET /api/v1/returns")
        db.session.execute(db.insert(ApiEvent), [event] * 11000)
        db.session.add(ApiEvent(**event, created_at=utcnow().replace(day=1) - timedelta(days=1)))
        db.session.commit()
    r = client.get("/api/v1/usage/c1", headers=shop)
    assert r.json["calls"] == 11000 and r.json["cost_usd"] == 0.5
    for tier, fee in [("pro", 19), ("ent", 99)]:
        r = client.get(f"/api/v1/usage/c1?tier={tier}", headers=shop)
        assert r.json["cost_usd"] == 0 and r.json["total_usd"] == fee


def test_usage_rejects_unknown_tier_or_wrong_owner(client, shop):
    assert client.get("/api/v1/usage/c1?tier=vip", headers=shop).status_code == 400
    assert client.get("/api/v1/usage/c2", headers=shop).status_code == 403
