FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    UV_LINK_MODE=copy

WORKDIR /workspace/api

COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/
COPY api/pyproject.toml api/uv.lock* ./
RUN uv sync --no-dev --no-install-project

COPY api ./
RUN uv sync --no-dev

EXPOSE 8000

CMD ["uv", "run", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
