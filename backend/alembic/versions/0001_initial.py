"""Create Study Suspects core six-table schema.

Revision ID: 0001_initial
Revises:
"""
from alembic import op
from app.models import Base

revision = '0001_initial'
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    # Exact metadata schema, shared with SQLAlchemy; deliberately migration-owned, not app startup.
    bind = op.get_bind()
    Base.metadata.create_all(bind=bind, checkfirst=True)


def downgrade():
    Base.metadata.drop_all(bind=op.get_bind(), checkfirst=True)
