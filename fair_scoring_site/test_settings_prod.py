import json
import os
import subprocess
import sys
from pathlib import Path

from django.test import SimpleTestCase

BASE_DIR = Path(__file__).resolve().parent.parent

BASE_ENV = {
    "SECRET_KEY": "x" * 60,
    "DATABASE_URL": "postgres://u:p@h:5432/db",
    "DEFAULT_FROM_EMAIL": "Fair <fair@example.com>",
    "EMAIL_HOST": "smtp.example.com",
}

DUMP = """
import json
import logging
import django
from django.conf import settings
from fair_scoring_site import settings_prod as s
settings.configure(**{k: getattr(s, k) for k in dir(s) if k.isupper()})
django.setup()
print(json.dumps({
    "engine": s.DATABASES["default"]["ENGINE"],
    "db_host": s.DATABASES["default"]["HOST"],
    "db": s.DATABASES["default"],
    "conn_max_age": s.DATABASES["default"]["CONN_MAX_AGE"],
    "hosts": s.ALLOWED_HOSTS,
    "origins": s.CSRF_TRUSTED_ORIGINS,
    "email_port": s.EMAIL_PORT,
    "email_tls": s.EMAIL_USE_TLS,
    "email_ssl": s.EMAIL_USE_SSL,
    "email_timeout": s.EMAIL_TIMEOUT,
    "server_email": s.SERVER_EMAIL,
    "admins": s.ADMINS,
    "debug": s.DEBUG,
    "static_backend": s.STORAGES["staticfiles"]["BACKEND"],
    "hsts": s.SECURE_HSTS_SECONDS,
    "email_host": s.EMAIL_HOST,
    "request_handlers": [
        h.__class__.__name__ for h in logging.getLogger("django.request").handlers
    ],
    "security_handlers": [
        h.__class__.__name__ for h in logging.getLogger("django.security").handlers
    ],
}))
"""


def run_prod(env: dict[str, str], code: str = DUMP) -> subprocess.CompletedProcess[str]:
    # A subprocess leaves this process's configured settings alone.
    # Settings variables are stripped so the developer's environment can't leak in.
    clean = {
        k: v
        for k, v in os.environ.items()
        if k not in BASE_ENV
        and k
        not in {
            "ALLOWED_HOSTS",
            "CSRF_TRUSTED_ORIGINS",
            "RENDER_EXTERNAL_HOSTNAME",
            "ADMINS",
            "DEBUG",
            "DB_NAME",
            "DB_USER",
            "DB_PASSWORD",
            "DB_HOST",
            "DB_PORT",
            "SERVER_EMAIL",
        }
        and not k.startswith("EMAIL_")
    }
    clean.update(env)
    clean["PYTHONPATH"] = str(BASE_DIR)
    return subprocess.run(
        [sys.executable, "-c", code],
        env=clean,
        cwd=BASE_DIR,
        capture_output=True,
        text=True,
    )


