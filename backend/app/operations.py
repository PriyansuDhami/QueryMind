"""Prepared SQL, short-lived approval grants, and scoped dialect execution."""
from datetime import timedelta
import hashlib
import json
import secrets
import sqlite3
import time
from pathlib import Path
import sqlglot
from sqlglot import exp
from sqlalchemy import text, update
from sqlalchemy.engine import make_url
from fastapi import HTTPException
from .auth import digest
from .config import settings
from .connections import resolve, managed_path
from .db import engine_for
from .models import Approval, Query, QueryDetail, Audit, now
from .operation_validation import validate_operation, UnsafeSQL, SAFE_FUNCTIONS
from .schema import inspect_schema
from .sql import scalar, secure_sqlite


def sqlite_steps(operation, access, metadata):
    if operation.operation == 'TRUNCATE':
        table = operation.tree.expressions[0]
        return [f'DELETE FROM {table.sql(dialect="sqlite")}'], ['SQLite implements this reviewed TRUNCATE request as DELETE without resetting integer key sequences.']
    if operation.operation != 'ALTER':
        return [operation.sql], []
    action = operation.tree.args['actions'][0]
    if isinstance(action, (exp.ColumnDef, exp.RenameColumn, exp.AlterRename)):
        return [operation.sql], []
    if access.tables != ['*']:
        raise UnsafeSQL('SQLite rebuilds require authorization for the complete file namespace so incoming relationships cannot be hidden.')
    for table in metadata['tables']:
        if any(f['referred_table'] == operation.target for f in table['foreign_keys']):
            raise UnsafeSQL('This SQLite table has incoming foreign keys. Use a dedicated migration with a backup instead of an automatic rebuild.')
    engine = engine_for(access.read_url)
    try:
        with engine.connect() as conn:
            original = conn.execute(text("SELECT sql FROM sqlite_master WHERE type='table' AND name=:name"), {'name': operation.target}).scalar_one()
            if conn.execute(text("SELECT COUNT(*) FROM sqlite_master WHERE type='trigger' AND tbl_name=:name"), {'name': operation.target}).scalar_one():
                raise UnsafeSQL('SQLite rebuilds of tables with triggers require a dedicated migration.')
            indexes = list(conn.execute(text("SELECT sql FROM sqlite_master WHERE type='index' AND tbl_name=:name AND sql IS NOT NULL"), {'name': operation.target}).scalars())
    finally:
        engine.dispose()
    create = sqlglot.parse_one(original, read='sqlite')
    temporary = 'qm_internal_rebuild_' + secrets.token_hex(6)
    columns = [c.name for c in create.this.expressions if isinstance(c, exp.ColumnDef)]
    if isinstance(action, exp.AddConstraint):
        create.this.set('expressions', create.this.expressions + [c.copy() for c in action.expressions])
    else:
        column_name = action.this.name
        dtype = action.this.args['kind'] if isinstance(action, exp.ModifyColumn) else action.args['dtype']
        for column in create.this.expressions:
            if isinstance(column, exp.ColumnDef) and column.name == column_name:
                column.set('kind', dtype.copy())
    create.this.set('this', exp.Table(this=exp.to_identifier(temporary, quoted=True)))
    quote = lambda n: exp.to_identifier(n, quoted=True).sql(dialect='sqlite')
    selected = ', '.join(quote(c) for c in columns)
    steps = [create.sql(dialect='sqlite'), f'INSERT INTO {quote(temporary)} ({selected}) SELECT {selected} FROM {quote(operation.target)}', f'DROP TABLE {quote(operation.target)}', f'ALTER TABLE {quote(temporary)} RENAME TO {quote(operation.target)}'] + indexes
    return steps, ['SQLite requires a transactional table rebuild for this change. Review every generated step. Incoming foreign keys and triggers are blocked; indexes and all original columns are preserved. Type affinity does not guarantee value conversion.']


def execution_plan(operation, access, metadata):
    if access.dialect == 'sqlite':
        return sqlite_steps(operation, access, metadata)
    warnings = ['MySQL schema operations can implicitly commit and cannot be rolled back. Maintain a backup before approving.'] if access.dialect == 'mysql' and operation.schema_change else []
    return [operation.sql], warnings


