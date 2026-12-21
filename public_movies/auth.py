from flask import Blueprint, jsonify, request
from werkzeug.security import generate_password_hash

from .extensions import db
from .models import User

auth_bp = Blueprint("auth", __name__)


def _error(code: str, message: str, status: int):
    return jsonify({"code": code, "message": message}), status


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
