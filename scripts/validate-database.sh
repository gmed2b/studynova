#!/usr/bin/env sh
set -eu

project_dir=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
cd "$project_dir"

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

docker compose exec -T postgres psql \
    -v ON_ERROR_STOP=1 \
    -U "${POSTGRES_USER:-studynova}" \
    -d "${POSTGRES_DB:-studynova}" \
    < database/tests/001_schema_contract.sql
