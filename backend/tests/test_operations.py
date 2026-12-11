import json
import sqlite3
from pathlib import Path
import pytest
from sqlalchemy import select
from cryptography.fernet import Fernet
from app.config import settings
from app.connections import resolve, public_access
from app.models import Connection, Approval
from app.auth import digest
from test_api import client, register


@pytest.fixture(autouse=True)
def private_files(tmp_path, monkeypatch):
    monkeypatch.setattr(settings, 'workspace_directory', str(tmp_path / 'workspaces'))
    monkeypatch.setattr(settings, 'connection_encryption_key', Fernet.generate_key().decode())


def workspace(client, name='University'):
    register(client)
    result = client.post('/api/connections', json={'name': name})
    assert result.status_code == 201, result.text
    assert 'url' not in result.text and 'password' not in result.text
    return result.json()['id']


@pytest.mark.parametrize('old_url,managed', [
    ('sqlite:///E:/old-install/workspaces/example.db', True),
    ('sqlite:////old-container/workspaces/example.db', True),
    ('sqlite:///E:/external/database.db', False),
])
def test_managed_connections_follow_current_workspace_root(old_url, managed):
    from types import SimpleNamespace
    from app.connections import encrypt, managed_path
    record = Connection(id='example', owner_id='owner', name='Saved workspace',
        encrypted_config=encrypt({'read_url': old_url, 'write_url': old_url,
                                  'tables': ['*'], 'schemas': ['main'], 'managed': managed}),
        permissions='["SELECT", "INSERT"]')
    db = SimpleNamespace(get=lambda *args: record)
    access = resolve(db, 'owner', 'example')
    expected = 'sqlite:///' + managed_path('example').as_posix() if managed else old_url
    assert access.read_url == expected and access.write_url == expected
    assert access.permissions == {'SELECT', 'INSERT'}


def preview(client, database_id, sql):
    response = client.post('/api/operations/preview', json={'database_id': database_id, 'sql': sql})
    assert response.status_code == 200, response.text
    return response.json()


def run(client, database_id, sql):
    proposal = preview(client, database_id, sql)
    response = client.post('/api/operations/execute', json={'approval_token': proposal['approval_token'], 'approved': True, 'confirmation': proposal['confirmation']})
    assert response.status_code == 200, response.text
    return response.json()


def test_create_alter_insert_query_update_delete_drop(client):
    database_id = workspace(client)
    run(client, database_id, 'CREATE TABLE students (id INTEGER PRIMARY KEY, student_name TEXT, class TEXT, roll_number TEXT, section TEXT)')
    metadata = client.get('/api/schema', params={'database_id': database_id}).json()
    assert metadata['tables'][0]['name'] == 'students'
    run(client, database_id, 'ALTER TABLE students ADD COLUMN email TEXT')
    run(client, database_id, 'ALTER TABLE students RENAME COLUMN student_name TO name')
    run(client, database_id, 'CREATE UNIQUE INDEX idx_students_roll ON students(roll_number)')
    result = run(client, database_id, "INSERT INTO students(id,name,class,roll_number,section,email) VALUES (1,'Asha','10','001','A','asha@example.test'),(2,'Mira','9','002','B',NULL)")
    assert result['affected_rows'] == 2
    assert run(client, database_id, "SELECT name FROM main.students WHERE class='10' ORDER BY name")['rows'] == [['Asha']]
    assert run(client, database_id, "UPDATE students SET class='11' WHERE id=1")['affected_rows'] == 1
    assert run(client, database_id, 'DELETE FROM students WHERE id=2')['affected_rows'] == 1
    run(client, database_id, 'ALTER TABLE students RENAME TO learners')
    assert client.get('/api/schema', params={'database_id': database_id}).json()['tables'][0]['name'] == 'learners'
    run(client, database_id, 'DROP TABLE learners')
    assert client.get('/api/schema', params={'database_id': database_id}).json()['tables'] == []


