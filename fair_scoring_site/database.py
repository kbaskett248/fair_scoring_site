import os
from typing import Any, TypedDict

import dj_database_url


class DatabaseVariables(TypedDict):
    name: str
    user: str
    password: str
    host: str
    port: str


def database_config(database: str | DatabaseVariables) -> dict[str, Any]:
    if isinstance(database, str):
        return dj_database_url.parse(
            database, conn_max_age=600, conn_health_checks=True
        )
    return {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": database["name"],
        "USER": database["user"],
        "PASSWORD": database["password"],
        "HOST": database["host"],
        "PORT": database["port"],
        "CONN_MAX_AGE": 600,
        "CONN_HEALTH_CHECKS": True,
    }


def database_config_from_env() -> dict[str, Any]:
    return database_config(
        os.environ.get("DATABASE_URL", "").strip()
        or DatabaseVariables(
            name=os.environ.get("DB_NAME", "fair_scoring_site"),
            user=os.environ.get("DB_USER", "postgres"),
            password=os.environ.get("DB_PASSWORD", "postgres"),
            host=os.environ.get("DB_HOST", "localhost"),
            port=os.environ.get("DB_PORT", "5432"),
        )
    )
