"""Independent sample expectations for new lesson semantics, beyond self-grading."""
import pytest
from app.questions import QUESTION_BY_ID
from app.practice import run_query, grade, question_by_id
from app.daily_catalog import DAILY_QUESTIONS
from test_api import client, register


@pytest.mark.parametrize('identifier,variant,expected', [
    (10402, 1, [[1,'2025-01-02'],[2,'2025-01-05'],[3,'2025-02-01'],[4,'2025-02-10']]),
    (10804, 0, [[1,'Notebook',4],[2,'Keyboard',2],[3,'Lamp',2],[4,'Pen',0],[5,'Monitor',1]]),
    (10903, 0, [['Home',1,40,40,40,40],['Office',2,16,8,4,12],['Tech',2,280,140,80,200]]),
    (11202, 0, [[1,'Notebook']]),
    (11306, 1, [[10,'pending']]),
    (11306, 2, [[11,'pending']]),
    (11605, 0, [[1],[3],[3]]),
    (22205, 0, [[1,-12],[2,10],[3,-3],[4,-15],[5,50]]),
    (22305, 0, [[1,-13],[2,10],[3,-4],[4,-16],[5,50]]),
    (24300, 0, [[1,'2025-01'],[2,'2025-01'],[3,'2025-02'],[4,'2025-02'],[5,'2025-03'],[6,'2025-03']]),
    (26201, 0, [[1,4,12],[2,80,200],[3,40,40],[4,4,12],[5,80,200]]),
    (26300, 0, [[1,1,.25,.4,12],[2,2,.75,.8,12],[3,1,.5,.6,12],[4,1,0,.2,12],[5,2,1,1,12]]),
    (26402, 0, [[1,104,104],[2,184,92],[3,120,60],[4,64,32],[5,224,112],[6,240,120]]),
])
def test_new_lessons_match_reviewed_outputs(identifier, variant, expected):
    assert run_query(QUESTION_BY_ID[identifier]['solution'], variant)['rows'] == expected


def test_date_functions_do_not_hardcode_the_sample_year():
    rows = dict(run_query(QUESTION_BY_ID[24000]['solution'], 1)['rows'])
    assert rows[7] == 2024 and rows[8] == rows[9] == rows[10] == 2026


def test_byte_and_character_length_are_distinct_for_utf8():
    byte_counts = dict(run_query(QUESTION_BY_ID[20203]['solution'], 1)['rows'])
    character_counts = dict(run_query(QUESTION_BY_ID[20303]['solution'], 1)['rows'])
    assert byte_counts[6] == 10 and character_counts[6] == 7
    wrong = QUESTION_BY_ID[20203]['solution'].replace('LENGTH(', 'CHAR_LENGTH(')
    assert grade(QUESTION_BY_ID[20203], wrong)['status'] == 'Wrong Answer'


def test_zero_category_denominator_is_null_and_ties_retain_ranks():
    assert dict(run_query(QUESTION_BY_ID[11406]['solution'], 1)['rows'])[7] is None
    ranks = {row[0]: row[1:] for row in run_query(QUESTION_BY_ID[26001]['solution'], 1)['rows']}
    assert ranks[2] == [1,1,1] and ranks[6] == [2,1,1] and ranks[5] == [3,3,2]


def test_new_ids_are_not_dense_positions_or_daily_ids():
    assert question_by_id(10000)['title'] == 'Customer contact directory'
    with pytest.raises(ValueError):
        question_by_id(61)


def test_new_core_and_existing_daily_questions_keep_separate_progress(client):
    register(client)
    detail = client.get('/api/practice/24000').json()
    assert detail['id'] == 24000 and 'solution' not in detail
    for identifier, sql in [(1, QUESTION_BY_ID[1]['solution']), (61, DAILY_QUESTIONS[0]['solution']), (24000, QUESTION_BY_ID[24000]['solution'])]:
        result = client.post(f'/api/practice/{identifier}/submit', json={'sql': sql})
        assert result.status_code == 200 and result.json()['tests_passed'] == 4
    progress = {q['id']: q for q in client.get('/api/practice').json()}
    assert all(progress[identifier]['solved'] for identifier in (1, 61, 24000))
    assert client.get('/api/dashboard').json()['solved'] == 3
