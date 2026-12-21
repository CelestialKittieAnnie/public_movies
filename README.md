# Public Movies API

A Flask application configured with environment-based config classes, `python-dotenv`, SQLAlchemy, and Flask-Migrate.

## Setup

Clone the repository and move into the project root:

```bash
git clone https://github.com/CelestialKittieAnnie/public_movies.git
cd public_movies
```

Create and activate a virtual environment:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

Install the dependencies:

```bash
pip install -r requirements.txt
```

## Environment variables

Copy `.env.example` to `.env` and fill in your own values (`.env` is gitignored and should never be committed):

```bash
cp .env.example .env
```

Required environment variables:

- `FLASK_CONFIG`: Selects the configuration class (`development`, `testing`, or `production`). Example: `FLASK_CONFIG=development`
- `JWT_SECRET`: Secret key used for signing JWT tokens (no insecure default). Example: `JWT_SECRET=changeme_jwt_secret`
- `DATABASE_URL`: Database connection URI. Leave blank in development/testing to fall back to SQLite (`sqlite:///dev.db` or `sqlite:///test.db`). Example: `DATABASE_URL=postgresql://user:pass@host:5432/dbname`

## Migrations

This project uses **Flask-Migrate** (Alembic via Flask-Migrate) to manage database schema changes.

Basic commands:

```bash
# Run once to initialize the migrations folder (if not already done)
flask db init

# Generate a new migration after adding or changing models
flask db migrate -m "describe your schema change"

# Apply pending migrations to the database
flask db upgrade
```

This will create/update the `instance/dev.db` SQLite database when using the default development fallback.
