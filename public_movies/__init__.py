import os
from dotenv import load_dotenv
from flask import Flask

# Load environment variables from .env before importing config
load_dotenv()

from .extensions import db, migrate
from .main import main_bp
from .auth import auth_bp
from .playlists import playlists_bp
from .config import config_map


def create_app(config_name=None):
    """Factory function to create a Flask application.

    Args:
        config_name: Optional config name (development, testing, or production).
                     If not provided, reads FLASK_CONFIG environment variable.
                     If neither is set, defaults to "development".
    """
    # Determine which config to use: env var > parameter > default
    if config_name is None:
        config_name = os.environ.get("FLASK_CONFIG", "development")
    
    app = Flask(__name__)
    
    # Get the config class from the config_map
    config_class = config_map.get(config_name.lower())
    
    # Fallback to development if the provided config_name is not in the map
    if not config_class:
        config_class = config_map.get("development")
        
    app.config.from_object(config_class)
    print(f"Active config: {config_class.__name__}")
    print(f"SQLALCHEMY_DATABASE_URI: {app.config['SQLALCHEMY_DATABASE_URI']}")
    
    # Initialize extensions in the correct order
    db.init_app(app)
    migrate.init_app(app, db)

    # Import models so Flask-Migrate / Alembic detects them
    from . import models  # noqa: F401
    
    # Register blueprints (inside create_app, not at import time)
    app.register_blueprint(main_bp, url_prefix="/main")
    app.register_blueprint(auth_bp, url_prefix="/auth")
    app.register_blueprint(playlists_bp, url_prefix="/playlists")
    
    return app
