#!/usr/bin/env bash
set -e
python manage.py migrate --noinput
python manage.py collectstatic --noinput
exec granian --interface wsgi vitafit.wsgi:application \
    --host 0.0.0.0 \
    --port 8000 \
    --workers "${GRANIAN_WORKERS:-2}" \
    --backpressure 15 \
    --static-path-route /static \
    --static-path-mount /app/staticfiles
