"""Opt-in real database/model gates. Only use the dedicated synthetic test containers."""
import asyncio
import json
import os
import uuid
import pytest
from app import ai, rag
from app.connections import DatabaseAccess
from app.schema import inspect_schema
from app.operation_validation import validate_operation, UnsafeSQL
from app.operations import execute_validated, execution_plan
from app.conversations import chat_workflow


def access_for(dialect):
    prefix = 'QM_' + dialect.upper()
    read_url, write_url = os.getenv(prefix + '_READ_URL'), os.getenv(prefix + '_WRITE_URL')
    if not read_url or not write_url:
        pytest.skip(f'{dialect}: explicit isolated read/write test URLs are not configured')
    if '127.0.0.1:53306/qm_test' not in read_url and '127.0.0.1:55432/qm_test' not in read_url:
        pytest.fail('Live tests accept only the documented synthetic loopback test databases.')
    return DatabaseAccess(str(uuid.uuid4()), 'Synthetic dialect gate', read_url, write_url, {'SELECT', 'CREATE', 'ALTER', 'INSERT', 'UPDATE', 'DELETE', 'DROP', 'TRUNCATE'}, ['*'], ['qm_test'] if dialect == 'mysql' else ['university'])


def run(access, sql):
    metadata = inspect_schema(access)
    operation = validate_operation(sql, metadata, access)
    steps, warnings = execution_plan(operation, access, metadata)
    return execute_validated(operation, access, metadata, steps)


@pytest.mark.parametrize('dialect', ['mysql', 'postgres'])
def test_actual_connection_introspection_validation_and_execution(dialect):
    access = access_for(dialect)
    suffix = uuid.uuid4().hex[:8]
    departments, employees = f'departments_{suffix}', f'employees_{suffix}'
    try:
        run(access, f'CREATE TABLE {departments}(id INTEGER PRIMARY KEY,name VARCHAR(100))')
        run(access, f'CREATE TABLE {employees}(id INTEGER PRIMARY KEY,name VARCHAR(100),department_id INTEGER,salary DECIMAL(10,2),FOREIGN KEY(department_id) REFERENCES {departments}(id))')
        run(access, f"INSERT INTO {departments}(id,name) VALUES(1,'Engineering')")
        run(access, f"INSERT INTO {employees}(id,name,department_id,salary) VALUES(1,'Asha',1,100),(2,'Mira',1,200)")
        run(access, f'ALTER TABLE {employees} ADD COLUMN email VARCHAR(100)')
        run(access, f'CREATE INDEX idx_{suffix} ON {employees}(name)')
        assert run(access, f'SELECT d.name,COUNT(*) AS n FROM {employees} e JOIN {departments} d ON d.id=e.department_id GROUP BY d.name')['rows'] == [['Engineering', 2]]
        assert run(access, f'SELECT name FROM {employees} WHERE salary>(SELECT AVG(salary) FROM {employees}) ORDER BY name')['rows'] == [['Mira']]
        assert run(access, f"UPDATE {employees} SET salary=150 WHERE id=1")['affected_rows'] == 1
        assert run(access, f'DELETE FROM {employees} WHERE id=2')['affected_rows'] == 1
        metadata = inspect_schema(access)
        assert next(t for t in metadata['tables'] if t['name'] == employees)['foreign_keys']
        run(access, f'ALTER TABLE {employees} RENAME COLUMN name TO employee_name')
        type_change = f'ALTER TABLE {employees} MODIFY COLUMN salary DECIMAL(12,2)' if dialect == 'mysql' else f'ALTER TABLE {employees} ALTER COLUMN salary TYPE DECIMAL(12,2)'
        run(access, type_change)
        assert run(access, f'SELECT employee_name FROM {employees} ORDER BY id')['rows'] == [['Asha']]
        with pytest.raises(UnsafeSQL):
            validate_operation(f'SELECT missing FROM {employees}', metadata, access)
        with pytest.raises(UnsafeSQL):
            validate_operation('SELECT * FROM information_schema.tables', metadata, access)
        with pytest.raises(UnsafeSQL):
            validate_operation(f'SELECT * FROM {employees};DROP TABLE {employees}', metadata, access)
        assert asyncio.run(ai.load_mcp_schema(access))['database_id'] == access.id
    finally:
        for name in (employees, departments):
            if any(t['name'] == name for t in inspect_schema(access)['tables']):
                run(access, f'DROP TABLE {name}')


@pytest.mark.parametrize('dialect', ['mysql', 'postgres'])
def test_actual_llama_sql_generation_for_dialect(dialect):
    if os.getenv('QM_TEST_LIVE_AI') != '1':
        pytest.skip('Explicit QM_TEST_LIVE_AI=1 required for actual model inference.')
    access = access_for(dialect)
    table = 'students_' + uuid.uuid4().hex[:8]
    try:
        for instruction, operation in [(f'Create a table named {table} with id INTEGER PRIMARY KEY and name VARCHAR(100).', 'CREATE'), (f'Show id and name from {table}, ordered by id.', 'SELECT')]:
            metadata = asyncio.run(ai.load_mcp_schema(access))
            result = chat_workflow.invoke({'access': access, 'metadata': metadata, 'attempts': 0, 'prompt': {'dialect': access.dialect, 'permissions': sorted(access.permissions), 'live_schema': metadata['tables'], 'verified_examples': [], 'conversation': [], 'user_message': instruction, 'editor_sql': '', 'actual_diagnostic': None}})
            assert not result.get('error'), result.get('error')
            validated = validate_operation(result['answer']['sql'], metadata, access)
            assert validated.operation == operation
            run(access, validated.sql)
    finally:
        if any(t['name'] == table for t in inspect_schema(access)['tables']):
            run(access, f'DROP TABLE {table}')
