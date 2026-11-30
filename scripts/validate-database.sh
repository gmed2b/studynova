#!/usr/bin/env sh
set -eu

project_dir=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
cd "$project_dir"

export COMPOSE_PROJECT_NAME=studynova-validation
export POSTGRES_PORT=0

validation_db=studynova_contract
validation_url="postgresql+psycopg://${POSTGRES_USER:-studynova}:${POSTGRES_PASSWORD:-studynova_local_password}@postgres:5432/$validation_db"

cleanup() {
    docker compose down --volumes --remove-orphans >/dev/null 2>&1 || true
}
trap cleanup EXIT

cleanup
docker compose up -d postgres

attempt=0
until docker compose exec -T postgres pg_isready \
    -U "${POSTGRES_USER:-studynova}" \
    -d "${POSTGRES_DB:-studynova}" >/dev/null 2>&1
do
    attempt=$((attempt + 1))
    if [ "$attempt" -ge 30 ]; then
        echo "PostgreSQL did not become ready in time." >&2
        exit 1
    fi
    sleep 1
done

docker compose exec -T postgres createdb \
    -U "${POSTGRES_USER:-studynova}" \
    "$validation_db"

docker compose build --no-cache api

docker compose run --rm api sh -c \
    'test -f /workspace/database/init/001_schema.sql && test -f /workspace/database/init/002_business_constraints.sql'

docker compose run --rm \
    -e "DATABASE_URL=$validation_url" \
    api uv run alembic upgrade head

docker compose exec -T postgres psql \
    -v ON_ERROR_STOP=1 \
    -U "${POSTGRES_USER:-studynova}" \
    -d "$validation_db" \
    < database/tests/001_schema_contract.sql

docker compose run --rm \
    -e "DATABASE_URL=$validation_url" \
    api uv run alembic check
