FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    UV_LINK_MODE=copy \
    UV_PROJECT_ENVIRONMENT=/opt/venv

WORKDIR /workspace/api

COPY --from=ghcr.io/astral-sh/uv:0.9.13 /uv /uvx /bin/
COPY api/pyproject.toml api/uv.lock* ./
RUN uv sync --no-dev --no-install-project

COPY api ./
COPY database/init/ /workspace/database/init/
RUN test -f /workspace/database/init/001_schema.sql \
    && test -f /workspace/database/init/002_business_constraints.sql
RUN uv sync --no-dev

EXPOSE 8000

CMD ["sh", "-c", "uv run alembic upgrade head && exec uv run uvicorn app.main:app --host 0.0.0.0 --port 8000"]
