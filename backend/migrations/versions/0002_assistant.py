"""Connection vault, conversations, approvals and operation diagnostics."""
from alembic import context, op
import sqlalchemy as sa

revision = '0002'
down_revision = '0001'
branch_labels = None
depends_on = None


def create_table(name, *columns):
    if context.is_offline_mode():
        op.create_table(name, *columns)
        return
    inspector = sa.inspect(op.get_bind())
    if name not in inspector.get_table_names():
        op.create_table(name, *columns)
        return
    existing = {c['name'] for c in inspector.get_columns(name)}
    expected = {c.name for c in columns}
    unexpected = existing - expected
    if unexpected:
        raise RuntimeError(f'Unexpected preexisting schema for {name}; manual migration review required.')
    for column in columns:
        if column.name not in existing:
            if column.name not in ('version', 'position'):
                raise RuntimeError(f'Existing {name} is missing {column.name}; manual migration review required.')
            op.add_column(name, sa.Column(column.name, sa.Integer, nullable=False, server_default='0'))


def create_index(name, table, columns):
    if context.is_offline_mode() or name not in {i['name'] for i in sa.inspect(op.get_bind()).get_indexes(table)}:
        op.create_index(name, table, columns)


def upgrade():
    create_table('database_connections', sa.Column('id', sa.String(36), primary_key=True), sa.Column('owner_id', sa.String(36), sa.ForeignKey('users.id'), nullable=False), sa.Column('name', sa.String(100), nullable=False), sa.Column('encrypted_config', sa.Text, nullable=False), sa.Column('permissions', sa.Text, nullable=False), sa.Column('created_at', sa.DateTime, nullable=False))
    create_index('ix_database_connections_owner_id', 'database_connections', ['owner_id'])
    create_table('conversations', sa.Column('id', sa.String(36), primary_key=True), sa.Column('user_id', sa.String(36), sa.ForeignKey('users.id'), nullable=False), sa.Column('database_id', sa.String(80), nullable=False), sa.Column('title', sa.String(160), nullable=False), sa.Column('version', sa.Integer, nullable=False), sa.Column('created_at', sa.DateTime, nullable=False))
    create_index('ix_conversations_user_id', 'conversations', ['user_id'])
    create_index('ix_conversations_database_id', 'conversations', ['database_id'])
    create_table('conversation_messages', sa.Column('id', sa.String(36), primary_key=True), sa.Column('conversation_id', sa.String(36), sa.ForeignKey('conversations.id'), nullable=False), sa.Column('position', sa.Integer, nullable=False), sa.Column('role', sa.String(20), nullable=False), sa.Column('content', sa.Text, nullable=False), sa.Column('sql', sa.Text), sa.Column('created_at', sa.DateTime, nullable=False))
    create_index('ix_conversation_messages_conversation_id', 'conversation_messages', ['conversation_id'])
    create_table('operation_approvals', sa.Column('token_hash', sa.String(64), primary_key=True), sa.Column('user_id', sa.String(36), sa.ForeignKey('users.id'), nullable=False), sa.Column('database_id', sa.String(80), nullable=False), sa.Column('sql', sa.Text, nullable=False), sa.Column('schema_hash', sa.String(64), nullable=False), sa.Column('permission_hash', sa.String(64), nullable=False), sa.Column('operation', sa.String(20), nullable=False), sa.Column('confirmation', sa.String(180), nullable=False), sa.Column('query_id', sa.String(36), sa.ForeignKey('queries.id'), nullable=False), sa.Column('expires_at', sa.DateTime, nullable=False), sa.Column('consumed', sa.Boolean, nullable=False))
    create_index('ix_operation_approvals_user_id', 'operation_approvals', ['user_id'])
    create_table('query_details', sa.Column('query_id', sa.String(36), sa.ForeignKey('queries.id'), primary_key=True), sa.Column('operation', sa.String(20), nullable=False), sa.Column('error', sa.Text), sa.Column('conversation_id', sa.String(36)))


def downgrade():
    for table in ('query_details', 'operation_approvals', 'conversation_messages', 'conversations', 'database_connections'):
        op.drop_table(table)
