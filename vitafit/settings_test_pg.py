"""Menjalankan unit/integration test di PostgreSQL + Redis (cache) sungguhan.
Celery tetap eager di sini; uji worker Celery nyata ada di scripts/integration_test.sh."""
from .settings import *  # noqa
CELERY_TASK_ALWAYS_EAGER = True
CELERY_TASK_EAGER_PROPAGATES = True
