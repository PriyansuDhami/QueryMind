"""Opt-in gate: run only against the synthetic Compose commerce database."""
import os
import pytest
from app.config import settings
from app.db import engine_for
from app.schema import inspect_schema, schema_mapping
from app.sql import execute
from app.questions import QUESTIONS
from expected_samples import EXPECTED

pytestmark = pytest.mark.skipif(os.getenv('QM_TEST_MYSQL') != '1', reason='Requires running synthetic MySQL Compose database and QM_TEST_MYSQL=1')


def test_mysql_metadata_and_least_privilege():
    assert settings.query_database_url.startswith('mysql')
    engine = engine_for(settings.query_database_url)
    try:
        with engine.connect() as conn:
            grants = ' '.join(str(row[0]) for row in conn.exec_driver_sql('SHOW GRANTS FOR CURRENT_USER'))
            assert 'GRANT SELECT ON `commerce`.*' in grants
            assert all(word not in grants for word in ('ALL PRIVILEGES', 'GRANT INSERT', 'GRANT UPDATE', 'GRANT FILE'))
            with pytest.raises(Exception):
                conn.exec_driver_sql('CREATE TEMPORARY TABLE qm_permission_probe(id INT)')
        assert sum(len(t['foreign_keys']) for t in inspect_schema()['tables']) == 3
    finally:
        engine.dispose()


@pytest.mark.parametrize('q', QUESTIONS, ids=lambda q: str(q['id']))
def test_mysql_reference_sample_parity(q):
    result = execute(q['solution'], schema_mapping(inspect_schema()))
    assert result['rows'] == EXPECTED[q['id']]
