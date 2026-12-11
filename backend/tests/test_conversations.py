import json
import asyncio
import pytest
from app import ai, rag
from app.schema import inspect_schema
from app.conversations import execution_plan
from test_operations import client, private_files, workspace, run


def services(monkeypatch, answers, seen):
    async def metadata(access=None):
        return inspect_schema(access)
    def model(system, prompt, schema, messages=None):
        seen.append(json.loads(prompt))
        return json.dumps(next(answers))
    monkeypatch.setattr(ai, 'load_mcp_schema', metadata)
    monkeypatch.setattr(ai, 'chat_json', model)
    monkeypatch.setattr(rag, 'retrieve', lambda *args: [])
    monkeypatch.setattr(rag, 'retrieve_documents', lambda *args: [])


@pytest.mark.parametrize('instruction,corrected', [
    ('Delete the student whose id is 1.', 'DELETE FROM students WHERE id=1'),
    ('Drop the students table.', 'DROP TABLE students'),
])
def test_clear_destructive_request_retries_redundant_confirmation_without_executing(monkeypatch, client, instruction, corrected):
    database_id = workspace(client)
    run(client, database_id, 'CREATE TABLE students(id INTEGER PRIMARY KEY,name TEXT)')
    run(client, database_id, "INSERT INTO students(id,name) VALUES(1,'Asha')")
    seen = []
    services(monkeypatch, iter([
        {'kind': 'clarification', 'message': 'Please confirm this change.'},
        {'kind': 'sql', 'message': 'Review the proposed change.', 'sql': corrected},
    ]), seen)
    response = client.post('/api/assistant/chat', json={'database_id': database_id, 'message': instruction})
    assert response.status_code == 200, response.text
    assert 'separate UI approval' in seen[-1]['validation_feedback']
    assert response.json()['preview']['confirmation']
    assert len(client.get('/api/schema', params={'database_id': database_id}).json()['tables']) == 1
    assert run(client, database_id, 'SELECT name FROM students')['rows'] == [['Asha']]


def test_update_without_replacement_values_can_ask_for_missing_information(monkeypatch, client):
    database_id = workspace(client)
    run(client, database_id, 'CREATE TABLE students(id INTEGER PRIMARY KEY,name TEXT)')
    services(monkeypatch, iter([{'kind': 'clarification', 'message': 'Which fields and values should change?'}]), [])
    response = client.post('/api/assistant/chat', json={'database_id': database_id, 'message': 'Update the student with id 1.'})
    assert response.status_code == 200, response.text
    assert response.json()['kind'] == 'clarification'
    assert response.json()['preview'] is None


def test_model_statement_in_message_still_requires_validation_and_typed_approval(monkeypatch, client):
    database_id = workspace(client)
    run(client, database_id, 'CREATE TABLE students(id INTEGER PRIMARY KEY,name TEXT)')
    run(client, database_id, "INSERT INTO students(id,name) VALUES(1,'Asha')")
    services(monkeypatch, iter([{'kind': 'sql', 'message': '```sql\nDELETE FROM students WHERE id=1\n```'}]), [])
    response = client.post('/api/assistant/chat', json={'database_id': database_id, 'message': 'Delete the student whose id is 1.'})
    assert response.status_code == 200, response.text
    proposal = response.json()['preview']
    assert proposal['operation'] == 'DELETE' and proposal['confirmation']
    assert run(client, database_id, 'SELECT name FROM students')['rows'] == [['Asha']]
    rejected = client.post('/api/operations/execute', json={'approval_token': proposal['approval_token'], 'approved': True})
    assert rejected.status_code == 422
    assert run(client, database_id, 'SELECT name FROM students')['rows'] == [['Asha']]


