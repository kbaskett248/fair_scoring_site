# Installation

## Local development

1. Install [uv](https://docs.astral.sh/uv/getting-started/installation/). uv reads `.python-version` and downloads Python 3.14 if it isn't installed.

2. Clone the repo and install dependencies. `uv sync` creates `.venv` and installs the locked dependencies, including the dev group.
```bash
git clone https://github.com/kbaskett248/fair_scoring_site.git
cd fair_scoring_site
uv sync
```

3. Create `fair_scoring_site/settings.py`. This file is gitignored, and `manage.py` won't run without it. It imports the local development settings, which use SQLite and write email to `app-messages/`.
```python
from .settings_dev import *
```

4. Run migrations. Run this again after pulling changes that add migrations.
```bash
uv run python manage.py migrate
```

5. Create a superuser
```bash
uv run python manage.py createsuperuser
```

6. Start the development server, then open http://127.0.0.1:8000/
```bash
uv run python manage.py runserver
```

7. Run the tests. pytest uses `fair_scoring_site.settings_test` and doesn't read your local `settings.py`.
```bash
uv run pytest
```

Prefix commands with `uv run` instead of activating `.venv` by hand.

## Production

The site runs on Render as a Docker web service, with a Render PostgreSQL database and Resend for
email. See [RENDER_DEPLOYMENT.md](RENDER_DEPLOYMENT.md) for the setup, the environment variables,
and the first-deploy steps.

## Docker (optional)

Docker Compose runs the site on PostgreSQL 17 for local development:

```bash
docker compose up --build
```

Open http://localhost:8000/. The container runs migrations at start. Email is written to
`app-messages/` in the repository. To create a superuser, run
`docker compose exec web python manage.py createsuperuser`.
