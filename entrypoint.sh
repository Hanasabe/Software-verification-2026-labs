#!/bin/sh
set -e

python manage.py migrate --noinput

if [ "${RUN_SEED_DATA:-1}" = "1" ]; then
  python manage.py seed_data
fi

exec python manage.py runserver 0.0.0.0:8000
