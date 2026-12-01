import secrets
import time

import jwt
import pytest
from sqlalchemy import update

from app import create_app
from database import seed, users

PW = "demo-test-password"


@pytest.fixture
def api(tmp_path, monkeypatch):
    monkeypatch.setenv("DEMO_PASSWORD", PW)
    app = create_app(dict(TESTING=True, DATABASE_URL=f"sqlite:///{tmp_path / 'test.db'}",
                          REDIS_URL="memory://", JWT_SECRET=secrets.token_hex(32)))
    seed(app.extensions["db"])
    return app


def login(client, username="alice"):
    response = client.post("/auth/login", json={"username": username, "password": PW})
    assert response.status_code == 200
    return response.json


def bearer(pair):
    return {"Authorization": "Bearer " + pair["access_token"]}


def test_health_and_metrics(api):
    c = api.test_client()
    assert all(c.get(p).status_code == 200 for p in ["/healthz", "/livez", "/readyz"])
    c.get("/posts/42")
    metrics = c.get("/metrics").data
    assert b"flask_http_request_duration_seconds_bucket" in metrics
    assert b'endpoint="social.get_post"' in metrics


def test_social_contract_and_rotation(api):
    c = api.test_client()
    pair = login(c)
    assert set(pair) == {"access_token", "refresh_token", "expires_in", "refresh_expires_in", "scope", "token_type"}
    assert (pair["expires_in"], pair["refresh_expires_in"], pair["token_type"]) == (900, 604800, "Bearer")
    post = c.get("/posts/44", headers=bearer(pair)).json
    assert set(post) == {"id", "author_id", "content", "visibility", "created_at"}
    assert post["visibility"] == "private"
    def rotate(pair):
        return c.post("/auth/refresh", json={"refresh_token": pair["refresh_token"]})
    fresh = rotate(pair)
    assert fresh.status_code == 200 and fresh.json["refresh_token"] != pair["refresh_token"]
    assert fresh.headers["Pragma"] == "no-cache"
    assert rotate(pair).status_code == rotate(fresh.json).status_code == 401
    assert c.get("/posts/42", headers=bearer(fresh.json)).status_code == 401


def test_visibility_scope_and_order_ownership(api):
    c = api.test_client()
    alice, bob, linh, guest = (bearer(login(c, n)) for n in ("alice", "bob", "linh", "guest"))
    assert c.get("/posts/43", headers=bob).status_code == 200
    assert c.get("/posts/43", headers=linh).status_code == 404
    assert c.get("/posts/42", headers=guest).status_code == 403
    denied = c.get("/posts/44", headers=bob)
    assert denied.status_code == 404 and denied.json == c.get("/posts/999", headers=bob).json
    r = c.post("/api/orders", headers=alice, json={"name": "book", "quantity": 1})
    assert r.status_code == 201
    path = "/api/orders/" + str(r.json["id"])
    assert c.patch(path, headers=bob, json={"quantity": 3}).status_code == 404
    assert c.get(path, headers=bob).status_code == 404
    assert c.patch(path, headers=alice, json={"quantity": 2}).json["quantity"] == 2
    assert c.get(path, headers=alice).json["quantity"] == 2


def test_validation_headers_and_rate(api):
    c = api.test_client()
    assert c.post("/auth/login", data="oops").status_code == 415
    assert c.post("/auth/login", json={"scope": "posts:read"}).status_code == 400
    assert c.post("/auth/login", json={"username": "absent", "password": "x"}).status_code == 401
    auth = bearer(login(c))
    assert c.get("/posts/0", headers=auth).status_code == 400
    assert c.post("/orders", json={"name": "x", "quantity": True}, headers=auth).status_code == 400
    assert c.post("/items", json={"name": "x"*65}, headers=auth).status_code == 400
    for i in range(9):
        r = c.post("/items", base_url="https://localhost", headers=auth, json={"name": "book"})
        assert r.status_code == 201 and r.json["id"] == i + 1
    assert "no-store" in r.headers["Cache-Control"] and "max-age=" in r.headers["Strict-Transport-Security"]
    assert r.headers["X-Content-Type-Options"] == "nosniff"
    assert "default-src 'none'" in r.headers["Content-Security-Policy"]
    limited = c.post("/items", headers=auth, json={"name": "book"})
    assert limited.status_code == 429 and int(limited.headers["Retry-After"]) >= 0


def test_jwt_and_account_state(api):
    c = api.test_client()
    pair = login(c)
    claims = jwt.decode(pair["access_token"], options={"verify_signature": False})
    secret = api.config["JWT_SECRET"]
    for override, key in [({"exp": int(time.time())-1}, secret), ({"iss": "other"}, secret),
                          ({"aud": "other"}, secret), ({}, secrets.token_hex(32))]:
        raw = jwt.encode({**claims, **override}, key, algorithm="HS256")
        r = c.get("/posts/42", headers={"Authorization": "Bearer " + raw})
        assert r.status_code == 401 and r.headers["WWW-Authenticate"].startswith("Bearer")
    with api.extensions["db"].begin() as conn:
        conn.execute(update(users).where(users.c.username == "alice").values(active=False))
    assert c.get("/posts/42", headers=bearer(pair)).status_code == 401
    assert c.post("/auth/refresh", json={"refresh_token": pair["refresh_token"]}).status_code == 401


def test_homework_crud(api):
    c = api.test_client()
    alice, bob = (bearer(login(c, n)) for n in ("alice", "bob"))
    r = c.post("/posts", headers=alice, json={"content": "hello", "visibility": "public"})
    assert r.status_code == 201
    path = f"/posts/{r.json['id']}"
    assert c.get(path, headers=bob).json["content"] == "hello"
    assert c.patch(path, headers=bob, json={"content": "edit"}).status_code == 404
    assert c.delete(path, headers=bob).status_code == 404
    assert c.patch(path, headers=alice, json={"visibility": "private"}).status_code == 200
    assert c.get(path, headers=bob).status_code == 404
    assert c.delete(path, headers=alice).status_code == 204
    assert c.get(path, headers=alice).status_code == 404
