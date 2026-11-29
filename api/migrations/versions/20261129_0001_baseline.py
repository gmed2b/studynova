"""Enregistrer le schéma StudyNova approuvé comme baseline.

Revision ID: 20261129_0001
Revises:
Create Date: 2026-11-29
"""

import sqlalchemy as sa
from alembic import op

revision: str = "20261129_0001"
down_revision: str | None = None
branch_labels: str | None = None
depends_on: str | None = None

REQUIRED_TABLES = {
    "users",
    "subjects",
    "course_documents",
    "source_passages",
    "concepts",
    "concept_aliases",
    "ai_generations",
    "assessments",
    "assessment_documents",
    "questions",
    "question_sources",
    "question_choices",
    "attempts",
    "attempt_answers",
    "attempt_answer_choices",
    "concept_masteries",
    "exams",
    "availabilities",
    "revision_sessions",
    "question_reports",
    "audit_actions",
    "conversations",
    "messages",
    "message_sources",
    "revision_sheets",
    "revision_sheet_sources",
}


def upgrade() -> None:
    existing_tables = set(sa.inspect(op.get_bind()).get_table_names())
    missing_tables = sorted(REQUIRED_TABLES - existing_tables)

    if missing_tables:
        raise RuntimeError(
            "Le schéma PostgreSQL doit être installé avant la baseline. "
            f"Tables manquantes : {', '.join(missing_tables)}"
        )


def downgrade() -> None:
    raise RuntimeError(
        "La baseline StudyNova est irréversible pour protéger les données utilisateur."
    )
