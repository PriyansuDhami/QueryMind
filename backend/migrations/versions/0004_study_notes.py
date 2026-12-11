"""Private chapter notes and doubts with optimistic concurrency control."""
from alembic import op
import sqlalchemy as sa

revision = '0004'
down_revision = '0003'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table('study_notes',
        sa.Column('user_id', sa.String(36), sa.ForeignKey('users.id'), primary_key=True),
        sa.Column('chapter_id', sa.String(80), primary_key=True),
        sa.Column('notes', sa.Text, nullable=False),
        sa.Column('doubts', sa.Text, nullable=False),
        sa.Column('revision', sa.Integer, nullable=False),
        sa.Column('updated_at', sa.DateTime, nullable=False))


def downgrade():
    op.drop_table('study_notes')
