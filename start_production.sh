#!/bin/bash
set -euo pipefail

# Migrations run on every boot without a lock, so run a single instance.
python manage.py migrate --noinput

exec gunicorn fair_scoring_site.wsgi:application --config gunicorn.conf.py
