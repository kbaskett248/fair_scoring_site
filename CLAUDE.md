# CLAUDE.md

Django 5.2 site for scoring science fair projects. Primary branch: `master`.

## Commands

Run everything through uv. It creates `.venv` and uses the Python version in `.python-version` (3.14).

```bash
uv sync                                                # install dependencies, including the dev group
uv run python manage.py check
uv run python manage.py makemigrations --check --dry-run
uv run pytest
uv run ruff check .
uv run ruff format .
```

Pre-commit runs ruff (lint with fixes, and format) on Python files (`.pre-commit-config.yaml`).
Bulk formatting commits go in `.git-blame-ignore-revs`; for local `git blame`, run `git config blame.ignoreRevsFile .git-blame-ignore-revs`.

Postgres tests run pytest against a PostgreSQL server, the way CI does (`docker/settings_test_postgres.py`). Start a server on `localhost:5432`, then run `PYTHONPATH=docker DJANGO_SETTINGS_MODULE=settings_test_postgres DATABASE_URL=postgresql://postgres:postgres@localhost:5432/postgres uv run pytest`.

## Settings

- `fair_scoring_site/settings_common.py`: shared apps, middleware, and constance config. Every other settings module imports it.
- `fair_scoring_site/settings_dev.py`: local development. SQLite at `db.sqlite3`, debug toolbar, and email written to `app-messages/`.
- `fair_scoring_site/settings_test.py`: tests. In-memory SQLite and locmem email. pytest loads it through `DJANGO_SETTINGS_MODULE` in `pyproject.toml`, so tests use `fair_scoring_site.settings_test` no matter what the local settings say.
- `fair_scoring_site/settings_prod.py`: production. Reads configuration from environment variables and fails at startup if a required one is missing. Required: `SECRET_KEY`, `DEFAULT_FROM_EMAIL`, `EMAIL_HOST`. The database comes from `DATABASE_URL`, or from `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST`, and `DB_PORT` when it's unset (`fair_scoring_site/database.py`). The full list is in `RENDER_DEPLOYMENT.md`, and `.env.example` shows the values.
- `fair_scoring_site/settings.py`: local, gitignored, and required. `manage.py` loads it by default. On a fresh clone, create it with one line: `from .settings_dev import *`.

## Deployment

- `Dockerfile.prod` builds the production image. `start_production.sh` runs `migrate --noinput` and then starts gunicorn with `gunicorn.conf.py`.
- Render steps are in `RENDER_DEPLOYMENT.md`. Keep one web instance; see that file.
