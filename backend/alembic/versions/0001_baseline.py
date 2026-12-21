"""baseline — текущая схема уже создаётся через Base.metadata.create_all.

Эта ревизия-«якорь»: существующие БД отмечаются как актуальные командой
    alembic stamp 0001
а все дальнейшие изменения схемы идут отдельными ревизиями:
    alembic revision --autogenerate -m "add some column"
    alembic upgrade head

Revision ID: 0001
Revises:
Create Date: 2026-12-22

"""
from alembic import op  # noqa: F401

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Намеренно пусто: таблицы создаёт Base.metadata.create_all при старте
    # приложения (backend/app/main.py). Ревизия нужна как точка отсчёта.
    pass


def downgrade() -> None:
    pass
