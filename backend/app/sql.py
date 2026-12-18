import sqlite3
import time
from pathlib import Path
from decimal import Decimal
from datetime import date, datetime
import sqlglot
from sqlglot import exp
from sqlglot.optimizer.qualify import qualify
from sqlglot.optimizer.scope import traverse_scope
from sqlalchemy import text
from sqlalchemy.engine import make_url
from .config import settings
from .db import engine_for


class UnsafeSQL(ValueError):
    pass


FUNCTIONS = set('COUNT SUM AVG MIN MAX COALESCE NULLIF IF IFNULL ABS ROUND CEIL CEILING FLOOR LOWER UPPER LENGTH CHAR_LENGTH CHARACTER_LENGTH CONCAT CONCAT_WS TRIM LTRIM RTRIM SUBSTRING LEFT RIGHT REPLACE CAST TRY_CAST DATE YEAR MONTH DAY DAYOFMONTH DATE_FORMAT STRFTIME EXTRACT ROW_NUMBER RANK DENSE_RANK LAG LEAD FIRST_VALUE LAST_VALUE NTH_VALUE NTILE PERCENT_RANK CUME_DIST GREATEST LEAST POWER SQRT MOD GROUP_CONCAT ARRAY_AGG'.split())


FUNCTIONS |= {'AND', 'OR', 'EXISTS', 'LIKE', 'CASE'}
# SQLGlot normalizes MySQL YEAR/MONTH/DAY and DATE_FORMAT into these
# read-only date-conversion nodes before SQLite translation.
FUNCTIONS |= {'TS_OR_DS_TO_DATE', 'TS_OR_DS_TO_TIMESTAMP', 'TIME_TO_STR'}


def validate_sql(sql: str, schema: dict, row_limit: int | None = None):
    if not sql.strip() or len(sql) > 20000:
        raise UnsafeSQL('Enter a single SELECT query under 20,000 characters.')
    try:
        if '/*!' in sql or '/*M!' in sql.upper():
            raise UnsafeSQL('Executable SQL comments are prohibited.')
        statements = sqlglot.parse(sql, read='mysql')
        if len(statements) != 1 or not isinstance(statements[0], (exp.Select, exp.Union, exp.Intersect, exp.Except)):
            raise UnsafeSQL('Only one read-only SELECT statement is allowed.')
        tree = statements[0]
        for node in tree.walk():
            node.comments = None
            if isinstance(node, exp.Hint):
                raise UnsafeSQL('Optimizer hints are disabled.')
        blocked = ('Insert', 'Update', 'Delete', 'Drop', 'Create', 'Alter', 'Command', 'Into', 'Lock', 'Set', 'Transaction', 'Grant', 'Revoke', 'Use', 'Parameter', 'SessionParameter', 'WithRecursive', 'LoadData', 'Copy', 'Merge')
        classes = tuple(getattr(exp, n) for n in blocked if hasattr(exp, n))
        if any(isinstance(n, classes) for n in tree.walk()):
            raise UnsafeSQL('Writes, locks, variables, and administrative operations are prohibited.')
        if any(w.args.get('recursive') for w in tree.find_all(exp.With)):
            raise UnsafeSQL('Recursive queries are disabled.')
        if len(list(tree.find_all(exp.Join))) > 8:
            raise UnsafeSQL('At most eight joins are allowed.')
        for t in tree.find_all(exp.Table):
            if t.db or t.catalog or not isinstance(t.this, exp.Identifier):
                raise UnsafeSQL('Cross-database and dynamic table references are prohibited.')
        for f in tree.find_all(exp.Func):
            name = f.name.upper() if isinstance(f, exp.Anonymous) else f.sql_name().upper()
            if name not in FUNCTIONS:
                raise UnsafeSQL(f'Function {name} is not allowed.')
        for scope in traverse_scope(tree):
            for source in scope.sources.values():
                if isinstance(source, exp.Table) and source.name not in schema:
                    raise UnsafeSQL(f'Table {source.name} is not authorized.')
        qualified = qualify(tree, dialect='mysql', schema=schema, validate_qualify_columns=True, allow_partial_qualification=False)
        if row_limit:
            current = qualified.args.get('limit')
            if current is None:
                qualified = qualified.limit(row_limit)
            elif not isinstance(current.expression, exp.Literal) or not current.expression.is_int or int(current.expression.this) > row_limit:
                qualified.set('limit', exp.Limit(expression=exp.Literal.number(row_limit)))
        return qualified.sql(dialect='mysql')
    except UnsafeSQL:
        raise
    except Exception as exc:
        raise UnsafeSQL(f'SQL validation failed: {exc}') from exc


def scalar(value):
    if isinstance(value, Decimal):
        return float(value)
    if isinstance(value, (date, datetime)):
        return value.isoformat()
    if isinstance(value, bytes):
        return '[binary]'
    return value


def secure_sqlite(conn, schema, deadline_ms=3000):
    """Database boundary in addition to AST checks; permit SELECT/READ and safe functions only."""
    deadline = time.monotonic() + deadline_ms / 1000
    remaining = [1_000_000]
    def progress():
        remaining[0] -= 1000
        return int(remaining[0] <= 0 or time.monotonic() > deadline)
    conn.set_progress_handler(progress, 1000)
    def authorize(action, arg1, arg2, database, source):
        if action == sqlite3.SQLITE_SELECT:
            return sqlite3.SQLITE_OK
        if action == sqlite3.SQLITE_READ and arg1 in schema and (database == 'main' or (database is None and arg2 == '')):
            return sqlite3.SQLITE_OK
        if action == sqlite3.SQLITE_FUNCTION and (arg2 or '').upper() in FUNCTIONS:
            return sqlite3.SQLITE_OK
        return sqlite3.SQLITE_DENY
    conn.execute('PRAGMA query_only=ON')
    conn.set_authorizer(authorize)


def execute(sql, schema):
    safe = validate_sql(sql, schema, settings.row_limit)
    start = time.perf_counter()
    if settings.query_database_url.startswith('sqlite'):
        path = Path(make_url(settings.query_database_url).database).resolve()
        conn = sqlite3.connect(path.as_uri() + '?mode=ro', uri=True)
        try:
            secure_sqlite(conn, schema, settings.query_timeout_ms)
            cursor = conn.execute(sqlglot.transpile(safe, read='mysql', write='sqlite')[0])
            columns, rows = [c[0] for c in cursor.description], cursor.fetchmany(settings.row_limit)
        finally:
            conn.close()
    else:
        engine = engine_for(settings.query_database_url)
        try:
            with engine.connect() as conn:
                conn.exec_driver_sql(f'SET SESSION MAX_EXECUTION_TIME={int(settings.query_timeout_ms)}')
                conn.exec_driver_sql('SET TRANSACTION READ ONLY')
                conn.exec_driver_sql('START TRANSACTION READ ONLY')
                result = conn.execute(text(safe))
                columns, rows = list(result.keys()), result.fetchmany(settings.row_limit)
                conn.rollback()
        finally:
            engine.dispose()
    return {'columns': columns, 'rows': [[scalar(v) for v in row] for row in rows], 'row_count': len(rows), 'limit': settings.row_limit, 'duration_ms': round((time.perf_counter() - start) * 1000, 1), 'sql': safe}
