"""Test settings with the database from DATABASE_URL or the DB_* variables.

Imported with docker/ on PYTHONPATH; docker/ is not a package.
"""

from fair_scoring_site.database import database_config_from_env
from fair_scoring_site.settings_test import *

DATABASES = {"default": database_config_from_env()}
