from datetime import datetime, timezone
from functools import wraps
from hashlib import sha256
import secrets
import time

import jwt
from flask import Blueprint, current_app, g, jsonify, request
from flask_limiter.util import get_remote_address
from sqlalchemy import delete, insert, select, update
from werkzeug.security import check_password_hash, generate_password_hash

from database import friends, posts, sessions, tokens, users

ISSUER = "lec10"
AUDIENCE = "social-api"
DUMMY_HASH = generate_password_hash(secrets.token_hex(32))


def error(code, status):
    messages = {
        "INVALID_REQUEST": "Dữ liệu không hợp lệ.",
        "INVALID_CREDENTIALS": "Thông tin đăng nhập không hợp lệ.",
        "INVALID_REFRESH_TOKEN": "Refresh token không hợp lệ.",
        "INVALID_ACCESS_TOKEN": "Access token không hợp lệ.",
        "INSUFFICIENT_SCOPE": "Thiếu quyền posts:read.",
        "WRITE_SCOPE_REQUIRED": "Thiếu quyền posts:write.",
        "POST_NOT_FOUND": "Không tìm thấy bài viết.",
        "ORDER_NOT_FOUND": "Không tìm thấy đơn hàng.",
        "UNSUPPORTED_MEDIA_TYPE": "Cần Content-Type application/json.",
        "RATE_LIMITED": "Vui lòng thử lại sau.",
        "INTERNAL_ERROR": "Lỗi máy chủ.",
    }
    response = jsonify(code=code, message=messages[code])
    response.status_code = status
    if status == 401:
        scheme = {"INVALID_CREDENTIALS": "Login", "INVALID_REFRESH_TOKEN": "RefreshToken",
                  "INVALID_ACCESS_TOKEN": "Bearer"}[code]
        response.headers["WWW-Authenticate"] = f'{scheme} realm="social-api"'
    return response


def body(fields, required=None):
    """Validate the entire JSON object. Integers exclude JSON booleans."""
    if request.mimetype != "application/json":
        return None, error("UNSUPPORTED_MEDIA_TYPE", 415)
    data = request.get_json(silent=True)
    required = set(fields) if required is None else required
    if (not isinstance(data, dict) or not data or data.keys() - fields.keys()
            or required - data.keys()):
        return None, error("INVALID_REQUEST", 400)
    for key, value in data.items():
        kind, limit = fields[key]
        if type(value) is not kind:
            return None, error("INVALID_REQUEST", 400)
        size = len(value) if kind is str else value
        if not 1 <= size <= limit:
            return None, error("INVALID_REQUEST", 400)
    return data, None


def engine():
    return current_app.extensions["db"]


def authenticate():
    if hasattr(g, "identity"):
        return g.identity
    g.identity = None
    scheme, _, raw = request.headers.get("Authorization", "").partition(" ")
    if scheme.lower() != "bearer" or not raw:
        return None
    try:
        claims = jwt.decode(raw, current_app.config["JWT_SECRET"], algorithms=["HS256"],
                            audience=AUDIENCE, issuer=ISSUER,
                            options={"require": ["sub", "exp", "sid", "scope"]})
        uid = int(claims["sub"])
        if not (0 < uid <= 2147483647 and isinstance(claims["sid"], str)
                and isinstance(claims["scope"], str)):
            return None
    except (jwt.PyJWTError, TypeError, ValueError):
        return None
    with engine().connect() as conn:
        row = conn.execute(select(users.c.scope).select_from(sessions.join(users)).where(
            sessions.c.id == claims["sid"], users.c.id == uid,
            users.c.active.is_(True), sessions.c.revoked.is_(False))).first()
    if row:
        g.identity = (uid, set(claims["scope"].split()) & set(row.scope.split()))
    return g.identity


def client_key():
    identity = authenticate()
    return f"u:{identity[0]}" if identity else f"ip:{get_remote_address()}"


def protected(handler):
    @wraps(handler)
    def wrapped(*args, **kwargs):
        if authenticate() is None:
            return error("INVALID_ACCESS_TOKEN", 401)
        return handler(*args, **kwargs)
    return wrapped


def issue(conn, uid, sid, scope):
    now = int(time.time())
    raw = secrets.token_urlsafe(48)
    conn.execute(insert(tokens).values(digest=sha256(raw.encode()).hexdigest(),
                                       session_id=sid, expires=now + 604800))
    access = jwt.encode(dict(sub=str(uid), sid=sid, scope=scope, iss=ISSUER,
                             aud=AUDIENCE, iat=now, exp=now + 900, jti=secrets.token_hex(16)),
                        current_app.config["JWT_SECRET"], algorithm="HS256")
    response = jsonify(access_token=access, refresh_token=raw, token_type="Bearer",
                       expires_in=900, refresh_expires_in=604800, scope=scope)
    response.headers["Pragma"] = "no-cache"
    return response


