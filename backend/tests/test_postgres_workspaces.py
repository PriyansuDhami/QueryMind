import pytest
from cryptography.fernet import Fernet
from types import SimpleNamespace
from app.config import settings
from app.connections import encrypt, resolve, public_access
from app.models import Connection
from app.postgres_workspaces import administration_url
from fastapi import HTTPException


@pytest.mark.parametrize('target,message', [
    ('sqlite:///workspace.db', 'PostgreSQL'),
    ('postgresql://owner:secret@db.example/app?sslmode=require', 'separate'),
    ('postgresql://owner:secret@db.example/workspaces', 'TLS'),
    ('postgresql://owner:secret@db-pooler.example/workspaces?sslmode=require', 'direct'),
    ('postgresql://owner@db.example/workspaces?sslmode=require', 'complete'),
])
def test_invalid_administration_fails_before_connecting(monkeypatch, target, message):
    monkeypatch.setattr(settings, 'app_database_url', 'postgresql://owner:secret@db.example/app?sslmode=require')
    monkeypatch.setattr(settings, 'workspace_admin_database_url', target)
    with pytest.raises(ValueError, match=message):
        administration_url()


def test_admin_url_uses_installed_driver(monkeypatch):
    monkeypatch.setattr(settings, 'app_database_url', 'sqlite:///app.db')
    monkeypatch.setattr(settings, 'workspace_admin_database_url', 'postgresql://owner:secret@db.example/workspaces?sslmode=require')
    assert administration_url().drivername == 'postgresql+psycopg'


def test_cloud_workspace_resolution_preserves_encrypted_credentials(monkeypatch):
    monkeypatch.setattr(settings, 'connection_encryption_key', Fernet.generate_key().decode())
    reader = 'postgresql+psycopg://reader:secret@db.example/workspaces?sslmode=require'
    writer = reader.replace('reader:', 'writer:')
    record = Connection(id='cloud', owner_id='student', name='Learning', permissions='["SELECT", "CREATE"]',
                        encrypted_config=encrypt({'read_url': reader, 'write_url': writer,
                            'tables': ['*'], 'schemas': ['w_cloud'], 'managed_postgres': True}))
    access = resolve(SimpleNamespace(get=lambda *args: record), 'student', 'cloud')
    assert access.read_url == reader and access.write_url == writer
    assert public_access(access)['provisioning'] == 'personal PostgreSQL'
    assert 'secret' not in str(public_access(access))
    with pytest.raises(HTTPException) as denied:
        resolve(SimpleNamespace(get=lambda *args: record), 'another-student', 'cloud')
    assert denied.value.status_code == 404


def test_cloud_sample_bootstrap_never_replaces_existing_data(monkeypatch, tmp_path):
    import sqlite3
    from app.schema import seed_local
    path = tmp_path / 'sample.db'
    monkeypatch.setattr(settings, 'environment', 'production')
    monkeypatch.setattr(settings, 'bootstrap_sample_database', True)
    monkeypatch.setattr(settings, 'query_database_url', 'sqlite:///' + path.as_posix())
    seed_local()
    with sqlite3.connect(path) as connection:
        original = connection.execute('SELECT COUNT(*) FROM customers').fetchone()[0]
        assert original > 0
        connection.execute('CREATE TABLE existing_marker (id INTEGER)')
    seed_local()
    with sqlite3.connect(path) as connection:
        assert connection.execute('SELECT COUNT(*) FROM customers').fetchone()[0] == original
        assert connection.execute('SELECT COUNT(*) FROM existing_marker').fetchone()[0] == 0
