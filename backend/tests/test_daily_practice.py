from datetime import date, datetime, timedelta, timezone
import pytest
from app import daily_practice
from app.daily_catalog import DAILY_QUESTIONS
from app.questions import QUESTIONS
from app.practice import grade, public_question
from app.db import get_db
from app.main import app
from test_api import client, register


@pytest.mark.parametrize('question', DAILY_QUESTIONS, ids=lambda q: str(q['id']))
def test_daily_reference_passes_all_four_datasets(question):
    assert grade(question, question['solution'])['tests_passed'] == 4
    detail = public_question(question)
    assert detail['schema'] and 'solution' not in detail


def test_catalog_is_new_and_precise():
    all_questions = QUESTIONS + DAILY_QUESTIONS
    assert len({daily_practice.sql_hash(q['solution']) for q in all_questions}) == len(all_questions)
    assert len({q['title'].casefold() for q in all_questions}) == len(all_questions)
    assert public_question(DAILY_QUESTIONS[0])['expected_output']['rows'] == [[1, 'Asha Rao', 'asha@example.test'], [2, 'Leo Chen', 'leo@example.test'], [4, 'Noah Kim', 'noah@example.test']]


def test_release_once_each_day_catchup_and_future_protection(monkeypatch, client):
    day = date(2026, 12, 10)
    monkeypatch.setattr(daily_practice, 'current_day', lambda: day)
    register(client)
    first = client.get('/api/practice').json()
    assert len(first) == len(QUESTIONS) + 1 and first[-1]['id'] == 61
    assert first[-1]['published_on'] == day.isoformat()
    assert 'solution' not in str(first)
    for _ in range(3):
        assert len(client.get('/api/practice').json()) == len(QUESTIONS) + 1
    daily = client.get('/api/practice/daily').json()
    assert daily['question']['id'] == 61
    assert daily['next_release_at'] == '2026-12-11T00:00:00+05:30'
    for path in ['/api/practice/62', '/api/practice/62/solution']:
        assert client.get(path).status_code == 404
    for action in ['run', 'submit']:
        assert client.post('/api/practice/62/' + action, json={'sql': 'SELECT 1'}).status_code == 404
    day += timedelta(days=3)
    assert len(client.get('/api/practice').json()) == len(QUESTIONS) + 4
    assert client.get('/api/practice/daily').json()['question']['id'] == 64
    assert client.get('/api/dashboard').json()['question_count'] == len(QUESTIONS) + 4
    assert len(client.get('/api/practice').json()) == len(QUESTIONS) + 4


def test_daily_submit_real_worker_and_private_progress(client):
    register(client)
    detail = client.get('/api/practice/61').json()
    assert detail['id'] == 61 and 'solution' not in detail
    response = client.post('/api/practice/61/submit', json={'sql': DAILY_QUESTIONS[0]['solution']})
    assert response.status_code == 200, response.text
    assert response.json()['tests_passed'] == 4
    assert client.get('/api/practice').json()[-1]['solved']
    assert client.get('/api/dashboard').json()['solved'] == 1
    client.post('/api/auth/logout')
    register(client, 'new-daily@example.test')
    assert not client.get('/api/practice').json()[-1]['solved']
    assert client.get('/api/practice/61/solution').json()['sql'] == DAILY_QUESTIONS[0]['solution']


def test_queue_exhaustion_is_honest_and_admin_can_extend(monkeypatch, client):
    day = date(2026, 12, 10)
    monkeypatch.setattr(daily_practice, 'current_day', lambda: day)
    register(client)
    client.get('/api/practice')
    day += timedelta(days=40)
    status = client.get('/api/practice/daily').json()
    assert status['question'] is None and status['next_release_at'] is None
    assert len(client.get('/api/practice').json()) == len(QUESTIONS) + len(DAILY_QUESTIONS)
    dependency = app.dependency_overrides[get_db]()
    db = next(dependency)
    try:
        question = DAILY_QUESTIONS[0] | {'title': 'Customer city labels', 'description': 'Return id and city ordered by id.', 'solution': 'SELECT id,city FROM customers ORDER BY id'}
        appended = daily_practice.append_question(db, question)
        assert appended['id'] == 91
        assert appended['publish_on'] == (day + timedelta(days=1)).isoformat()
        with pytest.raises(ValueError, match='already'):
            daily_practice.append_question(db, question)
        with pytest.raises(ValueError, match='Reference SQL'):
            daily_practice.append_question(db, question | {'solution': 'DELETE FROM customers'})
    finally:
        dependency.close()
    assert client.get('/api/practice/91').status_code == 404
    day += timedelta(days=1)
    assert client.get('/api/practice/daily').json()['question']['id'] == 91
    assert client.get('/api/practice/91').status_code == 200


def test_india_midnight_boundary(monkeypatch):
    instant = datetime(2026, 12, 10, 18, 29, 59, tzinfo=timezone.utc)
    class Clock(datetime):
        @classmethod
        def now(cls, tz=None):
            return instant
    monkeypatch.setattr(daily_practice, 'datetime', Clock)
    assert daily_practice.current_day() == date(2026, 12, 10)
    instant += timedelta(seconds=1)
    assert daily_practice.current_day() == date(2026, 12, 11)


def test_daily_imports_skip_the_reserved_lesson_namespace(client):
    import json
    from app.models import DailyQuestion
    register(client)
    client.get('/api/practice')
    dependency = app.dependency_overrides[get_db]()
    db = next(dependency)
    try:
        sentinel = DAILY_QUESTIONS[0] | {'id': 9999, 'title': 'Boundary sentinel', 'solution': 'SELECT id FROM customers WHERE id=345678 ORDER BY id'}
        db.add(DailyQuestion(id=9999, publish_on=daily_practice.current_day() + timedelta(days=90), content=json.dumps(sentinel), sql_hash=daily_practice.sql_hash(sentinel['solution'])))
        db.commit()
        imported = sentinel | {'title': 'Boundary successor', 'solution': 'SELECT id FROM customers WHERE id=345679 ORDER BY id'}
        result = daily_practice.append_question(db, imported)
        assert result['id'] == 1000000
    finally:
        dependency.close()
