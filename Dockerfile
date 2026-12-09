# A named stage so Dependabot tracks the uv image version.
FROM ghcr.io/astral-sh/uv:0.13 AS uv

FROM python:3.15-slim

COPY --from=uv /uv /bin/uv

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=never \
    UV_PROJECT_ENVIRONMENT=/opt/venv \
    PATH="/opt/venv/bin:$PATH" \
    PYTHONPATH=/app/docker

RUN groupadd --system django \
    && useradd --system --create-home --gid django django \
    && mkdir /opt/venv /app \
    && chown django:django /opt/venv /app

WORKDIR /app
USER django

COPY --chown=django:django pyproject.toml uv.lock ./
RUN uv sync --frozen --no-install-project

COPY --chown=django:django . .

EXPOSE 8000

CMD ["sh", "-c", "python manage.py migrate --noinput && python manage.py runserver 0.0.0.0:8000"]