def test_sqlite_reviewed_rebuild_preserves_data_and_constraints(client):
    database_id = workspace(client)
    run(client, database_id, 'CREATE TABLE courses (id INTEGER PRIMARY KEY, name TEXT)')
    run(client, database_id, 'CREATE TABLE students (id INTEGER, name TEXT, course_id INTEGER)')
    run(client, database_id, "INSERT INTO courses(id,name) VALUES(1,'Databases')")
    run(client, database_id, "INSERT INTO students(id,name,course_id) VALUES(1,'Asha',1)")
    p = preview(client, database_id, 'ALTER TABLE students ADD PRIMARY KEY(id)')
    assert len(p['steps']) >= 4
    response = client.post('/api/operations/execute', json={'approval_token': p['approval_token'], 'approved': True, 'confirmation': p['confirmation']})
    assert response.status_code == 200, response.text
    run(client, database_id, 'ALTER TABLE students ADD FOREIGN KEY(course_id) REFERENCES courses(id)')
    run(client, database_id, 'ALTER TABLE students ALTER COLUMN name TYPE VARCHAR(100)')
    assert run(client, database_id, 'SELECT s.name,c.name AS course FROM students s JOIN courses c ON c.id=s.course_id')['rows'] == [['Asha', 'Databases']]
    meta = client.get('/api/schema', params={'database_id': database_id}).json()
    assert next(t for t in meta['tables'] if t['name'] == 'students')['foreign_keys'][0]['referred_table'] == 'courses'


def test_approval_is_exact_scoped_expiring_and_single_use(client):
    database_id = workspace(client)
    p = preview(client, database_id, 'CREATE TABLE logs(id INTEGER PRIMARY KEY)')
    assert client.post('/api/operations/execute', json={'approval_token': p['approval_token']}).status_code == 422
    assert client.post('/api/operations/execute', json={'approval_token': p['approval_token'], 'approved': True}).status_code == 200
    assert client.post('/api/operations/execute', json={'approval_token': p['approval_token'], 'approved': True}).status_code == 409
    p = preview(client, database_id, 'DROP TABLE logs')
    assert p['confirmation'] == 'DROP logs'
    assert client.post('/api/operations/execute', json={'approval_token': p['approval_token'], 'approved': True, 'confirmation': 'yes'}).status_code == 422
    run(client, database_id, 'ALTER TABLE logs ADD COLUMN note TEXT')
    assert client.post('/api/operations/execute', json={'approval_token': p['approval_token'], 'approved': True, 'confirmation': p['confirmation']}).status_code == 409
    other = client.post('/api/connections', json={'name': 'HR'}).json()['id']
    assert client.get('/api/schema', params={'database_id': other}).json()['tables'] == []
    token = preview(client, database_id, 'SELECT * FROM logs')['approval_token']
    client.post('/api/auth/logout')
    register(client, 'other@example.test')
    assert client.get('/api/schema', params={'database_id': database_id}).status_code == 404
    assert client.post('/api/operations/execute', json={'approval_token': token, 'approved': True}).status_code == 404
    assert all(c['id'] != database_id for c in client.get('/api/connections').json())


@pytest.mark.parametrize('sql', [
    'SELECT * FROM other.students', 'SELECT * FROM sqlite_master', 'SELECT absent FROM students',
    'SELECT * FROM students; DROP TABLE students', "SELECT load_extension('evil')", 'ATTACH DATABASE \'data/app.db\' AS internal',
    'UPDATE students SET name=\'bad\'', 'DELETE FROM students', 'CREATE DATABASE stolen',
    'CREATE TABLE x AS SELECT * FROM students', 'CREATE TRIGGER evil AFTER INSERT ON students BEGIN DELETE FROM students; END',
    "INSERT INTO students(id,name) SELECT id,name FROM students", 'SELECT * FROM temp.students',
])
def test_unsafe_sql_is_rejected(client, sql):
    database_id = workspace(client)
    run(client, database_id, 'CREATE TABLE students(id INTEGER PRIMARY KEY,name TEXT)')
    assert client.post('/api/operations/preview', json={'database_id': database_id, 'sql': sql}).status_code == 422


