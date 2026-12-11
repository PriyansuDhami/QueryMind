import pytest
from app.sql import validate_sql, UnsafeSQL, execute
from app.fixtures import SCHEMA
from app.schema import seed_local, inspect_schema, schema_mapping


@pytest.mark.parametrize('sql', [
    'DROP TABLE customers', 'SELECT * FROM customers; SELECT 1', 'SELECT password FROM customers',
    'SELECT * FROM users', 'SELECT * FROM other.customers', "SELECT LOAD_FILE('/etc/passwd')",
    'SELECT SLEEP(10)', 'SELECT @@version', 'SELECT * FROM customers INTO OUTFILE "/tmp/out"',
    'SELECT * FROM customers FOR UPDATE', 'WITH RECURSIVE x AS (SELECT 1 UNION ALL SELECT 1 FROM x) SELECT * FROM x',
    'SELECT unknown_function(id) FROM customers', 'SELECT a.nope FROM customers a',
    'WITH x AS (SELECT missing FROM customers) SELECT * FROM x',
    "SELECT 1 /*! INTO OUTFILE '/tmp/owned' */", 'SELECT /*+ MAX_EXECUTION_TIME(0) */ * FROM customers',
])
def test_rejects_unsafe_or_unknown(sql):
    with pytest.raises(UnsafeSQL):
        validate_sql(sql, SCHEMA)


@pytest.mark.parametrize('sql', [
    'SELECT name FROM customers',
    'SELECT c.name, COUNT(*) AS n FROM customers c JOIN orders o ON c.id=o.customer_id GROUP BY c.id,c.name',
    'WITH totals AS (SELECT customer_id, SUM(total) AS value FROM orders GROUP BY customer_id) SELECT * FROM totals',
    'SELECT id, ROW_NUMBER() OVER (ORDER BY total DESC,id) AS r FROM orders',
])
def test_valid_queries(sql):
    assert 'LIMIT 500' in validate_sql(sql, SCHEMA, 500)


def test_live_schema_and_execution():
    seed_local()
    meta = inspect_schema()
    assert len(meta['tables']) == 4
    assert sum(len(t['foreign_keys']) for t in meta['tables']) == 3
    output = execute('SELECT name FROM customers ORDER BY id', schema_mapping(meta))
    assert output['rows'][0] == ['Asha Rao']
    assert output['row_count'] == 5
