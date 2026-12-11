from app.practice import check_sample
from app.questions import QUESTIONS
from test_api import client, register


def test_sample_feedback_matches_grading_without_exposing_hidden_data():
    correct = check_sample(QUESTIONS[0], 'SELECT id,name FROM customers ORDER BY id')
    assert correct['sample_matches'] is True
    assert len(correct['rows']) == 5
    assert 'Submit' in correct['sample_message']
    wrong_columns = check_sample(QUESTIONS[0], 'SELECT id FROM customers ORDER BY id')
    assert wrong_columns['sample_matches'] is False
    wrong_order = check_sample(QUESTIONS[0], 'SELECT id,name FROM customers ORDER BY id DESC')
    assert wrong_order['sample_matches'] is False
    assert 'hidden' not in str(correct)


def test_real_worker_returns_sample_feedback_without_marking_progress(client):
    register(client)
    response = client.post('/api/practice/1/run', json={'sql': 'SELECT id FROM customers ORDER BY id'})
    assert response.status_code == 200, response.text
    assert response.json()['sample_matches'] is False
    response = client.post('/api/practice/1/run', json={'sql': 'SELECT id,name FROM customers ORDER BY id'})
    assert response.json()['sample_matches'] is True
    progress = client.get('/api/practice').json()[0]
    assert progress['attempts'] == 0 and not progress['solved']


def test_sample_match_is_not_full_acceptance(client):
    register(client)
    sql = 'SELECT id,name FROM customers WHERE id<=5 ORDER BY id'
    assert client.post('/api/practice/1/run', json={'sql': sql}).json()['sample_matches'] is True
    assert client.post('/api/practice/1/submit', json={'sql': sql}).json()['status'] == 'Wrong Answer'
