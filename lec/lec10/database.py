from datetime import datetime, timezone
from os import environ

from sqlalchemy import Boolean, Column, DateTime, ForeignKey, Integer, String, Table
from sqlalchemy import MetaData, insert, select, text
from werkzeug.security import generate_password_hash

schema = MetaData()
users = Table("accounts", schema,
              Column("id", Integer, primary_key=True),
              Column("username", String(100), nullable=False, unique=True),
              Column("password_hash", String, nullable=False),
              Column("scope", String, nullable=False),
              Column("active", Boolean, nullable=False, default=True))
sessions = Table("sessions", schema,
                 Column("id", String, primary_key=True),
                 Column("user_id", ForeignKey("accounts.id"), nullable=False),
                 Column("scope", String, nullable=False),
                 Column("revoked", Boolean, nullable=False, default=False))
tokens = Table("refresh_tokens", schema,
               Column("digest", String(64), primary_key=True),
               Column("session_id", ForeignKey("sessions.id"), nullable=False),
               Column("expires", Integer, nullable=False),
               Column("used", Boolean, nullable=False, default=False))
posts = Table("posts", schema,
              Column("id", Integer, primary_key=True),
              Column("author_id", ForeignKey("accounts.id"), nullable=False),
              Column("visibility", String, nullable=False),
              Column("content", String, nullable=False),
              Column("created_at", DateTime(timezone=True), nullable=False))
friends = Table("accepted_friends", schema,
                Column("a", ForeignKey("accounts.id"), primary_key=True),
                Column("b", ForeignKey("accounts.id"), primary_key=True))
items = Table("items", schema,
              Column("id", Integer, primary_key=True),
              Column("user_id", ForeignKey("accounts.id"), nullable=False),
              Column("name", String(64), nullable=False))
orders = Table("orders", schema,
               Column("id", Integer, primary_key=True),
               Column("user_id", ForeignKey("accounts.id"), nullable=False),
               Column("name", String(64), nullable=False),
               Column("quantity", Integer, nullable=False))


def seed(engine):
    """Run once per deployment, before starting any web worker."""
    schema.create_all(engine)
    with engine.begin() as conn:
        if conn.scalar(select(users.c.id).limit(1)) is not None:
            return
        for uid, name, scope in [(7, "alice", "posts:read posts:write"), (8, "bob", "posts:read posts:write"),
                                 (9, "linh", "posts:read"), (10, "guest", "")]:
            conn.execute(insert(users).values(
                id=uid, username=name, password_hash=generate_password_hash(
                    environ["DEMO_PASSWORD"]), scope=scope))
        conn.execute(insert(friends).values(a=7, b=8))
        for pid, visibility in [(42, "public"), (43, "friends"), (44, "private")]:
            conn.execute(insert(posts).values(
                id=pid, author_id=7, content="Xin chào!", visibility=visibility,
                created_at=datetime.now(timezone.utc)))
        if engine.dialect.name == "postgresql":
            conn.execute(text("SELECT setval(pg_get_serial_sequence('posts','id'), max(id)) FROM posts"))
