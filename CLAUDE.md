# CLAUDE.md

Django 5.2 site for scoring science fair projects. Primary branch: `master`.

## Commands

Run everything through uv. It creates `.venv` and uses the Python version in `.python-version` (3.14).

```bash
uv sync                                                # install dependencies, including the dev group
uv run python manage.py check
uv run python manage.py makemigrations --check --dry-run
uv run pytest
```

Pre-commit runs black and isort on Python files (`.pre-commit-config.yaml`).

## Settings

- `fair_scoring_site/settings_common.py`: shared apps, middleware, and constance config. Every other settings module imports it.
- `fair_scoring_site/settings_dev.py`: local development. SQLite at `db.sqlite3`, debug toolbar, and email written to `app-messages/`.
- `fair_scoring_site/settings_test.py`: tests. In-memory SQLite and locmem email. pytest loads it through `DJANGO_SETTINGS_MODULE` in `pyproject.toml`, so tests use `fair_scoring_site.settings_test` no matter what the local settings say.
- `fair_scoring_site/settings_prod.py`: production values with placeholders. Production deployment is being reworked.
- `fair_scoring_site/settings.py`: local, gitignored, and required. `manage.py` loads it by default. On a fresh clone, create it with one line: `from .settings_dev import *`.