@pytest.mark.parametrize('message', [
    'DELETE FROM students WHERE id=1; DROP TABLE students',
    'DELETE FROM users WHERE id=1',
    'Here is your query: DELETE FROM students WHERE id=1',
])
def test_statement_field_recovery_cannot_bypass_the_sql_boundary(monkeypatch, client, message):
    database_id = workspace(client)
    run(client, database_id, 'CREATE TABLE students(id INTEGER PRIMARY KEY,name TEXT)')
    run(client, database_id, "INSERT INTO students(id,name) VALUES(1,'Asha')")
    services(monkeypatch, iter([{'kind': 'sql', 'message': message}] * 3), [])
    response = client.post('/api/assistant/chat', json={'database_id': database_id, 'message': 'Delete the student whose id is 1.'})
    assert response.status_code == 422, response.text
    assert run(client, database_id, 'SELECT name FROM students')['rows'] == [['Asha']]


def test_multi_turn_clarification_pending_refinement_and_live_schema(monkeypatch, client):
    database_id = workspace(client)
    seen = []
    services(monkeypatch, iter([
        {'kind': 'sql', 'message': 'Proposed fields.', 'sql': 'CREATE TABLE students(id INTEGER PRIMARY KEY, student_name TEXT, class TEXT, roll_number TEXT, section TEXT)'},
        {'kind': 'sql', 'message': 'Add email.', 'sql': 'ALTER TABLE students ADD COLUMN email TEXT'},
        {'kind': 'sql', 'message': 'Filter by class.', 'sql': "SELECT student_name FROM students WHERE class='10' ORDER BY student_name"},
    ]), seen)
    response = client.post('/api/assistant/chat', json={'database_id': database_id, 'message': 'Create a students table.'})
    assert response.status_code == 200, response.text
    first = response.json()
    assert first['kind'] == 'clarification' and not first['preview']
    conversation_id = first['conversation_id']
    response = client.post('/api/assistant/chat', json={'database_id': database_id, 'conversation_id': conversation_id, 'message': 'Student name, class, roll number and section, with an integer id primary key.'})
    assert response.status_code == 200, response.text
    response = client.post('/api/assistant/chat', json={'database_id': database_id, 'conversation_id': conversation_id, 'message': 'Also add email.'})
    assert response.status_code == 200, response.text
    proposal = response.json()['preview']
    assert proposal['operation'] == 'CREATE'
    assert all(name in proposal['sql'] for name in ['student_name', 'class', 'roll_number', 'section', 'email'])
    assert client.get('/api/schema', params={'database_id': database_id}).json()['tables'] == []
    assert client.post('/api/operations/execute', json={'approval_token': proposal['approval_token'], 'approved': True}).status_code == 200
    response = client.post('/api/assistant/chat', json={'database_id': database_id, 'conversation_id': conversation_id, 'message': 'Show students in class 10.'})
    assert response.status_code == 200, response.text
    assert seen[-1]['live_schema'][0]['name'] == 'students'
    assert len(seen[-1]['conversation']) == 6
    persisted = client.get(f'/api/conversations/{conversation_id}').json()
    assert [m['role'] for m in persisted['messages']] == ['user', 'assistant'] * 4
    other = client.post('/api/connections', json={'name': 'HR'}).json()['id']
    assert client.post('/api/assistant/chat', json={'database_id': other, 'conversation_id': conversation_id, 'message': 'Show those students.'}).status_code == 409
    client.post('/api/auth/logout')
    from test_api import register
    register(client, 'private@example.test')
    assert client.get(f'/api/conversations/{conversation_id}').status_code == 404


def test_retry_actual_error_debugging_and_optimization_labels(monkeypatch, client):
    database_id = workspace(client, 'HR')
    run(client, database_id, 'CREATE TABLE employees(id INTEGER PRIMARY KEY,name TEXT,salary DECIMAL(10,2))')
    seen = []
    services(monkeypatch, iter([
        {'kind': 'sql', 'message': 'Bad column.', 'sql': 'SELECT missing FROM employees'},
        {'kind': 'optimization', 'message': 'Suggested rewrite; no benchmark was performed.', 'sql': 'SELECT id,name FROM employees ORDER BY id'},
    ]), seen)
    response = client.post('/api/assistant/chat', json={'database_id': database_id, 'message': 'Make this query faster.', 'sql': 'SELECT * FROM employees'})
    assert response.status_code == 200, response.text
    assert 'missing' in seen[-1]['validation_feedback']
    assert response.json()['kind'] == 'optimization'
    assert response.json()['preview']['operation'] == 'SELECT'


