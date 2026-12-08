"""Dev settings with the database from DATABASE_URL.

Imported with docker/ on PYTHONPATH; docker/ is not a package.
"""

import dj_database_url

from fair_scoring_site.settings_dev import *

DATABASES = {"default": dj_database_url.config(conn_max_age=600)}
