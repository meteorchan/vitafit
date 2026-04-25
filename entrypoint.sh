#!/usr/bin/env bash

python manage.py migrate --noinput
python manage.py collectstatic --noinput
exec granian --interface wsgi vitafit.wsgi:application \
    --host 0.0.0.0 \
    --port 8000 \
    --workers 5 \
    --backpressure 15
