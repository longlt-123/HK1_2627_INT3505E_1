from datetime import datetime, timezone

from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()


def utcnow():
    # SQLite stores naive datetimes. Use UTC for every timestamp and cutoff.
    return datetime.now(timezone.utc).replace(tzinfo=None)


class ReturnRequest(db.Model):
    __tablename__ = "returns"
    __table_args__ = (db.UniqueConstraint("customer_id", "order_id", "sku"),)

    id = db.Column(db.Integer, primary_key=True)
    customer_id = db.Column(db.String(64), nullable=False)
    order_id = db.Column(db.String(64), nullable=False)
    sku = db.Column(db.String(64), nullable=False)
    reason = db.Column(db.String(32), nullable=False)
    status = db.Column(db.String(12), nullable=False, default="pending")
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)
    decided_at = db.Column(db.DateTime)

    def to_dict(self):
        return {
            "id": self.id,
            "order_id": self.order_id,
            "sku": self.sku,
            "reason": self.reason,
            "status": self.status,
            "created_at": self.created_at.isoformat() + "Z",
            "decided_at": self.decided_at.isoformat() + "Z" if self.decided_at else None,
        }


class ApiEvent(db.Model):
    __tablename__ = "api_events"

    id = db.Column(db.Integer, primary_key=True)
    customer_id = db.Column(db.String(64), index=True)
    endpoint = db.Column(db.String(128), nullable=False)
    status = db.Column(db.Integer, nullable=False)
    latency_ms = db.Column(db.Float, nullable=False)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow, index=True)
    billable = db.Column(db.Boolean, nullable=False, default=False)
