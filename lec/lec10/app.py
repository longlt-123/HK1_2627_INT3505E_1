import json
import os
import time
import uuid
from datetime import datetime, timezone

import redis
from flask import Flask, g, jsonify, request
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from flask_talisman import Talisman
from prometheus_client import CollectorRegistry
from prometheus_flask_exporter import PrometheusMetrics
from sqlalchemy import create_engine, insert, select, update
from sqlalchemy.exc import SQLAlchemyError
from werkzeug.middleware.proxy_fix import ProxyFix

from database import items, orders, seed
from social import body, client_key, error, protected, social_api


def create_app(settings=None):
    app = Flask(__name__)
    app.config.from_mapping(
        JWT_SECRET=os.environ.get("JWT_SECRET"), DATABASE_URL=os.environ.get("DATABASE_URL"),
        REDIS_URL=os.environ.get("REDIS_URL", "redis://redis:6379/0"),
        MAX_CONTENT_LENGTH=16 * 1024, RATELIMIT_HEADERS_ENABLED=True, DEBUG=False)
    app.config.update(settings or {})
    if not app.config["DATABASE_URL"] or len(app.config["JWT_SECRET"] or "") < 32:
        raise RuntimeError("Set DATABASE_URL and a JWT_SECRET of at least 32 characters")
    db = create_engine(app.config["DATABASE_URL"], pool_pre_ping=True, hide_parameters=True)
    app.extensions["db"] = db
    storage = app.config["REDIS_URL"]
    cache = redis.Redis.from_url(storage, socket_timeout=2, socket_connect_timeout=2) if storage.startswith("redis") else None
    # Only nginx is published. It overwrites both forwarded headers.
    app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1)
    # nginx enforces HTTPS. The internal Prometheus scrape uses HTTP.
    Talisman(app, force_https=False, frame_options="DENY",
             content_security_policy={"default-src": "'none'"})
    limiter = Limiter(get_remote_address, app=app, storage_uri=storage, default_limits=[])
    PrometheusMetrics(app, registry=CollectorRegistry(), group_by="endpoint",
                      excluded_paths=[r"^/(metrics|livez|healthz|health|readyz)$"],
                      buckets=(.01, .025, .05, .1, .25, .3, .5, 1, 2.5, 5))
    app.register_blueprint(social_api(limiter))

    @app.before_request
    def start_log():
        g.started = time.monotonic()

    @app.after_request
    def finish(response):
        request_id = uuid.uuid4().hex
        response.headers["X-Request-ID"] = request_id
        response.cache_control.no_store = True
        if request.path not in {"/metrics", "/livez", "/health", "/healthz", "/readyz"}:
            print(json.dumps(dict(time=datetime.now(timezone.utc).isoformat(),
                                  request_id=request_id, method=request.method,
                                  route=request.url_rule.rule if request.url_rule else "unmatched",
                                  status=response.status_code,
                                  duration_ms=round(1000 * (time.monotonic() - getattr(g, "started", time.monotonic())), 2))),
                  flush=True)
        return response

    @app.errorhandler(429)
    def limited(exc):
        return error("RATE_LIMITED", 429)

    @app.errorhandler(500)
    def internal(exc):
        return error("INTERNAL_ERROR", 500)

    @app.cli.command("init-db")
    def init_db():
        seed(db)

    @app.get("/livez")
    @app.get("/health")
    @app.get("/healthz")
    def live():
        return {"status": "ok"}

    @app.get("/readyz")
    def ready():
        try:
            with db.connect() as conn:
                conn.execute(select(orders.c.id).limit(1))
            if cache is not None:
                cache.ping()
        except (SQLAlchemyError, redis.RedisError):
            return {"status": "unavailable"}, 503
        return {"status": "ready"}

    @app.post("/items")
    @limiter.limit("10/minute", key_func=client_key)
    @protected
    def create_item():
        data, invalid = body({"name": (str, 64)})
        if invalid is not None:
            return invalid
        with db.begin() as conn:
            item_id = conn.scalar(insert(items).values(user_id=g.identity[0], **data).returning(items.c.id))
        return jsonify(id=item_id, **data), 201

    order_fields = {"name": (str, 64), "quantity": (int, 1000)}

    @app.post("/orders")
    @app.post("/api/orders")
    @limiter.limit("10/minute", key_func=client_key)
    @protected
    def create_order():
        data, invalid = body(order_fields)
        if invalid is not None:
            return invalid
        with db.begin() as conn:
            oid = conn.scalar(insert(orders).values(user_id=g.identity[0], **data).returning(orders.c.id))
        return jsonify(id=oid, **data), 201

    @app.route("/api/orders/<int:oid>", methods=["GET", "PATCH"])
    @limiter.limit("120/minute", key_func=client_key)
    @protected
    def order(oid):
        if oid > 2147483647:
            return error("ORDER_NOT_FOUND", 404)
        owned = (orders.c.id == oid, orders.c.user_id == g.identity[0])
        fields = (orders.c.id, orders.c.name, orders.c.quantity)
        query = select(*fields).where(*owned)
        if request.method == "PATCH":
            data, invalid = body(order_fields, required=set())
            if invalid is not None:
                return invalid
            query = update(orders).where(*owned).values(**data).returning(*fields)
        with db.begin() as conn:
            record = conn.execute(query).mappings().first()
            return jsonify(dict(record)) if record else error("ORDER_NOT_FOUND", 404)

    return app