class ProdSettingsTests(SimpleTestCase):
    def load(self, **extra: str) -> dict:
        result = run_prod({**BASE_ENV, **extra})
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(result.stdout)

    def load_without_url(self, **extra: str) -> dict:
        env = {k: v for k, v in BASE_ENV.items() if k != "DATABASE_URL"}
        result = run_prod({**env, **extra})
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(result.stdout)

    def test_defaults(self):
        data = self.load()
        self.assertEqual(data["engine"], "django.db.backends.postgresql")
        self.assertEqual(data["db_host"], "h")
        self.assertEqual(data["conn_max_age"], 600)
        self.assertEqual(data["hosts"], [])
        self.assertEqual(data["origins"], [])
        self.assertEqual(data["email_port"], 587)
        self.assertIs(data["email_tls"], True)
        self.assertIs(data["email_ssl"], False)
        self.assertEqual(data["email_timeout"], 30)
        self.assertEqual(data["server_email"], "Fair <fair@example.com>")
        self.assertEqual(data["admins"], [])
        self.assertIs(data["debug"], False)
        self.assertEqual(data["hsts"], 31536000)
        self.assertEqual(
            data["static_backend"],
            "whitenoise.storage.CompressedManifestStaticFilesStorage",
        )

    def test_parsed_values(self):
        data = self.load(
            ALLOWED_HOSTS="a.example.com, ,b.example.com",
            CSRF_TRUSTED_ORIGINS="https://a.example.com",
            RENDER_EXTERNAL_HOSTNAME="app.onrender.com",
            ADMINS="Ann Admin <ann@example.com>, Bob <bob@example.com>",
            EMAIL_PORT="465",
            EMAIL_USE_TLS="false",
            EMAIL_USE_SSL="true",
            EMAIL_TIMEOUT="10",
            SERVER_EMAIL="server@example.com",
        )
        self.assertEqual(
            data["hosts"], ["a.example.com", "b.example.com", "app.onrender.com"]
        )
        self.assertEqual(
            data["origins"], ["https://a.example.com", "https://app.onrender.com"]
        )
        self.assertEqual(data["email_port"], 465)
        self.assertIs(data["email_tls"], False)
        self.assertIs(data["email_ssl"], True)
        self.assertEqual(data["email_timeout"], 10)
        self.assertEqual(data["server_email"], "server@example.com")
        self.assertEqual(
            data["admins"],
            [["Ann Admin", "ann@example.com"], ["Bob", "bob@example.com"]],
        )

    def test_email_host_loaded(self):
        self.assertEqual(self.load()["email_host"], "smtp.example.com")

    def test_errors_reach_admin_email_handler(self):
        data = self.load()
        self.assertIn("AdminEmailHandler", data["request_handlers"])
        self.assertIn("StreamHandler", data["request_handlers"])
        self.assertIn("AdminEmailHandler", data["security_handlers"])

    def test_database_url_whitespace_stripped(self):
        data = self.load(DATABASE_URL="  postgres://u:p@h2:5432/db  ")
        self.assertEqual(data["db_host"], "h2")

    def test_debug_ignores_environment(self):
        self.assertIs(self.load(DEBUG="true")["debug"], False)

    def test_invalid_admins_raises(self):
        result = run_prod({**BASE_ENV, "ADMINS": "Smith, John <j@x.com>"})
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("ADMINS", result.stderr)
        self.assertIn("Smith", result.stderr)

    def test_quoted_admins_name_with_comma(self):
        data = self.load(ADMINS='"Smith, John" <j@x.com>')
        self.assertEqual(data["admins"], [["Smith, John", "j@x.com"]])

    def test_missing_email_host_raises(self):
        env = {k: v for k, v in BASE_ENV.items() if k != "EMAIL_HOST"}
        result = run_prod(env)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("EMAIL_HOST", result.stderr)

    def test_missing_secret_key_raises(self):
        env = {k: v for k, v in BASE_ENV.items() if k != "SECRET_KEY"}
        result = run_prod(env)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("SECRET_KEY", result.stderr)

    def test_database_url_takes_precedence_over_variables(self):
        data = self.load(DB_HOST="other", DB_NAME="other")
        self.assertEqual(data["db"]["HOST"], "h")
        self.assertEqual(data["db"]["NAME"], "db")

    def test_database_variables_without_url(self):
        data = self.load_without_url(
            DB_NAME="n", DB_USER="u2", DB_PASSWORD="p2", DB_HOST="h2", DB_PORT="6543"
        )
        db = data["db"]
        self.assertEqual(db["ENGINE"], "django.db.backends.postgresql")
        self.assertEqual(
            (db["NAME"], db["USER"], db["PASSWORD"], db["HOST"], db["PORT"]),
            ("n", "u2", "p2", "h2", "6543"),
        )
        self.assertEqual(db["CONN_MAX_AGE"], 600)
        self.assertIs(db["CONN_HEALTH_CHECKS"], True)

    def test_database_variable_defaults(self):
        db = self.load_without_url(DB_HOST="dbhost")["db"]
        self.assertEqual(
            (db["NAME"], db["USER"], db["PASSWORD"], db["HOST"], db["PORT"]),
            ("fair_scoring_site", "postgres", "postgres", "dbhost", "5432"),
        )

    def test_no_database_settings_uses_defaults(self):
        db = self.load_without_url()["db"]
        self.assertEqual(db["HOST"], "localhost")
        self.assertEqual(db["NAME"], "fair_scoring_site")

    def test_blank_database_url_falls_back_to_variables(self):
        for blank in ("", "   "):
            with self.subTest(blank=blank):
                data = self.load(DATABASE_URL=blank, DB_HOST="fallback")
                self.assertEqual(data["db"]["HOST"], "fallback")

    def test_missing_default_from_email_raises(self):
        env = {k: v for k, v in BASE_ENV.items() if k != "DEFAULT_FROM_EMAIL"}
        result = run_prod(env)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("DEFAULT_FROM_EMAIL", result.stderr)

    def test_invalid_port_raises(self):
        result = run_prod({**BASE_ENV, "EMAIL_PORT": "abc"})
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("EMAIL_PORT", result.stderr)
