from flask import Blueprint, g, jsonify, request

from .auth import _error, require_auth
from .extensions import db
from .models import Playlist

playlists_bp = Blueprint("playlists", __name__)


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


@playlists_bp.route("", methods=["POST"])
@require_auth
def create_playlist():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return _error("BAD_REQUEST", "Invalid JSON body", 400)

    name = data.get("name")
    if name is None or not isinstance(name, str):
        return _error("BAD_REQUEST", "name is required and must be a string", 400)
    name = name.strip()
    if not name or len(name) > 120:
        return _error("BAD_REQUEST", "name must be between 1 and 120 characters", 400)

    description = data.get("description")
    if description is not None:
        if not isinstance(description, str) or len(description) > 500:
            return _error("BAD_REQUEST", "description must be a string up to 500 characters", 400)
        description = description.strip()

    is_public = data.get("is_public", False)
    if not isinstance(is_public, bool):
        return _error("BAD_REQUEST", "is_public must be a boolean", 400)

    # Ownership is always derived from the verified JWT (g.user_id), never from client input.
    playlist = Playlist(
        name=name,
        description=description,
        is_public=is_public,
        user_id=g.user_id,
    )
    db.session.add(playlist)
    db.session.commit()

    return jsonify(_serialize_playlist(playlist)), 201


@playlists_bp.route("", methods=["GET"])
@require_auth
def list_playlists():
    playlists = Playlist.query.filter_by(user_id=g.user_id).all()
    return jsonify([_serialize_playlist(p) for p in playlists]), 200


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

    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return _error("BAD_REQUEST", "Invalid JSON body", 400)

    if not any(field in data for field in ("name", "description", "is_public")):
        return _error("BAD_REQUEST", "Provide at least one updatable field", 400)

    if "name" in data:
        name = data["name"]
        if not isinstance(name, str):
            return _error("BAD_REQUEST", "name must be a string", 400)
        name = name.strip()
        if not name or len(name) > 120:
            return _error("BAD_REQUEST", "name must be between 1 and 120 characters", 400)
        playlist.name = name

    if "description" in data:
        description = data["description"]
        if description is not None:
            if not isinstance(description, str) or len(description) > 500:
                return _error("BAD_REQUEST", "description must be a string up to 500 characters", 400)
            description = description.strip()
        playlist.description = description

    if "is_public" in data:
        is_public = data["is_public"]
        if not isinstance(is_public, bool):
            return _error("BAD_REQUEST", "is_public must be a boolean", 400)
        playlist.is_public = is_public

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
