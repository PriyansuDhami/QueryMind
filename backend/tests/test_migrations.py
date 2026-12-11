from pathlib import Path
from alembic.config import Config
from alembic import command
from sqlalchemy import create_engine, inspect
from app.config import settings


def test_migration_roundtrip(tmp_path, monkeypatch):
    url = f'sqlite:///{tmp_path}/migration.db'
    monkeypatch.setattr(settings, 'app_database_url', url)
    config = Config('alembic.ini')
    command.upgrade(config, 'head')
    engine = create_engine(url)
    assert set(inspect(engine).get_table_names()) == {'users', 'sessions', 'queries', 'drafts', 'progress', 'audit_events', 'alembic_version', 'database_connections', 'conversations', 'conversation_messages', 'operation_approvals', 'query_details', 'practice_calendar', 'daily_questions', 'study_notes'}
    command.downgrade(config, 'base')
    assert inspect(engine).get_table_names() == ['alembic_version']
    engine.dispose()
