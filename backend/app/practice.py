import sqlite3
from collections import Counter
from decimal import Decimal
import sqlglot
from .fixtures import populate, SCHEMA, SAMPLE
from .sql import validate_sql, secure_sqlite, UnsafeSQL
from .questions import QUESTIONS, QUESTION_BY_ID


def question_by_id(question_id):
    if question_id not in QUESTION_BY_ID:
        raise ValueError('Question not found.')
    return QUESTION_BY_ID[question_id]


def run_query(sql, variant=0):
    safe = validate_sql(sql, SCHEMA)
    conn = sqlite3.connect(':memory:')
    try:
        populate(conn, variant)
        secure_sqlite(conn, SCHEMA, 1500)
        # SQLite has no YEAR/MONTH/DAY built-ins. Preserve MySQL practice
        # syntax by translating only these vetted date-part expressions.
        parts = {sqlglot.exp.Year: '%Y', sqlglot.exp.Month: '%m', sqlglot.exp.Day: '%d'}
        def date_part(node):
            pattern = parts.get(type(node))
            if pattern:
                value = sqlglot.exp.Anonymous(this='STRFTIME', expressions=[sqlglot.exp.Literal.string(pattern), node.this.copy()])
                return sqlglot.exp.Cast(this=value, to=sqlglot.exp.DataType.build('INT'))
            return node
        def byte_length(node):
            if isinstance(node, sqlglot.exp.Length) and node.args.get('binary'):
                value = sqlglot.exp.Cast(this=node.this.copy(), to=sqlglot.exp.DataType.build('BLOB'))
                return sqlglot.exp.Length(this=value)
            return node
        translated = sqlglot.parse_one(safe, read='mysql').transform(date_part).transform(byte_length).sql(dialect='sqlite')
        cursor = conn.execute(translated)
        rows = cursor.fetchmany(2001)
        if len(rows) > 2000:
            raise ValueError('Practice results exceed the 2,000-row sandbox limit.')
        return {'columns': [c[0] for c in cursor.description], 'rows': [list(r) for r in rows]}
    finally:
        conn.close()


def normalized(rows):
    def value(v):
        if v is None:
            return ('null',)
        if isinstance(v, (int, float)):
            return ('number', Decimal(str(v)).quantize(Decimal('0.000001')))
        return ('string', str(v))
    return [tuple(value(v) for v in row) for row in rows]


def equivalent(actual, expected, ordered=True):
    if len(actual['columns']) != len(expected['columns']):
        return False
    a, e = normalized(actual['rows']), normalized(expected['rows'])
    return a == e if ordered else Counter(a) == Counter(e)


def public_question(q):
    tables = sorted({t.name for t in sqlglot.parse_one(q['solution'], read='mysql').find_all(sqlglot.exp.Table)} & set(SCHEMA))
    return {k: q[k] for k in ('id', 'title', 'description', 'difficulty', 'topics', 'hint')} | {'published_on': q.get('published_on'), 'schema': {t: SCHEMA[t] for t in tables}, 'sample_data': {t: {'columns': list(SCHEMA[t]), 'rows': SAMPLE[t]} for t in tables}, 'expected_output': run_query(q['solution']), 'ordered': q['ordered']}


def check_sample(q, sql):
    actual = run_query(sql)
    expected = run_query(q['solution'])
    matches = equivalent(actual, expected, q['ordered'])
    return actual | {
        'sample_matches': matches,
        'sample_message': 'Your sample result matches. Submit your answer to check all test cases.' if matches else 'Your sample result is different. Compare the columns, rows and sorting with Expected output.',
    }


def grade(q, sql):
    try:
        validate_sql(sql, SCHEMA)
    except UnsafeSQL as exc:
        return {'status': 'Syntax Error', 'message': str(exc), 'tests_passed': 0, 'tests_total': 4}
    passed = 0
    for variant in range(4):
        try:
            actual = run_query(sql, variant)
            expected = run_query(q['solution'], variant)
        except (sqlite3.Error, ValueError) as exc:
            return {'status': 'Execution Error', 'message': 'Sandbox execution failed: ' + str(exc), 'tests_passed': passed, 'tests_total': 4}
        if equivalent(actual, expected, q['ordered']):
            passed += 1
    return {'status': 'Accepted' if passed == 4 else 'Wrong Answer', 'message': 'All sample and hidden datasets passed.' if passed == 4 else 'Check filtering, duplicates, NULL handling and requested ordering. Hidden data is private.', 'tests_passed': passed, 'tests_total': 4}
