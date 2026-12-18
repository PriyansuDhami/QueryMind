import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.main import app, windows
from app.db import get_db
from app.models import Base
from app.schema import seed_local


@pytest.fixture()
def client(tmp_path):
    engine = create_engine(f'sqlite:///{tmp_path}/api.db', connect_args={'check_same_thread': False})
    Base.metadata.create_all(engine)
    factory = sessionmaker(engine, expire_on_commit=False)
    def dependency():
        with factory() as db:
            yield db
    app.dependency_overrides[get_db] = dependency
    windows.clear()
    seed_local()
    with TestClient(app, headers={'X-QueryMind-Request': '1'}) as c:
        yield c
    app.dependency_overrides.clear()
    engine.dispose()


def register(client, email='asha@example.test'):
    response = client.post('/api/auth/register', json={'email': email, 'name': 'Asha', 'password': 'correct horse battery staple'})
    assert response.status_code == 201, response.text
    assert 'HttpOnly' in response.headers['set-cookie']
    return response.json()


def test_full_user_journey_and_isolation(client):
    assert client.get('/api/history').status_code == 401
    register(client)
    assert client.get('/api/schema').json()['tables']
    assert client.post('/api/queries/execute', json={'sql': 'SELECT * FROM customers'}).status_code == 422
    result = client.post('/api/queries/execute', json={'sql': 'SELECT id,name FROM customers ORDER BY id', 'approved': True})
    assert result.status_code == 200, result.text
    query_id = result.json()['query_id']
    assert client.get('/api/history').json()[0]['status'] == 'executed'
    assert client.post('/api/queries/execute', json={'sql': 'SELECT * FROM users', 'approved': True}).status_code == 422
    assert client.post('/api/designer/drafts', json={'table_name': 'notes', 'columns': [{'name': 'id', 'type': 'INT', 'primary_key': True}]}).status_code == 201
    assert len(client.get('/api/designer/drafts').json()) == 1
    from app.questions import QUESTIONS
    assert len(client.get('/api/practice').json()) == len(QUESTIONS) + 1
    assert 'solution' not in client.get('/api/practice/1').json()
    result = client.post('/api/practice/1/submit', json={'sql': 'SELECT id,name FROM customers ORDER BY id'})
    assert result.status_code == 200, result.text
    assert result.json()['status'] == 'Accepted'
    assert client.get('/api/dashboard').json()['solved'] == 1
    old_cookie = client.cookies.get('qm_session')
    assert client.post('/api/auth/logout').status_code == 200
    client.cookies.set('qm_session', old_cookie)
    assert client.get('/api/auth/me').status_code == 401
    client.cookies.clear()
    register(client, 'other@example.test')
    assert client.get('/api/history').json() == []
    assert client.get('/api/designer/drafts').json() == []
    assert client.post(f'/api/queries/{query_id}/verify').status_code == 404
    assert client.post('/api/queries/execute', json={'sql': 'SELECT id FROM customers', 'approved': True, 'query_id': query_id}).status_code == 404
    assert client.get('/api/dashboard').json()['solved'] == 0


def test_csrf_and_rate_limiting(client):
    result = client.post('/api/auth/login', headers={'origin': 'https://evil.example'}, json={'email': 'x@example.test', 'password': 'wrong password 1234'})
    assert result.status_code == 403
    for _ in range(12):
        assert client.post('/api/auth/login', json={'email': 'x@example.test', 'password': 'wrong password 1234'}).status_code == 401
    assert client.post('/api/auth/login', json={'email': 'x@example.test', 'password': 'wrong password 1234'}).status_code == 429


def test_generation_no_auto_execution(client, monkeypatch):
    from app import ai
    from app.schema import inspect_schema
    register(client)
    monkeypatch.setattr(ai, 'generate', lambda *a: {'sql': 'SELECT name FROM customers', 'schema': inspect_schema(), 'attempts': 1})
    generated = client.post('/api/assistant/generate', json={'question': 'List names'})
    assert generated.status_code == 200
    assert generated.json()['status'] == 'generated'
    assert client.post(f"/api/queries/{generated.json()['id']}/verify").status_code == 409
