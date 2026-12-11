"""Persistent daily question queue; existing progress and questions keep their IDs."""
from alembic import op
import sqlalchemy as sa

revision = '0003'
down_revision = '0002'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table('practice_calendar', sa.Column('id', sa.Integer, primary_key=True), sa.Column('started_on', sa.Date, nullable=False))
    op.create_table('daily_questions', sa.Column('id', sa.Integer, primary_key=True), sa.Column('publish_on', sa.Date, nullable=False), sa.Column('content', sa.Text, nullable=False), sa.Column('sql_hash', sa.String(64), nullable=False), sa.UniqueConstraint('sql_hash'))
    op.create_index('ix_daily_questions_publish_on', 'daily_questions', ['publish_on'], unique=True)


def downgrade():
    op.drop_table('daily_questions')
    op.drop_table('practice_calendar')
