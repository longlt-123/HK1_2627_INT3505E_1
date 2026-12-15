from flask import Blueprint, abort, g, jsonify, request

from models import ApiEvent, utcnow

pricing = Blueprint("pricing", __name__)
VERSION = "2026-08-31"  # Bump on every change to quota, rate or base fee.
# (included calls per month, USD per 1,000 extra calls)
TIERS = {"free": (10_000, 0.50), "pro": (1_000_000, 0.30), "ent": (None, 0.10)}
MONTHLY_USD = {"free": 0, "pro": 19, "ent": 99}


@pricing.after_request
def pricing_headers(response):
    response.headers["X-Pricing-Version"] = VERSION
    response.headers["Cache-Control"] = (
        "public, max-age=60" if request.endpoint == "pricing.catalog" and response.status_code == 200
        else "no-store"
    )
    return response


@pricing.get("/pricing")
def catalog():
    return jsonify(v=VERSION, tiers=TIERS, monthly_usd=MONTHLY_USD)


@pricing.get("/usage/<cid>")
def usage(cid):
    if g.customer_id != cid and not g.is_admin:
        abort(403, "Chỉ được xem chi phí của cửa hàng mình.")
    tier = request.args.get("tier", "free")
    if tier not in TIERS:
        abort(400, "Chọn tier free, pro hoặc ent.")
    start = utcnow().replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    calls = ApiEvent.query.filter_by(customer_id=cid, billable=True).filter(
        ApiEvent.created_at >= start
    ).count()
    quota, rate = TIERS[tier]
    extra = 0 if quota is None else max(0, calls - quota)
    cost = round(extra * rate / 1000, 4)
    return jsonify(cid=cid, tier=tier, month=start.strftime("%Y-%m"), calls=calls,
                   cost_usd=cost, total_usd=round(MONTHLY_USD[tier] + cost, 4), v=VERSION)
