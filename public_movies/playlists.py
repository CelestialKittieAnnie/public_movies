import math

from flask import Blueprint, g, jsonify, request

from .auth import _error, require_auth
from .extensions import db
from .models import Playlist

playlists_bp = Blueprint("playlists", __name__)

DEFAULT_PAGE = 1
DEFAULT_PER_PAGE = 10
MAX_PER_PAGE = 50


def _serialize_playlist(playlist: Playlist) -> dict:
    return {
        "id": playlist.id,
        "name": playlist.name,
        "description": playlist.description,
        "is_public": bool(playlist.is_public),
        "user_id": playlist.user_id,
        "created_at": playlist.created_at.isoformat() if playlist.created_at else None,
    }


def _get_owned_playlist(playlist_id: int):
    playlist = db.session.get(Playlist, playlist_id)
    if playlist is None:
        return None, _error("NOT_FOUND", "Playlist not found", 404)
    if playlist.user_id != g.user_id:
        return None, _error("FORBIDDEN", "You do not have permission to access this playlist", 403)
    return playlist, None


def _validate_playlist_payload(data, partial: bool = False):
    if not isinstance(data, dict):
        return None, _error("BAD_REQUEST", "Invalid JSON body", 400)

    if partial and not any(field in data for field in ("name", "description", "is_public")):
        return None, _error("BAD_REQUEST", "Provide at least one updatable field", 400)

    errors = {}
    cleaned = {}

    if not partial or "name" in data:
        name = data.get("name")
        if name is None or not isinstance(name, str):
            errors["name"] = ["name is required and must be a string"]
        else:
            name = name.strip()
            if not name or len(name) > 120:
                errors["name"] = ["name must be between 1 and 120 characters"]
            else:
                cleaned["name"] = name

    if "description" in data:
        description = data["description"]
        if description is not None:
            if not isinstance(description, str) or len(description) > 500:
                errors["description"] = ["description must be a string up to 500 characters"]
            else:
                cleaned["description"] = description.strip()
        else:
            cleaned["description"] = None

    if not partial or "is_public" in data:
        is_public = data.get("is_public", False) if not partial else data["is_public"]
        if not isinstance(is_public, bool):
            errors["is_public"] = ["is_public must be a boolean"]
        else:
            cleaned["is_public"] = is_public

    if errors:
        return None, _error("BAD_REQUEST", "Invalid playlist data", 400, errors)

    return cleaned, None


@playlists_bp.route("", methods=["POST"])
@require_auth
def create_playlist():
    cleaned, err = _validate_playlist_payload(request.get_json(silent=True), partial=False)
    if err is not None:
        return err

    # Ownership is always derived from the verified JWT (g.user_id), never from client input.
    playlist = Playlist(
        name=cleaned["name"],
        description=cleaned.get("description"),
        is_public=cleaned["is_public"],
        user_id=g.user_id,
    )
    db.session.add(playlist)
    db.session.commit()

    return jsonify(_serialize_playlist(playlist)), 201


def _parse_pagination_params(args):
    errors = {}

    raw_page = args.get("page")
    if raw_page is None:
        page = DEFAULT_PAGE
    else:
        try:
            if "_" in raw_page or raw_page.strip() != raw_page:
                raise ValueError
            page = int(raw_page)
            if page <= 0:
                errors["page"] = ["page must be a positive integer"]
        except ValueError:
            page = None
            errors["page"] = ["page must be an integer"]

    raw_per_page = args.get("per_page")
    if raw_per_page is None:
        per_page = DEFAULT_PER_PAGE
    else:
        try:
            if "_" in raw_per_page or raw_per_page.strip() != raw_per_page:
                raise ValueError
            per_page = int(raw_per_page)
            if per_page <= 0:
                errors["per_page"] = ["per_page must be a positive integer"]
            elif per_page > MAX_PER_PAGE:
                errors["per_page"] = [f"per_page must be at most {MAX_PER_PAGE}"]
        except ValueError:
            per_page = None
            errors["per_page"] = ["per_page must be an integer"]

    if errors:
        return None, None, _error("BAD_REQUEST", "Invalid pagination parameters", 400, errors)

    return page, per_page, None


@playlists_bp.route("", methods=["GET"])
@require_auth
def list_playlists():
    page, per_page, err = _parse_pagination_params(request.args)
    if err is not None:
        return err

    base_query = Playlist.query.filter_by(user_id=g.user_id).order_by(Playlist.id.asc())
    total = base_query.count()
    pages = math.ceil(total / per_page) if total else 0
    playlists = base_query.limit(per_page).offset((page - 1) * per_page).all()

    return jsonify({
        "items": [_serialize_playlist(p) for p in playlists],
        "page": page,
        "per_page": per_page,
        "total": total,
        "pages": pages,
    }), 200


@playlists_bp.route("/<int:playlist_id>", methods=["GET"])
@require_auth
def get_playlist(playlist_id: int):
    playlist, err = _get_owned_playlist(playlist_id)
    if err is not None:
        return err
    return jsonify(_serialize_playlist(playlist)), 200


@playlists_bp.route("/<int:playlist_id>", methods=["PATCH"])
@require_auth
def update_playlist(playlist_id: int):
    playlist, err = _get_owned_playlist(playlist_id)
    if err is not None:
        return err

    cleaned, err = _validate_playlist_payload(request.get_json(silent=True), partial=True)
    if err is not None:
        return err

    for field, value in cleaned.items():
        setattr(playlist, field, value)

    db.session.commit()
    return jsonify(_serialize_playlist(playlist)), 200


@playlists_bp.route("/<int:playlist_id>", methods=["DELETE"])
@require_auth
def delete_playlist(playlist_id: int):
    playlist, err = _get_owned_playlist(playlist_id)
    if err is not None:
        return err

    db.session.delete(playlist)
    db.session.commit()
    return "", 204
