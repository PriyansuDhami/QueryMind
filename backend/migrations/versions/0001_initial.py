"""Application state, isolated from the connected commerce database."""
from alembic import op
import sqlalchemy as sa
revision = '0001'
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    op.create_table('users', sa.Column('id', sa.String(36), primary_key=True), sa.Column('email', sa.String(254), nullable=False, unique=True), sa.Column('name', sa.String(80), nullable=False), sa.Column('password_hash', sa.String(255), nullable=False), sa.Column('created_at', sa.DateTime, nullable=False))
    op.create_table('sessions', sa.Column('token_hash', sa.String(64), primary_key=True), sa.Column('user_id', sa.String(36), sa.ForeignKey('users.id'), nullable=False), sa.Column('expires_at', sa.DateTime, nullable=False))
    op.create_table('queries', sa.Column('id', sa.String(36), primary_key=True), sa.Column('user_id', sa.String(36), sa.ForeignKey('users.id'), nullable=False), sa.Column('database_id', sa.String(80), nullable=False), sa.Column('question', sa.Text, nullable=False), sa.Column('sql', sa.Text, nullable=False), sa.Column('schema_hash', sa.String(64), nullable=False), sa.Column('status', sa.String(30), nullable=False), sa.Column('verified', sa.Boolean, nullable=False), sa.Column('feedback', sa.String(500)), sa.Column('created_at', sa.DateTime, nullable=False))
    op.create_table('drafts', sa.Column('id', sa.String(36), primary_key=True), sa.Column('user_id', sa.String(36), sa.ForeignKey('users.id'), nullable=False), sa.Column('design', sa.Text, nullable=False), sa.Column('sql', sa.Text, nullable=False), sa.Column('created_at', sa.DateTime, nullable=False))
    op.create_table('progress', sa.Column('id', sa.String(36), primary_key=True), sa.Column('user_id', sa.String(36), sa.ForeignKey('users.id'), nullable=False), sa.Column('question_id', sa.Integer, nullable=False), sa.Column('attempts', sa.Integer, nullable=False), sa.Column('solved', sa.Boolean, nullable=False), sa.Column('last_sql', sa.Text, nullable=False), sa.UniqueConstraint('user_id', 'question_id'))
    op.create_table('audit_events', sa.Column('id', sa.String(36), primary_key=True), sa.Column('user_id', sa.String(36)), sa.Column('action', sa.String(80), nullable=False), sa.Column('resource_id', sa.String(100), nullable=False), sa.Column('created_at', sa.DateTime, nullable=False))
    for table in ('sessions', 'queries', 'drafts', 'progress', 'audit_events'):
        op.create_index('ix_' + table + '_user_id', table, ['user_id'])


def downgrade():
    for table in ('audit_events', 'progress', 'drafts', 'queries', 'sessions', 'users'):
        op.drop_table(table)
