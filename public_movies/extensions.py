from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate

# Unbound extension objects (initialized without an app)
db = SQLAlchemy()
migrate = Migrate()
