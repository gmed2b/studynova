"""Créer le schéma StudyNova approuvé.

Revision ID: 20261129_0001
Revises:
Create Date: 2026-11-29
"""

from pathlib import Path

from alembic import op

revision: str = "20261129_0001"
down_revision: str | None = None
branch_labels: str | None = None
depends_on: str | None = None

SCHEMA_DIRECTORY = Path(__file__).resolve().parents[3] / "database" / "init"


def _read_sql(filename: str) -> str:
    sql = (SCHEMA_DIRECTORY / filename).read_text(encoding="utf-8")
    sql = sql.replace("BEGIN;", "", 1)
    before_commit, separator, after_commit = sql.rpartition("COMMIT;")
    sql = before_commit + after_commit if separator else sql
    # SQLAlchemy transmet un dictionnaire de paramètres vide à Psycopg.
    # Les pourcentages PL/pgSQL doivent donc être échappés côté DBAPI ;
    # Psycopg les restitue avec un seul % au serveur PostgreSQL.
    return sql.replace("%", "%%")


def upgrade() -> None:
    connection = op.get_bind()
    connection.exec_driver_sql(_read_sql("001_schema.sql"))
    connection.exec_driver_sql(_read_sql("002_business_constraints.sql"))


def downgrade() -> None:
    raise RuntimeError(
        "La baseline StudyNova est irréversible pour protéger les données utilisateur."
    )