def prepare(db, user, database_id, sql, question='SQL workspace query', conversation_id=None):
    access = resolve(db, user.id, database_id)
    metadata = inspect_schema(access)
    operation = validate_operation(sql, metadata, access)
    steps, extra_warnings = execution_plan(operation, access, metadata)
    query = Query(user_id=user.id, database_id=access.id, question=question, sql=operation.sql, schema_hash=metadata['fingerprint'], status='preview')
    db.add(query)
    db.flush()
    db.add(QueryDetail(query_id=query.id, operation=operation.operation, conversation_id=conversation_id))
    token = secrets.token_urlsafe(40)
    confirmation = f'{operation.operation} {operation.target}' if operation.destructive else ''
    # The canonical plan itself is stored, preventing a second model call from changing approved SQL.
    approval = Approval(token_hash=digest(token), user_id=user.id, database_id=access.id, sql=json.dumps({'sql': operation.sql, 'steps': steps}), schema_hash=metadata['fingerprint'], permission_hash=access.permission_hash, operation=operation.operation, confirmation=confirmation, query_id=query.id, expires_at=now() + timedelta(seconds=settings.approval_seconds))
    db.add(approval)
    db.add(Audit(user_id=user.id, action='operation.preview', resource_id=query.id))
    db.commit()
    return {'query_id': query.id, 'database_id': access.id, 'sql': operation.sql, 'operation': operation.operation, 'explanation': operation.explanation, 'warnings': operation.warnings + extra_warnings, 'steps': steps, 'approval_token': token, 'confirmation': confirmation, 'expires_at': approval.expires_at.isoformat() + 'Z', 'schema_hash': metadata['fingerprint'], 'destructive': operation.destructive}


def sqlite_connection(access, read_only):
    path = Path(make_url(access.read_url if read_only else access.write_url).database).resolve()
    if access.managed and path != managed_path(access.id):
        raise UnsafeSQL('Managed database location changed.')
    conn = sqlite3.connect(path.as_uri() + ('?mode=ro' if read_only else '?mode=rw'), uri=True, timeout=3)
    conn.execute('PRAGMA foreign_keys=ON')
    conn.execute('PRAGMA busy_timeout=3000')
    deadline = time.monotonic() + settings.query_timeout_ms / 1000
    remaining = [2_000_000]
    def progress():
        remaining[0] -= 1000
        return int(remaining[0] <= 0 or time.monotonic() > deadline)
    conn.set_progress_handler(progress, 1000)
    return conn


def count_sql(operation, dialect):
    if operation.operation not in ('UPDATE', 'DELETE'):
        return None
    where = operation.tree.args['where'].sql(dialect=dialect)
    table = operation.tree.this.sql(dialect=dialect)
    inner = sqlglot.parse_one(f'SELECT 1 FROM {table} {where}', read=dialect).limit(settings.max_affected_rows + 1).sql(dialect=dialect)
    return f'SELECT COUNT(*) FROM ({inner}) AS qm_count'


def redact_error(error, access):
    message = str(getattr(error, 'orig', error))[:2000]
    for url in (access.read_url, access.write_url):
        if url:
            parsed = make_url(url)
            message = message.replace(url, '[database]')
            if parsed.password:
                message = message.replace(parsed.password, '[redacted]')
    # SQLAlchemy statement/parameter dumps are excluded by using .orig above.
    return message


