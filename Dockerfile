FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

# سیستم پیش‌نیازها
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential curl netcat-openbsd \
    && rm -rf /var/lib/apt/lists/*

# وابستگی‌ها
COPY requirements.txt /app/requirements.txt
RUN pip install --upgrade pip && pip install -r requirements.txt

# سورس
COPY . /app

# entrypoint
COPY docker/entrypoint.sh /entrypoint.sh
RUN chmod +x /entrypoint.sh

# متغیرهای پیش‌فرض (قابل override با env)
ENV GUNICORN_BIND=0.0.0.0:8001 \
    GUNICORN_WORKERS=3 \
    GUNICORN_TIMEOUT=60 \
    GUNICORN_APP=core.wsgi:application

EXPOSE 8001
ENTRYPOINT ["/entrypoint.sh"]
# test cicd v4