def social_api(limiter):
    api = Blueprint("social", __name__)

    @api.post("/auth/login")
    @limiter.limit("5/minute;20/hour", key_func=get_remote_address)
    def login():
        data, invalid = body({"username": (str, 100), "password": (str, 1024)})
        if invalid is not None:
            return invalid
        with engine().begin() as conn:
            user = conn.execute(select(users).where(users.c.username == data["username"])).first()
            matches = check_password_hash(user.password_hash if user else DUMMY_HASH, data["password"])
            if not matches or not user or not user.active:
                return error("INVALID_CREDENTIALS", 401)
            sid = secrets.token_hex(24)
            conn.execute(insert(sessions).values(id=sid, user_id=user.id, scope=user.scope))
            return issue(conn, user.id, sid, user.scope)

    @api.post("/auth/refresh")
    @limiter.limit("20/minute", key_func=get_remote_address)
    def refresh():
        data, invalid = body({"refresh_token": (str, 2048)})
        if invalid is not None:
            return invalid
        digest = sha256(data["refresh_token"].encode()).hexdigest()
        with engine().begin() as conn:
            sid = conn.scalar(select(tokens.c.session_id).where(tokens.c.digest == digest))
            if sid is None:
                return error("INVALID_REFRESH_TOKEN", 401)
            # Serialize all rotations/replays for this family in PostgreSQL.
            session = conn.execute(select(sessions).where(sessions.c.id == sid).with_for_update()).one()
            token = conn.execute(select(tokens).where(tokens.c.digest == digest)).one()
            if token.used:
                conn.execute(update(sessions).where(sessions.c.id == sid).values(revoked=True))
                return error("INVALID_REFRESH_TOKEN", 401)
            user = conn.execute(select(users).where(users.c.id == session.user_id)).one()
            if session.revoked or not user.active or token.expires <= int(time.time()):
                return error("INVALID_REFRESH_TOKEN", 401)
            conn.execute(update(tokens).where(tokens.c.digest == digest).values(used=True))
            scope = " ".join(sorted(set(user.scope.split()) & set(session.scope.split())))
            conn.execute(update(sessions).where(sessions.c.id == sid).values(scope=scope))
            return issue(conn, user.id, sid, scope)

    @api.get("/posts/<post_id>")
    @limiter.limit("120/minute", key_func=client_key)
    @protected
    def get_post(post_id):
        uid, scope = g.identity
        if "posts:read" not in scope:
            return error("INSUFFICIENT_SCOPE", 403)
        if not post_id.isascii() or not post_id.isdigit() or len(post_id) > 19 or not 0 < int(post_id) < 2**63:
            return error("INVALID_REQUEST", 400)
        with engine().connect() as conn:
            post = conn.execute(select(posts).where(posts.c.id == int(post_id))).first()
            allowed = post and (post.author_id == uid or post.visibility == "public")
            if post and not allowed and post.visibility == "friends":
                a, b = sorted((uid, post.author_id))
                allowed = conn.scalar(select(friends.c.a).where(friends.c.a == a, friends.c.b == b))
            if not allowed:
                return error("POST_NOT_FOUND", 404)
            stamp = post.created_at
            return jsonify(id=post.id, author_id=post.author_id, content=post.content,
                           visibility=post.visibility, created_at=stamp.replace(tzinfo=timezone.utc).isoformat()
                           if stamp.tzinfo is None else stamp.isoformat())

    # Homework extends the three lec06 operations with author-only mutations.
    @api.post("/posts")
    @api.route("/posts/<int:pid>", methods=["PATCH", "DELETE"])
    @limiter.limit("30/minute", key_func=client_key)
    @protected
    def write_post(pid=None):
        uid, scope = g.identity
        if "posts:write" not in scope:
            return error("WRITE_SCOPE_REQUIRED", 403)
        if pid is not None and not 0 < pid <= 2147483647:
            return error("INVALID_REQUEST", 400)
        owned = (posts.c.id == pid, posts.c.author_id == uid)
        if request.method == "DELETE":
            with engine().begin() as conn:
                removed = conn.execute(delete(posts).where(*owned)).rowcount
            return ("", 204) if removed else error("POST_NOT_FOUND", 404)
        fields = {"content": (str, 2000), "visibility": (str, 7)}
        data, invalid = body(fields, required=None if pid is None else set())
        if invalid is not None:
            return invalid
        if "visibility" in data and data["visibility"] not in {"public", "friends", "private"}:
            return error("INVALID_REQUEST", 400)
        if pid is None:
            query = insert(posts).values(author_id=uid, created_at=datetime.now(timezone.utc), **data)
        else:
            query = update(posts).where(*owned).values(**data)
        with engine().begin() as conn:
            changed = conn.scalar(query.returning(posts.c.id))
        return (jsonify(id=changed), 201 if pid is None else 200) if changed else error("POST_NOT_FOUND", 404)

    return api
