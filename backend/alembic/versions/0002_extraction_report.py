"""Persist document extraction quality reports for reopened lectures."""
from alembic import op
import sqlalchemy as sa

revision = '0002_extraction_report'
down_revision = '0001_initial'
branch_labels = None
depends_on = None


def upgrade():
    # 0001 uses current metadata for fresh databases, so guard the additive change.
    if 'extraction_report' not in {c['name'] for c in sa.inspect(op.get_bind()).get_columns('documents')}:
        op.add_column('documents', sa.Column('extraction_report', sa.JSON(), nullable=True))


def downgrade():
    op.drop_column('documents', 'extraction_report')
