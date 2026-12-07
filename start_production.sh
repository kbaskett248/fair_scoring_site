#!/bin/bash
set -euo pipefail

python manage.py migrate --noinput

exec gunicorn fair_scoring_site.wsgi:application --config gunicorn.conf.py
