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

## Running with Docker Compose (Flask + Postgres)

### Prerequisites

- Docker and Docker Compose (`docker compose version`)
- Python is optional if you only run the app via Compose

### Setup

```bash
git clone https://github.com/CelestialKittieAnnie/public_movies.git
cd public_movies
cp .env.example .env
```

Edit `.env` (never commit it) and set:

- `FLASK_CONFIG=production`
- `FLASK_APP=public_movies:create_app()`
- `JWT_SECRET` (strong random secret)
- `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_DB` (used by both the `db` service and the `web` service's `DATABASE_URL`)
- `PORT=8000`
- `DATABASE_URL=postgresql+psycopg://<user>:<password>@localhost:5432/<db>` (for optional host-side commands; Compose automatically sets host to `db`)

### Start the stack and run migrations

```bash
docker compose up --build -d
docker compose exec web flask db upgrade
```

### Verify health, auth, and playlists

```bash
curl -i http://localhost:8000/main/health

curl -i -X POST http://localhost:8000/auth/register \
  -H "Content-Type: application/json" \
  -d '{"email":"demo@example.com","password":"Password123!"}'

curl -i -X POST http://localhost:8000/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"demo@example.com","password":"Password123!"}'

curl -i http://localhost:8000/auth/me \
  -H "Authorization: Bearer <ACCESS_TOKEN>"

curl -i -X POST http://localhost:8000/playlists \
  -H "Authorization: Bearer <ACCESS_TOKEN>" \
  -H "Content-Type: application/json" \
  -d '{"name":"Noir Picks","description":"Classic public domain films","is_public":true}'

curl -i http://localhost:8000/playlists \
  -H "Authorization: Bearer <ACCESS_TOKEN>"
```

### Persistence check

```bash
docker compose down
docker compose up -d
docker compose exec web flask db upgrade
curl -i http://localhost:8000/playlists -H "Authorization: Bearer <ACCESS_TOKEN>"
```

Previously created playlists should still appear with the same IDs because Postgres stores data in the named `pgdata` volume (do not pass `-v` to `docker compose down`).

### Troubleshooting

- **Web can't reach DB:** Ensure `DATABASE_URL` inside Compose uses host `db` (the service name), not `localhost`.
- **Migrations fail:** Run `docker compose exec web flask db upgrade` inside the `web` container after `db` is healthy.

