FROM python:3.13-slim AS builder
COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

WORKDIR /app

ARG UID=1000
ARG GID=1000

RUN groupadd -g "${GID}" appuser \
    && useradd --create-home --no-log-init -u "${UID}" -g "${GID}" appuser \
    && mkdir -p /app/staticfiles \
    && chown appuser:appuser -R /app/staticfiles /app

USER appuser

ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy

RUN --mount=type=cache,target=/root/.cache/uv \
    --mount=type=bind,source=uv.lock,target=uv.lock \
    --mount=type=bind,source=pyproject.toml,target=pyproject.toml \
    uv sync --locked --no-install-project --no-editable --no-dev

COPY . /app/

RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --locked --no-editable --no-dev

FROM python:3.13-slim

RUN useradd -m -r appuser && \
    mkdir /app && \
    chown -R appuser /app

WORKDIR /app

RUN apt-get update && apt-get install -y \
    ca-certificates openssl tzdata \
    python3-dev build-essential \
    libpq-dev postgresql-client \
    && update-ca-certificates \
    && rm -rf /var/lib/apt/lists/*

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

COPY --from=builder --chown=appuser:appuser /app /app
RUN mkdir -p /app/media /app/staticfiles /app/recommender/pickles && chown -R appuser /app/media /app/staticfiles /app/recommender/pickles

ENV PATH="/app/.venv/bin:$PATH" \
    USER="appuser"

RUN sed -i 's/\r$//' /app/entrypoint.sh && chmod +x /app/entrypoint.sh

USER appuser

EXPOSE 8000
CMD ["/app/entrypoint.sh"]
