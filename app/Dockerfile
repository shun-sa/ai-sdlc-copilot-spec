# MiniCommerce app イメージ（gunicorn で起動。開発用サーバーは使わない）
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    TZ=Asia/Tokyo \
    LANG=C.UTF-8 \
    RUFF_CACHE_DIR=/tmp/ruff-cache

WORKDIR /app

# 製品の依存だけを導入する（requirements-test.txt は導入しない）
COPY requirements.txt /app/requirements.txt
RUN pip install -r /app/requirements.txt

COPY . /app

RUN useradd --system --uid 10001 --home-dir /app appuser \
    && mkdir -p /app/staticfiles \
    && chown -R appuser /app/staticfiles

USER appuser

EXPOSE 8000

# 起動時に migrate（冪等）と静的ファイルの収集を行ってから gunicorn を起動する
CMD ["sh", "-c", "python manage.py migrate --noinput -v 0 && python manage.py collectstatic --noinput -v 0 && exec gunicorn config.wsgi:application -c config/gunicorn.py"]
