#!/usr/bin/env bash
# Uji integrasi PostgreSQL + Redis + Celery worker sungguhan.
#
#   MODE=docker bash scripts/integration_test.sh   # memakai docker compose (disarankan di laptop)
#   MODE=native bash scripts/integration_test.sh   # PostgreSQL & Redis sudah berjalan di mesin lokal
#
# Variabel: E2E_EMAIL, E2E_PASSWORD (akun non-staf yang sudah ada), LOG_DIR (default ./bukti_uji)
set -euo pipefail
MODE="${MODE:-native}"
LOG_DIR="${LOG_DIR:-bukti_uji}"
mkdir -p "$LOG_DIR"
export E2E_EMAIL="${E2E_EMAIL:-rina@vitafit.id}" E2E_PASSWORD="${E2E_PASSWORD:?isi E2E_PASSWORD}"

run() { echo "\$ $*" | tee -a "$LOG_DIR/perintah.log"; "$@"; }

if [ "$MODE" = "docker" ]; then
  run docker compose up -d --build --wait
  run docker compose ps | tee "$LOG_DIR/status_container.txt"
  run docker compose exec -T vitafit python manage.py migrate --noinput | tee "$LOG_DIR/migrasi.txt"
  run docker compose exec -T vitafit python manage.py import_foods --replace | tee -a "$LOG_DIR/migrasi.txt"
  run docker compose exec -T vitafit python manage.py import_exercises --replace | tee -a "$LOG_DIR/migrasi.txt"
  run docker compose exec -T vitafit python manage.py train_recommender | tee -a "$LOG_DIR/migrasi.txt"
  run docker compose exec -T vitafit python manage.py seed_demo --password "$E2E_PASSWORD" --admin-password "${ADMIN_PASSWORD:-$E2E_PASSWORD}x"
  run docker compose exec -T celery celery -A vitafit inspect ping | tee "$LOG_DIR/celery_ping.txt"
  run docker compose exec -T -e E2E_EMAIL="$E2E_EMAIL" -e E2E_PASSWORD="$E2E_PASSWORD" -e BASE_URL=http://127.0.0.1:8000 \
      vitafit python scripts/e2e_check.py | tee "$LOG_DIR/e2e.txt"
  sleep 2
  docker compose logs celery | grep -E "update_food_rating|ready" | tail -20 | tee "$LOG_DIR/log_task_rating.txt"
  exit 0
fi

# ── mode native ──
{ psql --version; redis-server --version; python --version; celery --version; } | tee "$LOG_DIR/versi.txt"
run redis-cli ping | tee "$LOG_DIR/redis_ping.txt"
run python manage.py migrate --noinput | tee "$LOG_DIR/migrasi.txt"
run python manage.py check | tee -a "$LOG_DIR/migrasi.txt"

celery -A vitafit worker --loglevel=info --concurrency=2 > "$LOG_DIR/celery_worker.log" 2>&1 &
WORKER=$!
granian --interface wsgi vitafit.wsgi:application --host 127.0.0.1 --port 8000 --workers 2 > "$LOG_DIR/server.log" 2>&1 &
SERVER=$!
trap 'kill $WORKER $SERVER 2>/dev/null || true' EXIT
sleep 8
run celery -A vitafit inspect ping | tee "$LOG_DIR/celery_ping.txt"
python scripts/e2e_check.py | tee "$LOG_DIR/e2e.txt"
sleep 1
grep -E "Task health.tasks.update_food_rating|ready|Connected to redis" "$LOG_DIR/celery_worker.log" | tee "$LOG_DIR/log_task_rating.txt"