def test_shared_database_is_read_only_and_permission_changes_invalidate_preview(client):
    database_id = workspace(client)
    assert client.post('/api/operations/preview', json={'sql': 'DROP TABLE customers'}).status_code == 422
    p = preview(client, database_id, 'CREATE TABLE employees(id INTEGER PRIMARY KEY,name TEXT,salary DECIMAL(10,2))')
    assert client.patch(f'/api/connections/{database_id}', json={'name': 'Restricted HR', 'permissions': ['SELECT']}).status_code == 200
    assert client.post('/api/operations/execute', json={'approval_token': p['approval_token'], 'approved': True}).status_code == 409
    assert client.post('/api/operations/preview', json={'database_id': database_id, 'sql': p['sql']}).status_code == 422


def test_failed_constraints_are_rolled_back_and_actual_error_saved(client):
    database_id = workspace(client)
    run(client, database_id, 'CREATE TABLE employees(id INTEGER PRIMARY KEY,name TEXT)')
    run(client, database_id, "INSERT INTO employees(id,name) VALUES(1,'Asha')")
    p = preview(client, database_id, "INSERT INTO employees(id,name) VALUES(1,'Duplicate')")
    response = client.post('/api/operations/execute', json={'approval_token': p['approval_token'], 'approved': True})
    assert response.status_code == 422
    assert 'UNIQUE' in response.json()['detail']['database_error']
    history = client.get('/api/history', params={'database_id': database_id}).json()
    assert any(q['error'] and 'UNIQUE' in q['error'] for q in history)
    assert run(client, database_id, 'SELECT name FROM employees')['rows'] == [['Asha']]


def test_mutation_budget_and_hidden_trigger_cannot_bypass_permissions(client, monkeypatch):
    database_id = workspace(client)
    run(client, database_id, 'CREATE TABLE students(id INTEGER PRIMARY KEY,name TEXT)')
    run(client, database_id, "INSERT INTO students(id,name) VALUES(1,'Asha'),(2,'Mira')")
    monkeypatch.setattr(settings, 'max_affected_rows', 1)
    proposal = preview(client, database_id, "UPDATE students SET name='Changed' WHERE id>0")
    result = client.post('/api/operations/execute', json={'approval_token': proposal['approval_token'], 'approved': True})
    assert result.status_code == 422
    assert run(client, database_id, 'SELECT name FROM students ORDER BY id')['rows'] == [['Asha'], ['Mira']]
    path = Path(settings.workspace_directory) / (database_id + '.db')
    with sqlite3.connect(path) as connection:
        connection.executescript('CREATE TRIGGER hidden_delete AFTER INSERT ON students BEGIN DELETE FROM students WHERE id=1; END;')
    client.patch(f'/api/connections/{database_id}', json={'name': 'Restricted', 'permissions': ['SELECT', 'INSERT']})
    proposal = preview(client, database_id, "INSERT INTO students(id,name) VALUES(3,'No deletion allowed')")
    result = client.post('/api/operations/execute', json={'approval_token': proposal['approval_token'], 'approved': True})
    assert result.status_code == 422
    assert run(client, database_id, 'SELECT name FROM students ORDER BY id')['rows'] == [['Asha'], ['Mira']]


def test_expiration_constant_select_and_cross_connection_legacy_id(client):
    from datetime import timedelta
    from app.main import app
    from app.db import get_db
    from app.models import now
    database_id = workspace(client)
    assert run(client, database_id, 'SELECT 1 AS value')['rows'] == [[1]]
    proposal = preview(client, database_id, 'SELECT 2 AS value')
    generator = app.dependency_overrides[get_db]()
    db = next(generator)
    try:
        approval = db.get(Approval, digest(proposal['approval_token']))
        approval.expires_at = now() - timedelta(seconds=1)
        db.commit()
    finally:
        generator.close()
    assert client.post('/api/operations/execute', json={'approval_token': proposal['approval_token'], 'approved': True}).status_code == 409
    assert client.post('/api/queries/execute', json={'query_id': proposal['query_id'], 'sql': 'SELECT 1', 'approved': True}).status_code == 404