def test_user_and_database_scoped_actual_query_error(monkeypatch, client):
    database_id = workspace(client)
    run(client, database_id, 'CREATE TABLE students(id INTEGER PRIMARY KEY,name TEXT)')
    run(client, database_id, "INSERT INTO students(id,name) VALUES(1,'Asha')")
    proposal = client.post('/api/operations/preview', json={'database_id': database_id, 'sql': "INSERT INTO students(id,name) VALUES(1,'Other')"}).json()
    failed = client.post('/api/operations/execute', json={'approval_token': proposal['approval_token'], 'approved': True})
    assert failed.status_code == 422
    seen = []
    services(monkeypatch, iter([{'kind': 'debug', 'message': 'The id violates an existing primary key. Use a new id.', 'sql': "INSERT INTO students(id,name) VALUES(2,'Other')"}]), seen)
    response = client.post('/api/assistant/chat', json={'database_id': database_id, 'query_id': proposal['query_id'], 'message': 'Fix my SQL using the database error.'})
    assert response.status_code == 200, response.text
    assert 'UNIQUE' in seen[0]['actual_diagnostic']['database_error']
    assert response.json()['preview']['operation'] == 'INSERT'
    other = client.post('/api/connections', json={'name': 'Other'}).json()['id']
    assert client.post('/api/assistant/chat', json={'database_id': other, 'query_id': proposal['query_id'], 'message': 'Fix that query.'}).status_code == 404


def test_schema_views_indexes_and_real_execution_plan(monkeypatch, client):
    database_id = workspace(client)
    run(client, database_id, 'CREATE TABLE departments(id INTEGER PRIMARY KEY,name TEXT)')
    run(client, database_id, 'CREATE INDEX idx_dept_name ON departments(name)')
    run(client, database_id, 'CREATE VIEW department_names AS SELECT name FROM departments')
    metadata = client.get('/api/schema', params={'database_id': database_id}).json()
    assert any(t['kind'] == 'view' and t['name'] == 'department_names' for t in metadata['tables'])
    assert any(t['indexes'] for t in metadata['tables'])
    monkeypatch.setattr(ai, 'chat', lambda *args: 'Actual SQLite plan inspected; no performance claim is made.')
    response = client.post('/api/assistant/plan', json={'database_id': database_id, 'sql': "SELECT name FROM departments WHERE name='Engineering'"})
    assert response.status_code == 200, response.text
    assert response.json()['rows']
    assert response.json()['measured_improvement'] is False


def test_model_wait_does_not_hold_application_write_lock(monkeypatch, client):
    from app.main import app
    from app.db import get_db
    from app.models import Audit
    database_id = workspace(client)
    async def metadata(access=None):
        return inspect_schema(access)
    def model(*args, **kwargs):
        generator = app.dependency_overrides[get_db]()
        independent = next(generator)
        try:
            independent.add(Audit(action='concurrent.test', resource_id='synthetic'))
            independent.commit()
        finally:
            generator.close()
        return json.dumps({'kind': 'sql', 'message': 'Proposed table.', 'sql': 'CREATE TABLE notes(id INTEGER PRIMARY KEY)'})
    monkeypatch.setattr(ai, 'load_mcp_schema', metadata)
    monkeypatch.setattr(ai, 'chat_json', model)
    monkeypatch.setattr(rag, 'retrieve', lambda *args: [])
    monkeypatch.setattr(rag, 'retrieve_documents', lambda *args: [])
    response = client.post('/api/assistant/chat', json={'database_id': database_id, 'message': 'Create notes with id integer primary key.'})
    assert response.status_code == 200, response.text
