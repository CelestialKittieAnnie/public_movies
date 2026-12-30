import os
from dotenv import load_dotenv
from flask import Flask, jsonify

load_dotenv()

from .extensions import db, migrate
from .main import main_bp
from .auth import auth_bp
from .playlists import playlists_bp
from .config import config_map


def create_app(config_name=None):
    if config_name is None:
        config_name = os.environ.get("FLASK_CONFIG", "development")

    app = Flask(__name__)

    config_class = config_map.get(config_name.lower()) or config_map["development"]
    app.config.from_object(config_class)
    print(f"Active config: {config_class.__name__}")
    print(f"SQLALCHEMY_DATABASE_URI: {app.config['SQLALCHEMY_DATABASE_URI']}")

    db.init_app(app)
    migrate.init_app(app, db)

    from . import models  # noqa: F401

    app.register_blueprint(main_bp, url_prefix="/main")
    app.register_blueprint(auth_bp, url_prefix="/auth")
    app.register_blueprint(playlists_bp, url_prefix="/playlists")

    @app.errorhandler(404)
    def not_found(_err):
        return jsonify({"code": "NOT_FOUND", "message": "Resource not found"}), 404

    return app
