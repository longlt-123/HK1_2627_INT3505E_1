import time
from datetime import timedelta
from math import ceil

from flask import abort, g, request
from sqlalchemy import func

from models import ApiEvent, ReturnRequest, db, utcnow


def install_analytics(app):
    @app.before_request
    def start_timer():
        g.started = time.perf_counter()

    @app.after_request
    def record_event(response):
        if request.endpoint == "metrics" or request.path.startswith("/health"):
            return response
        # Store the route template, never a token, request body or raw URL.
        route = request.url_rule.rule if request.url_rule else "unknown"
        db.session.add(ApiEvent(
            endpoint=f"{request.method} {route}",
            customer_id=g.get("customer_id"),
            status=response.status_code,
            latency_ms=(time.perf_counter() - g.started) * 1000,
            billable=(request.blueprint == "returns" and request.method in {"GET", "POST", "PATCH"}
                      and 200 <= response.status_code < 300 and not g.get("replay")),
        ))
        db.session.commit()
        return response

    @app.get("/api/v1/admin/metrics")
    def metrics():
        if not g.is_admin:
            abort(403, "Cần khóa quản trị.")
        now = utcnow()
        today = now.replace(hour=0, minute=0, second=0, microsecond=0)
        month = now - timedelta(days=30)
        events = ApiEvent.query.filter(ApiEvent.created_at >= month)
        active = events.filter(ApiEvent.billable.is_(True))
        daily = events.filter(ApiEvent.created_at >= today)
        today_calls = daily.count()
        p99 = None
        if today_calls:
            rank = ceil(0.99 * today_calls)
            p99 = daily.with_entities(ApiEvent.latency_ms).order_by(
                ApiEvent.latency_ms
            ).offset(rank - 1).limit(1).scalar()
        # Only include cohorts that have had a full 24h to receive a decision.
        cohort = ReturnRequest.query.filter(
            ReturnRequest.created_at >= month - timedelta(days=1),
            ReturnRequest.created_at < now - timedelta(days=1),
        )
        within_day = cohort.filter(
            func.julianday(ReturnRequest.decided_at) - func.julianday(ReturnRequest.created_at) <= 1
        ).count()
        return {
            "today_calls": today_calls,
            "api_mau_30d": active.with_entities(ApiEvent.customer_id).distinct().count(),
            "p99_ms_today": round(p99, 3) if p99 is not None else None,
            "calls_30d": events.count(),
            "errors_5xx_30d": events.filter(ApiEvent.status >= 500).count(),
            "eligible_returns_30d": cohort.count(),
            "decided_in_24h_30d": within_day,
        }
