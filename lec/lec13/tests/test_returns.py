import pytest

from app import create_app
from models import db

URL = "/api/v1/returns"


def test_persistence_across_restart(tmp_path, order, shop, admin):
    config = {"SQLALCHEMY_DATABASE_URI": "sqlite:///" + (tmp_path / "shop.db").as_posix(),
              "API_KEYS": {"sk_test_c1": "c1"}, "ADMIN_KEY": "sk_test_admin", "TESTING": True}
    first = create_app(config)
    ticket = first.test_client().post(URL, headers=shop, json=order)
    with first.app_context():
        db.engine.dispose()
    second = create_app(config)
    client = second.test_client()
    assert client.get("/api/v1/admin/metrics", headers=admin).json["api_mau_30d"] == 1
    assert client.get(ticket.headers["Location"], headers=shop).json == ticket.json
    with second.app_context():
        db.engine.dispose()


def test_unknown_and_out_of_range_id(client, shop):
    for return_id in (42, 2**63):
        r = client.get(f"{URL}/{return_id}", headers=shop)
        assert r.status_code == 404 and r.headers["Cache-Control"] == "no-store"


@pytest.mark.parametrize("headers", [{}, {"X-API-Key": "wrong"}, {"X-Customer-Id": "c1"}])
def test_auth_fail(client, headers):
    r = client.get(URL, headers=headers)
    assert r.status_code == 401
    assert r.json["error"]["code"] == "unauthorized"


def test_create_read_list_decide(client, shop, order):
    r = client.post(URL, json=order, headers=shop)
    assert r.status_code == 201 and r.json["status"] == "pending"
    location = r.headers["Location"]
    assert client.get(location, headers=shop).json == r.json
    assert client.get(URL, headers=shop).json == {"items": [r.json], "total": 1, "page": 1}
    decision = client.patch(location, headers=shop, json={"status": "approved"})
    assert decision.json["status"] == "approved" and decision.json["decided_at"]
    assert client.patch(location, headers=shop, json={"status": "approved"}).json == decision.json
    assert client.patch(location, headers=shop, json={"status": "rejected"}).status_code == 409
    assert client.get("/api/v1/usage/c1", headers=shop).json["calls"] == 4


def test_isolate_stores(client, order, shop):
    r = client.post(URL, json=order, headers=shop)
    other = {"X-API-Key": "sk_test_c2", "X-Customer-Id": "c1"}
    assert client.get(URL, headers=other).json["total"] == 0
    assert client.get(r.headers["Location"], headers=other).status_code == 404
    assert client.patch(r.headers["Location"], headers=other, json={"status": "approved"}).status_code == 404
    assert client.post(URL, json=order, headers=other).status_code == 201


def test_retry_does_not_duplicate_or_double_bill(client, order, shop):
    first = client.post(URL, json=order, headers=shop)
    replay = client.post(URL, json=order, headers=shop)
    assert replay.status_code == 200 and replay.json == first.json
    conflict = client.post(URL, json={**order, "reason": "damaged"}, headers=shop)
    assert conflict.status_code == 409
    assert client.get("/api/v1/usage/c1", headers=shop).json["calls"] == 1


@pytest.mark.parametrize("change", [{"sku": ""}, {"reason": "?"}, {"order_id": 1}, {"email": "x"}])
def test_validation(client, shop, order, change):
    r = client.post(URL, json={**order, **change}, headers=shop)
    assert r.status_code == 400 and "message" in r.json["error"]


def test_rate_limit_is_shared_across_routes_and_separate_by_shop(shop):
    app = create_app({"TESTING": True, "SQLALCHEMY_DATABASE_URI": "sqlite://",
                      "RATE_LIMIT": "2 per minute", "API_KEYS": {"sk_test_c1": "c1", "sk_test_c2": "c2"}})
    c = app.test_client()
    assert c.get(URL, headers=shop).headers["X-RateLimit-Remaining"] == "1"
    assert c.get("/api/v1/usage/c1", headers=shop).headers["X-RateLimit-Remaining"] == "0"
    r = c.get(URL, headers=shop)
    assert r.status_code == 429 and r.headers["X-RateLimit-Remaining"] == "0"
    assert "Retry-After" in r.headers
    assert c.get(URL, headers={"X-API-Key": "sk_test_c2"}).status_code == 200
