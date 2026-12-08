from django.test import SimpleTestCase

from .database import DatabaseVariables, database_config


class DatabaseConfigTests(SimpleTestCase):
    def test_url(self) -> None:
        config = database_config("postgres://u:p@h:5433/db")
        self.assertEqual(config["ENGINE"], "django.db.backends.postgresql")
        self.assertEqual(
            (config["NAME"], config["USER"], config["PASSWORD"]), ("db", "u", "p")
        )
        self.assertEqual((config["HOST"], config["PORT"]), ("h", 5433))
        self.assertEqual(config["CONN_MAX_AGE"], 600)
        self.assertIs(config["CONN_HEALTH_CHECKS"], True)

    def test_variables(self) -> None:
        config = database_config(
            DatabaseVariables(name="n", user="u", password="p", host="h", port="1")
        )
        self.assertEqual(
            config,
            {
                "ENGINE": "django.db.backends.postgresql",
                "NAME": "n",
                "USER": "u",
                "PASSWORD": "p",
                "HOST": "h",
                "PORT": "1",
                "CONN_MAX_AGE": 600,
                "CONN_HEALTH_CHECKS": True,
            },
        )
