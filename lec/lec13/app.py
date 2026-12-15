import os
import re

from flask import Blueprint, Flask, abort, g, jsonify, request, url_for
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from sqlalchemy.dialects.sqlite import insert
from werkzeug.exceptions import HTTPException

from analytics import install_analytics
from models import ReturnRequest, db, utcnow
from pricing import pricing

returns = Blueprint("returns", __name__)
REASONS = ("wrong_size", "damaged", "wrong_item", "other")


def json_fields(*fields):
    body = request.get_json(silent=True)
    if not isinstance(body, dict) or set(body) != set(fields):
        abort(400, "Cần JSON với đúng các trường " + ", ".join(fields))
    return body


@returns.get("/returns")
def list_returns():
    page = request.args.get("page", "1")
    if not re.fullmatch(r"[1-9][0-9]{0,6}", page):
        abort(400, "page phải là số nguyên từ 1 đến 9999999.")
    query = ReturnRequest.query.filter_by(customer_id=g.customer_id)
    rows = query.order_by(ReturnRequest.id.desc()).offset((int(page) - 1) * 20).limit(20)
    return jsonify(items=[row.to_dict() for row in rows], page=int(page), total=query.count())


@returns.post("/returns")
def create_return():
    data = json_fields("order_id", "sku", "reason")
    for field in ("order_id", "sku"):
        if not isinstance(data[field], str) or not re.fullmatch(r"[A-Za-z0-9_.-]{1,64}", data[field]):
            abort(400, f"{field} chỉ nhận 1–64 ký tự A-Z, a-z, 0-9, _, . hoặc -.")
    if data["reason"] not in REASONS:
        abort(400, "reason phải là " + ", ".join(REASONS))
    # A retry can race the original request. Enforce uniqueness in SQLite.
    key = dict(customer_id=g.customer_id, order_id=data["order_id"], sku=data["sku"])
    result = db.session.execute(
        insert(ReturnRequest).values(**key, reason=data["reason"]).on_conflict_do_nothing()
    )
    g.replay = result.rowcount == 0
    row = ReturnRequest.query.filter_by(**key).one()
    if row.reason != data["reason"]:
        db.session.rollback()
        abort(409, "Mặt hàng này đã có phiếu với lý do khác.")
    payload = row.to_dict()
    db.session.commit()
    return jsonify(payload), 200 if g.replay else 201, {
        "Location": url_for("returns.get_return", return_id=payload["id"])
    }


def owned_return(return_id):
    if return_id > 2**63 - 1:  # SQLite INTEGER is signed 64-bit.
        abort(404)
    return ReturnRequest.query.filter_by(id=return_id, customer_id=g.customer_id)


@returns.get("/returns/<int:return_id>")
def get_return(return_id):
    return owned_return(return_id).first_or_404().to_dict()


@returns.patch("/returns/<int:return_id>")
def decide_return(return_id):
    status = json_fields("status")["status"]
    if status not in ("approved", "rejected"):
        abort(400, "Chọn approved hoặc rejected.")
    query = owned_return(return_id)
    changed = query.filter_by(status="pending").update(
        {"status": status, "decided_at": utcnow()}
    )
    db.session.commit()
    row = query.first_or_404()
    if row.status != status:
        abort(409, "Phiếu đã có quyết định khác.")
    g.replay = not changed
    return row.to_dict()


def create_app(config=None):
    app = Flask(__name__, static_folder=None)
    app.config.from_mapping(
        SQLALCHEMY_DATABASE_URI="sqlite:///returns.db",
        MAX_CONTENT_LENGTH=4096,
        API_KEYS={os.getenv("SHOP_KEY", "sk_test_c1"): "c1",
                  os.getenv("SECOND_SHOP_KEY", "sk_test_c2"): "c2"},
        ADMIN_KEY=os.getenv("ADMIN_KEY", "sk_test_admin"),
        RATE_LIMIT="60 per minute",
    )
    if config:
        app.config.update(config)
    db.init_app(app)
    with app.app_context():
        db.create_all()

    install_analytics(app)
    app.register_blueprint(pricing, url_prefix="/api/v1")
    app.register_blueprint(returns, url_prefix="/api/v1")

    @app.before_request
    def identify():
        key = request.headers.get("X-API-Key")
        g.customer_id = app.config["API_KEYS"].get(key)
        g.is_admin = bool(key) and key == app.config["ADMIN_KEY"]

    Limiter(
        key_func=lambda: g.customer_id or ("admin" if g.is_admin else get_remote_address()),
        app=app, storage_uri="memory://", headers_enabled=True,
        application_limits=[app.config["RATE_LIMIT"]],
        application_limits_exempt_when=lambda: request.endpoint == "pricing.catalog",
    )

    @app.before_request
    def authenticate():
        if request.endpoint and request.endpoint != "pricing.catalog":
            if not g.customer_id and not g.is_admin:
                abort(401, "Thiếu hoặc sai X-API-Key.")
            if request.blueprint == "returns" and not g.customer_id:
                abort(403, "Dùng khóa cửa hàng để thao tác với phiếu.")

    @app.after_request
    def private_by_default(response):
        response.headers.setdefault("Cache-Control", "no-store")
        return response

    @app.errorhandler(HTTPException)
    def http_error(exc):
        response = exc.get_response()
        response.data = app.json.dumps({
            "error": {"code": exc.name.lower().replace(" ", "_"), "message": exc.description}
        })
        response.content_type = "application/json"
        return response

    return app


if __name__ == "__main__":
    create_app().run(port=5000)
