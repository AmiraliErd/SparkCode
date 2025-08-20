#!/usr/bin/env bash
set -e

# اگر از Postgres استفاده می‌کنیم، صبر کن آماده شود
if [ -n "$POSTGRES_HOST" ]; then
  echo "Waiting for Postgres at ${POSTGRES_HOST}:${POSTGRES_PORT:-5432}..."
  until nc -z ${POSTGRES_HOST} ${POSTGRES_PORT:-5432}; do
    sleep 1
  done
fi

# مایگریشن‌ها و استاتیک
python manage.py migrate --noinput
python manage.py collectstatic --noinput

# اجرای گ unicorn (مسیر اپ از طریق GUNICORN_APP قابل تغییر است)
exec gunicorn "${GUNICORN_APP}" \
  --bind "${GUNICORN_BIND:-0.0.0.0:8001}" \
  --workers "${GUNICORN_WORKERS:-3}" \
  --timeout "${GUNICORN_TIMEOUT:-60}" \
  --access-logfile '-' --error-logfile '-'
