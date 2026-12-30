from flask import Blueprint, g, jsonify, request

from .auth import _error, require_auth
from .extensions import db
from .models import User

users_bp = Blueprint("users", __name__)

ALLOWED_PROFILE_FIELDS = {"display_name"}


def _public_profile(user: User) -> dict:
    return {
        "id": user.id,
        "email": user.email,
        "display_name": user.display_name,
        "created_at": user.created_at.isoformat() if user.created_at else None,
    }


@users_bp.route("/profile", methods=["GET"])
@require_auth
def get_profile():
    user = db.session.get(User, g.user_id)
    if user is None:
        return _error("NOT_FOUND", "User not found", 404)
    return jsonify(_public_profile(user)), 200


@users_bp.route("/profile", methods=["PATCH"])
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
