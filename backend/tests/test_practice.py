from collections import Counter
import pytest
from app.questions import QUESTIONS
from app.practice import grade, run_query, equivalent, public_question
from expected_samples import EXPECTED


def test_bank_distribution():
    assert Counter(q['difficulty'] for q in QUESTIONS[:60]) == {'Easy': 20, 'Medium': 25, 'Hard': 15}
    assert len(set(q['title'] for q in QUESTIONS)) == len(QUESTIONS)
    assert len(set(q['id'] for q in QUESTIONS)) == len(QUESTIONS)
    assert min(Counter(topic for q in QUESTIONS for topic in q['topics']).values()) >= 7


@pytest.mark.parametrize('q', QUESTIONS, ids=lambda q: str(q['id']))
def test_reference_on_all_datasets(q):
    if q['id'] in EXPECTED:
        assert run_query(q['solution'])['rows'] == EXPECTED[q['id']]
    result = grade(q, q['solution'])
    assert result['status'] == 'Accepted', result
    public = public_question(q)
    assert 'solution' not in public
    assert 'hidden' not in public


def test_semantic_grading_and_hidden_checks():
    assert grade(QUESTIONS[0], 'SELECT c.id AS customer,c.name AS person FROM customers c ORDER BY c.id')['status'] == 'Accepted'
    assert grade(QUESTIONS[0], 'SELECT id,name FROM customers WHERE id<=5 ORDER BY id')['status'] == 'Wrong Answer'
    assert grade(QUESTIONS[0], 'DELETE FROM customers')['status'] == 'Syntax Error'
    assert not equivalent({'columns': ['a'], 'rows': [[1], [1], [None]]}, {'columns': ['x'], 'rows': [[1], [None]]}, False)
    assert equivalent({'columns': ['a'], 'rows': [[None], [1]]}, {'columns': ['x'], 'rows': [[1], [None]]}, False)
    assert not equivalent({'columns': ['a'], 'rows': [[None], [1]]}, {'columns': ['x'], 'rows': [[1], [None]]}, True)
