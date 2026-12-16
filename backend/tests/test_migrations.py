from pathlib import Path
from io import StringIO
from alembic.config import Config
from alembic import command
from sqlalchemy import create_engine, inspect
from app.config import settings


def test_postgres_offline_migration_preview(monkeypatch):
    monkeypatch.setattr(settings, 'app_database_url', 'postgresql+psycopg://preview:preview@127.0.0.1/querymind_preview')
    output = StringIO()
    command.upgrade(Config('alembic.ini', output_buffer=output), 'head', sql=True)
    sql = output.getvalue()
    for table in ('users', 'database_connections', 'conversations', 'practice_calendar', 'study_notes'):
        assert f'CREATE TABLE {table}' in sql
    assert 'CREATE INDEX ix_database_connections_owner_id' in sql
    assert 'COMMIT;' in sql


def test_migrations_use_dedicated_connection_without_changing_application_url(monkeypatch):
    app_url = 'sqlite:///./data/app.db'
    monkeypatch.setattr(settings, 'app_database_url', app_url)
    monkeypatch.setattr(settings, 'migration_database_url', 'postgresql+psycopg://preview:preview@127.0.0.1/querymind_preview')
    output = StringIO()
    command.upgrade(Config('alembic.ini', output_buffer=output), 'head', sql=True)
    assert 'BEGIN;' in output.getvalue()
    assert 'CREATE TABLE study_notes' in output.getvalue()
    assert settings.app_database_url == app_url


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