def execute_validated(operation, access, metadata, steps):
    start = time.perf_counter()
    columns, rows, affected, matching = [], [], 0, None
    if access.dialect == 'sqlite':
        conn = sqlite_connection(access, operation.operation == 'SELECT')
        try:
            if operation.operation == 'SELECT':
                allowed = {t['name']: {} for t in metadata['tables']}
                secure_sqlite(conn, allowed, settings.query_timeout_ms)
                cursor = conn.execute(operation.sql)
                columns, rows = [c[0] for c in cursor.description], cursor.fetchmany(settings.row_limit)
            else:
                conn.execute('BEGIN IMMEDIATE')
                count = count_sql(operation, 'sqlite')
                if count:
                    matching = conn.execute(count).fetchone()[0]
                    if matching > settings.max_affected_rows:
                        raise UnsafeSQL('Matching rows exceed the mutation budget. Narrow the WHERE condition.')
                allowed = {t['name'] for t in metadata['tables']} | {operation.target}
                if operation.schema_change:
                    for statement in steps:
                        for table_ref in sqlglot.parse_one(statement, read='sqlite').find_all(exp.Table):
                            if table_ref.name.startswith('qm_internal_rebuild_') or isinstance(table_ref.parent, exp.AlterRename):
                                allowed.add(table_ref.name)
                def authorize(action, a, b, namespace, source):
                        if action == sqlite3.SQLITE_SELECT:
                            return sqlite3.SQLITE_OK
                        internal = a in ('sqlite_master', 'sqlite_schema', 'sqlite_temp_master', 'sqlite_sequence') and operation.schema_change
                        if action == sqlite3.SQLITE_READ and (a in allowed or internal) and (namespace in ('main', None) or internal and namespace == 'temp'):
                            return sqlite3.SQLITE_OK
                        permissions = {sqlite3.SQLITE_INSERT: 'INSERT', sqlite3.SQLITE_UPDATE: 'UPDATE', sqlite3.SQLITE_DELETE: 'DELETE'}
                        if action in permissions and (namespace == 'main' or internal and namespace == 'temp') and (internal or a in allowed and (permissions[action] in access.permissions or operation.schema_change or operation.operation == 'TRUNCATE')):
                            return sqlite3.SQLITE_OK
                        internal_function = operation.schema_change and ((b or '').lower().startswith('sqlite_rename_') or (b or '').upper() in {'PRINTF', 'SUBSTR', 'SQLITE_DROP_COLUMN'})
                        if action == sqlite3.SQLITE_FUNCTION and ((b or '').upper() in SAFE_FUNCTIONS or internal_function):
                            return sqlite3.SQLITE_OK
                        ddl_actions = {sqlite3.SQLITE_CREATE_TABLE, sqlite3.SQLITE_DROP_TABLE, sqlite3.SQLITE_CREATE_INDEX, sqlite3.SQLITE_DROP_INDEX, sqlite3.SQLITE_CREATE_VIEW, sqlite3.SQLITE_DROP_VIEW, sqlite3.SQLITE_ALTER_TABLE}
                        if action in ddl_actions and operation.schema_change:
                            target = b if action in (sqlite3.SQLITE_CREATE_INDEX, sqlite3.SQLITE_DROP_INDEX, sqlite3.SQLITE_ALTER_TABLE) else a
                            if target in allowed:
                                return sqlite3.SQLITE_OK
                        if action == sqlite3.SQLITE_REINDEX and operation.schema_change:
                            return sqlite3.SQLITE_OK
                        return sqlite3.SQLITE_DENY
                conn.set_authorizer(authorize)
                for sql in steps:
                    cursor = conn.execute(sql)
                    affected = max(affected, max(cursor.rowcount, 0))
                conn.set_authorizer(None)
                if affected > settings.max_affected_rows and operation.operation in ('INSERT', 'UPDATE', 'DELETE'):
                    raise UnsafeSQL('Affected rows exceed the mutation budget; changes were rolled back.')
                if conn.execute('PRAGMA foreign_key_check').fetchone():
                    raise UnsafeSQL('Foreign-key integrity check failed; changes were rolled back.')
                conn.commit()
        except Exception:
            conn.set_authorizer(None)
            conn.rollback()
            raise
        finally:
            conn.close()
    else:
        engine = engine_for(access.read_url if operation.operation == 'SELECT' else access.write_url)
        try:
            with engine.connect() as conn:
                with conn.begin():
                    if access.dialect == 'postgres':
                        conn.exec_driver_sql(f'SET LOCAL statement_timeout = {int(settings.query_timeout_ms)}')
                        conn.exec_driver_sql(f'SET LOCAL lock_timeout = {int(settings.query_timeout_ms)}')
                        if operation.operation == 'SELECT':
                            conn.exec_driver_sql('SET TRANSACTION READ ONLY')
                    elif access.dialect == 'mysql':
                        conn.exec_driver_sql(f'SET SESSION MAX_EXECUTION_TIME={int(settings.query_timeout_ms)}')
                        conn.exec_driver_sql('SET SESSION innodb_lock_wait_timeout=3')
                        if operation.operation == 'SELECT':
                            conn.exec_driver_sql('START TRANSACTION READ ONLY')
                        elif not operation.schema_change:
                            for table in operation.tree.find_all(exp.Table):
                                engine_name = conn.execute(text('SELECT ENGINE FROM information_schema.TABLES WHERE TABLE_SCHEMA=:schema AND TABLE_NAME=:name'), {'schema': table.db or make_url(access.write_url).database, 'name': table.name}).scalar()
                                if engine_name and engine_name.upper() != 'INNODB':
                                    raise UnsafeSQL('Mutations require transactional InnoDB tables.')
                    elif access.dialect == 'tsql':
                        conn.exec_driver_sql(f'SET LOCK_TIMEOUT {int(settings.query_timeout_ms)}')
                        conn.connection.driver_connection.timeout = max(1, settings.query_timeout_ms // 1000)
                    count = count_sql(operation, access.dialect)
                    if count:
                        matching = conn.exec_driver_sql(count).scalar_one()
                        if matching > settings.max_affected_rows:
                            raise UnsafeSQL('Matching rows exceed the mutation budget.')
                    for sql in steps:
                        # No untrusted string interpolation or external bind values enter SQL here:
                        # the complete AST has been validated and canonicalized before approval.
                        result = conn.exec_driver_sql(sql)
                        if result.returns_rows:
                            columns, rows = list(result.keys()), result.fetchmany(settings.row_limit)
                        else:
                            affected = max(affected, max(result.rowcount, 0))
                    if affected > settings.max_affected_rows and operation.operation in ('INSERT', 'UPDATE', 'DELETE'):
                        raise UnsafeSQL('Mutation row budget exceeded; transaction rolled back.')
        finally:
            engine.dispose()
    return {'columns': columns, 'rows': [[scalar(v) for v in row] for row in rows], 'row_count': len(rows), 'affected_rows': affected, 'matching_rows': matching, 'duration_ms': round((time.perf_counter() - start) * 1000, 1), 'sql': operation.sql, 'operation': operation.operation, 'schema_changed': operation.schema_change}


def approve_and_execute(db, user, token, confirmation):
    approval = db.get(Approval, digest(token))
    if not approval or approval.user_id != user.id:
        raise HTTPException(404, 'Approval not found.')
    if approval.consumed or approval.expires_at < now():
        raise HTTPException(409, 'Approval expired or was already used. Generate a new preview.')
    if approval.confirmation and confirmation != approval.confirmation:
        raise HTTPException(422, f'Type the exact confirmation: {approval.confirmation}')
    access = resolve(db, user.id, approval.database_id)
    metadata = inspect_schema(access)
    if metadata['fingerprint'] != approval.schema_hash or access.permission_hash != approval.permission_hash:
        raise HTTPException(409, 'Schema or permissions changed. Review a fresh preview before execution.')
    plan = json.loads(approval.sql)
    operation = validate_operation(plan['sql'], metadata, access)
    # Atomic consumption prevents concurrent requests or retries from executing twice.
    consumed = db.execute(update(Approval).where(Approval.token_hash == approval.token_hash, Approval.consumed == False).values(consumed=True))
    if consumed.rowcount != 1:
        db.rollback()
        raise HTTPException(409, 'Approval was already used.')
    db.commit()
    query = db.get(Query, approval.query_id)
    detail = db.get(QueryDetail, query.id)
    try:
        result = execute_validated(operation, access, metadata, plan['steps'])
        query.status = 'executed'
        detail.error = None
    except Exception as exc:
        error = redact_error(exc, access)
        query.status = 'error'
        detail.error = error
        db.add(Audit(user_id=user.id, action='operation.failed', resource_id=query.id))
        db.commit()
        raise HTTPException(422, {'message': 'Database execution failed. The actual database diagnostic is shown below. If the connection was interrupted during a commit, check the database before retrying.', 'database_error': error, 'query_id': query.id})
    db.add(Audit(user_id=user.id, action='operation.executed', resource_id=query.id))
    db.commit()
    try:
        schema = inspect_schema(access) if result['schema_changed'] else None
    except Exception as exc:
        schema = None
        result['warning'] = 'Execution succeeded, but schema refresh failed: ' + redact_error(exc, access)
    return result | {'query_id': query.id, 'database_id': access.id, 'schema': schema}
