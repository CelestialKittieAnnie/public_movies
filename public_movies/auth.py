from datetime import datetime, timedelta, timezone
from functools import wraps

import jwt
from flask import Blueprint, current_app, g, jsonify, request
from werkzeug.security import check_password_hash, generate_password_hash

from .extensions import db
from .models import User

auth_bp = Blueprint("auth", __name__)


def _error(code: str, message: str, status: int, errors=None):
    payload = {"code": code, "message": message}
    if errors:
        payload["errors"] = errors
    return jsonify(payload), status


def require_auth(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        auth_header = request.headers.get("Authorization", "")
        if not auth_header.startswith("Bearer "):
            return _error("UNAUTHORIZED", "Missing or invalid Authorization header", 401)

        token = auth_header[len("Bearer "):].strip()
        if not token:
            return _error("UNAUTHORIZED", "Missing bearer token", 401)

        secret = current_app.config["JWT_SECRET"]
        try:
            payload = jwt.decode(
                token,
                secret,
                algorithms=["HS256"],
                options={"require": ["exp", "sub"]},
            )
            g.user_id = int(payload["sub"])
            g.user_role = payload.get("role")
        except jwt.ExpiredSignatureError:
            return _error("UNAUTHORIZED", "Token has expired", 401)
        except (jwt.InvalidTokenError, ValueError, TypeError):
            return _error("UNAUTHORIZED", "Invalid token", 401)

        return fn(*args, **kwargs)

    return wrapper


@auth_bp.route("/register", methods=["POST"])
def register():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return _error("BAD_REQUEST", "Invalid JSON body", 400)

    email = data.get("email")
    if email is None:
        return _error("BAD_REQUEST", "Email is required", 400)
    if not isinstance(email, str):
        return _error("BAD_REQUEST", "Email must be a string", 400)
    email = email.strip().lower()
    if not email:
        return _error("BAD_REQUEST", "Email cannot be empty", 400)
    if len(email) < 3 or len(email) > 255 or "@" not in email or "." not in email.split("@")[-1]:
        return _error("BAD_REQUEST", "Email must be a valid email address (3-255 chars)", 400)

    password = data.get("password")
    if password is None:
        return _error("BAD_REQUEST", "Password is required", 400)
    if not isinstance(password, str):
        return _error("BAD_REQUEST", "Password must be a string", 400)
    if not password.strip():
        return _error("BAD_REQUEST", "Password cannot be empty", 400)
    if len(password) < 8 or len(password) > 128:
        return _error("BAD_REQUEST", "Password must be between 8 and 128 characters", 400)

    if User.query.filter_by(email=email).first() is not None:
        return _error("EMAIL_CONFLICT", "Email already exists", 409)

    user = User(
        email=email,
        password_hash=generate_password_hash(password),
    )
    db.session.add(user)
    db.session.commit()

    return jsonify({
        "id": user.id,
        "email": user.email,
        "created_at": user.created_at.isoformat() if user.created_at else None,
    }), 201


@auth_bp.route("/login", methods=["POST"])
def login():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return _error("BAD_REQUEST", "Invalid JSON body", 400)

    email = data.get("email")
    password = data.get("password")
    if not isinstance(email, str) or not isinstance(password, str):
        return _error("UNAUTHORIZED", "Invalid credentials", 401)

    email = email.strip().lower()
    user = User.query.filter_by(email=email).first()
    if user is None or not check_password_hash(user.password_hash, password):
        return _error("UNAUTHORIZED", "Invalid credentials", 401)

    secret = current_app.config["JWT_SECRET"]
    lifetime = current_app.config["JWT_LIFETIME_SECONDS"]
    exp = int((datetime.now(timezone.utc) + timedelta(seconds=lifetime)).timestamp())

    payload = {
        "sub": str(user.id),
        "role": user.role,
        "exp": exp,
    }
    token = jwt.encode(payload, secret, algorithm="HS256")
    return jsonify({"access_token": token}), 200


@auth_bp.route("/me", methods=["GET"])
@require_auth
def me():
    return jsonify({"user_id": g.user_id, "role": g.user_role}), 200


ALLOWED_PROFILE_FIELDS = {"display_name"}


def _public_profile(user: User) -> dict:
    return {
        "id": user.id,
        "email": user.email,
        "display_name": user.display_name,
        "created_at": user.created_at.isoformat() if user.created_at else None,
    }


@auth_bp.route("/profile", methods=["GET"])
@require_auth
def get_profile():
    user = db.session.get(User, g.user_id)
    if user is None:
        return _error("NOT_FOUND", "User not found", 404)
    return jsonify(_public_profile(user)), 200


@auth_bp.route("/profile", methods=["PATCH"])
@require_auth
def update_profile():
    user = db.session.get(User, g.user_id)
    if user is None:
        return _error("NOT_FOUND", "User not found", 404)

    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return _error("BAD_REQUEST", "Invalid JSON body", 400)

    if "display_name" in data:
        display_name = data["display_name"]
        if not isinstance(display_name, str):
            return _error("BAD_REQUEST", "display_name must be a string", 400)
        display_name = display_name.strip()
        if not display_name or len(display_name) > 100:
            return _error("BAD_REQUEST", "display_name must be between 1 and 100 characters", 400)
        user.display_name = display_name

    # Any fields outside ALLOWED_PROFILE_FIELDS (e.g. id, email, role, password_hash) are ignored.
    db.session.commit()
    return jsonify(_public_profile(user)), 200


@auth_bp.route("/admin-test", methods=["GET"])
@require_auth
def admin_test():
    user = db.session.get(User, g.user_id)
    if user is None or user.role != "admin":
        return _error("FORBIDDEN", "Admin access required", 403)
    return jsonify({"ok": True}), 200
