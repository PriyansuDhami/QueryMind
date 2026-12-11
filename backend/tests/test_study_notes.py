from test_api import client, register


def test_notes_require_auth_and_are_private_per_chapter_and_account(client):
    path = '/api/study/notes/transactions'
    assert client.get(path).status_code == 401
    assert client.post(path, json={'notes': '', 'doubts': '', 'revision': 0}).status_code == 401
    register(client)
    assert client.get(path).json() == {'notes': '', 'doubts': '', 'revision': 0, 'updated_at': None}
    body = {'notes': 'Atomicity: all or nothing.\nMy revision notes.', 'doubts': 'How does rollback work?', 'revision': 0}
    response = client.post(path, json=body)
    assert response.status_code == 200
    saved = response.json()
    assert saved['notes'] == body['notes'] and saved['doubts'] == body['doubts']
    assert saved['revision'] == 1 and saved['updated_at'].endswith('Z')
    assert client.get(path).json() == saved
    assert client.get('/api/study/notes/joins').json()['notes'] == ''
    client.post('/api/auth/logout')
    register(client, 'other-study@example.test')
    assert client.get(path).json()['revision'] == 0
    assert client.post(path, json={**body, 'notes': 'Another learner'}).status_code == 200
    client.post('/api/auth/logout')
    client.post('/api/auth/login', json={'email': 'asha@example.test', 'password': 'correct horse battery staple'})
    assert client.get(path).json() == saved


def test_stale_notes_cannot_overwrite_a_newer_revision_and_can_be_cleared(client):
    register(client)
    path = '/api/study/notes/joins'
    first = {'notes': 'Original', 'doubts': '', 'revision': 0}
    assert client.post(path, json=first).status_code == 200
    assert client.post(path, json={**first, 'notes': 'Stale initial write'}).status_code == 409
    assert client.post(path, json={**first, 'notes': 'New version', 'revision': 1}).json()['revision'] == 2
    assert client.post(path, json={**first, 'notes': 'Stale update', 'revision': 1}).status_code == 409
    assert client.get(path).json()['notes'] == 'New version'
    assert client.post(path, json={'notes': '', 'doubts': '', 'revision': 2}).json()['revision'] == 3
    assert client.get(path).json()['notes'] == ''


def test_note_validation_and_same_origin_boundary(client):
    register(client)
    path = '/api/study/notes/joins'
    body = {'notes': 'x', 'doubts': '', 'revision': 0}
    for bad in [{'notes': 'x' * 20001}, {'doubts': 'x' * 10001}, {'revision': -1}, {'user_id': 'someone-else'}]:
        assert client.post(path, json={**body, **bad}).status_code == 422
    assert client.post('/api/study/notes/Invalid_ID', json=body).status_code == 422
    assert client.post(path, json=body, headers={'origin': 'https://untrusted.example'}).status_code == 403
    assert client.get(path).json()['revision'] == 0
