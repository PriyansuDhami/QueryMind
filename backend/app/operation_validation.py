"""Dialect-aware authorization, independent of model suggestions and retrieval."""
from dataclasses import dataclass
import re
import sqlglot
from sqlglot import exp
from sqlglot.optimizer.qualify import qualify
from sqlglot.optimizer.scope import traverse_scope
from .connections import SYSTEM_NAMES
from .sql import UnsafeSQL, FUNCTIONS
from .config import settings

IDENT = re.compile(r'^[A-Za-z_][A-Za-z0-9_]{0,62}$')
TYPES = {'INT', 'INTEGER', 'BIGINT', 'SMALLINT', 'TINYINT', 'TEXT', 'VARCHAR', 'CHAR', 'NVARCHAR', 'NCHAR', 'DECIMAL', 'NUMERIC', 'FLOAT', 'DOUBLE', 'REAL', 'BOOLEAN', 'BOOL', 'DATE', 'DATETIME', 'DATETIME2', 'TIMESTAMP', 'TIMESTAMPTZ', 'SERIAL', 'BIGSERIAL', 'UUID', 'BINARY', 'VARBINARY', 'BLOB'}
SAFE_FUNCTIONS = FUNCTIONS | {'CURRENT_DATE', 'CURRENT_TIMESTAMP', 'TIME_TO_STR', 'TS_OR_DS_TO_DATE', 'DATE_TRUNC', 'TIMESTAMP_TRUNC', 'DATE_ADD', 'DATE_SUB', 'DATE_DIFF', 'TIMESTAMP_ADD', 'TIMESTAMP_SUB', 'TIMESTAMP_DIFF', 'CASE'}


@dataclass
class ValidatedOperation:
    sql: str
    tree: exp.Expression
    operation: str
    target: str
    destructive: bool
    schema_change: bool
    warnings: list[str]
    explanation: str


def identifier(name):
    if not IDENT.fullmatch(name) or name.lower().startswith(('sqlite_', 'pg_', 'qm_internal_')) or name.lower() in SYSTEM_NAMES:
        raise UnsafeSQL(f'Identifier {name!r} is not allowed.')
    return name


def metadata_table(table, metadata, access, must_exist=True):
    if not isinstance(table, exp.Table) or not isinstance(table.this, exp.Identifier) or table.catalog:
        raise UnsafeSQL('Cross-database and dynamic table references are prohibited.')
    identifier(table.name)
    namespace = table.db or (access.schemas[0] if access.schemas else None)
    if table.db and table.db not in access.schemas:
        raise UnsafeSQL('Schema is not authorized for this connection.')
    if table.db and table.db.lower() in SYSTEM_NAMES and table.db != 'main':
        raise UnsafeSQL('System schemas are prohibited.')
    qualified = f'{namespace}.{table.name}' if namespace else table.name
    if '*' not in access.tables and table.name not in access.tables and qualified not in access.tables:
        raise UnsafeSQL(f'Table {qualified} is not authorized.')
    found = [t for t in metadata['tables'] if t['name'] == table.name and (not namespace or t['schema'] == namespace)]
    if len(found) > 1:
        raise UnsafeSQL('Qualify the table with its authorized schema.')
    if must_exist and not found:
        raise UnsafeSQL(f'Table {qualified} does not exist or is not authorized.')
    return found[0] if found else None


def column_exists(name, table):
    identifier(name)
    if name not in {c['name'] for c in table['columns']}:
        raise UnsafeSQL(f'Column {name} does not exist in {table["name"]}.')


def check_read(tree, metadata, access, cap=True):
    for scope in traverse_scope(tree):
        for source in scope.sources.values():
            if isinstance(source, exp.Table):
                metadata_table(source, metadata, access)
    if not metadata['tables']:
        mapping = {}
    elif access.schemas:
        mapping = {s: {t['name']: {c['name']: c['type'] for c in t['columns']} for t in metadata['tables'] if t['schema'] == s} for s in access.schemas}
    else:
        mapping = {t['name']: {c['name']: c['type'] for c in t['columns']} for t in metadata['tables']}
    try:
        qualified = qualify(tree.copy(), dialect=access.dialect, db=access.schemas[0] if access.schemas else None, schema=mapping, validate_qualify_columns=True, allow_partial_qualification=False)
    except Exception as exc:
        raise UnsafeSQL(f'Column or SQL validation failed: {exc}') from exc
    if cap:
        limit = qualified.args.get('limit')
        if limit is None or not isinstance(limit.expression, exp.Literal) or not limit.expression.is_int or int(limit.expression.this) > settings.row_limit:
            qualified = qualified.limit(settings.row_limit)
    return qualified


def check_definition(definition):
    identifier(definition.name)
    dtype = definition.args.get('kind')
    if not isinstance(dtype, exp.DataType) or dtype.this.value.upper() not in TYPES:
        raise UnsafeSQL('Unsupported or unsafe column data type.')
    for constraint in definition.args.get('constraints', []):
        kind = constraint.args.get('kind')
        if not isinstance(kind, (exp.PrimaryKeyColumnConstraint, exp.NotNullColumnConstraint, exp.UniqueColumnConstraint, exp.DefaultColumnConstraint, exp.AutoIncrementColumnConstraint, exp.Reference)):
            raise UnsafeSQL('Unsupported column constraint. Use explicit primary, foreign, unique, nullability or literal defaults.')
        if isinstance(kind, exp.DefaultColumnConstraint) and (not isinstance(kind.this, (exp.Literal, exp.Boolean, exp.Null, exp.CurrentDate, exp.CurrentTimestamp, exp.Neg)) or isinstance(kind.this, exp.Neg) and not isinstance(kind.this.this, exp.Literal)):
            raise UnsafeSQL('Only literal or current-date defaults are allowed.')


def check_constraint(constraint, columns, metadata, access):
    if isinstance(constraint, exp.Constraint):
        identifier(constraint.name)
        for child in constraint.expressions:
            check_constraint(child, columns, metadata, access)
        return
    if not isinstance(constraint, (exp.PrimaryKey, exp.ForeignKey, exp.UniqueColumnConstraint)):
        raise UnsafeSQL('Only primary, foreign and unique constraints are supported.')
    expressions = constraint.expressions
    if isinstance(constraint.this, exp.Schema):
        expressions = constraint.this.expressions
    names = [c.name for c in expressions]
    if not names or any(n not in columns for n in names):
        raise UnsafeSQL('Constraint references an unknown column.')
    if isinstance(constraint, exp.ForeignKey):
        ref = constraint.args.get('reference')
        if not ref or not isinstance(ref.this, exp.Schema):
            raise UnsafeSQL('Foreign keys must specify referenced columns.')
        target = metadata_table(ref.this.this, metadata, access)
        referenced = [c.name for c in ref.this.expressions]
        if len(referenced) != len(names):
            raise UnsafeSQL('Foreign-key column counts differ.')
        for name in referenced:
            column_exists(name, target)
        keys = [[c['name'] for c in target['columns'] if c['primary_key']]] + target.get('unique_constraints', []) + [i['columns'] for i in target.get('indexes', []) if i['unique']]
        if referenced not in keys:
            raise UnsafeSQL('Foreign keys must reference a primary or unique key.')


def validate_operation(sql, metadata, access):
    if not sql.strip() or len(sql) > 20000:
        raise UnsafeSQL('Provide one SQL statement under 20,000 characters.')
    if '/*!' in sql or '/*M!' in sql.upper():
        raise UnsafeSQL('Executable comments are prohibited.')
    try:
        statements = sqlglot.parse(sql, read=access.dialect)
    except Exception as exc:
        raise UnsafeSQL(f'SQL parse failed: {exc}') from exc
    if len(statements) != 1 or statements[0] is None:
        raise UnsafeSQL('Exactly one statement is required. Multi-statement execution is prohibited.')
    tree = statements[0]
    kinds = {exp.Select: 'SELECT', exp.Union: 'SELECT', exp.Intersect: 'SELECT', exp.Except: 'SELECT', exp.Create: 'CREATE', exp.Alter: 'ALTER', exp.Insert: 'INSERT', exp.Update: 'UPDATE', exp.Delete: 'DELETE', exp.Drop: 'DROP', exp.TruncateTable: 'TRUNCATE'}
    operation = kinds.get(type(tree))
    if not operation or operation not in access.permissions:
        raise UnsafeSQL(f'{operation or "This SQL operation"} is not permitted on this connection.')
    if operation != 'SELECT' and not access.write_url:
        raise UnsafeSQL('No authorized writer is configured for this connection.')
    prohibited = tuple(getattr(exp, name) for name in ('Command', 'Into', 'Lock', 'Parameter', 'SessionParameter', 'Hint', 'Execute', 'Pragma', 'Attach', 'Detach', 'Copy', 'Grant', 'Revoke', 'Transaction', 'Set', 'Use', 'Merge') if hasattr(exp, name))
    for node in tree.walk():
        node.comments = None
        if isinstance(node, prohibited):
            raise UnsafeSQL('Administrative SQL, hints, parameters, locks and file/system operations are prohibited.')
        if isinstance(node, exp.With) and node.args.get('recursive'):
            raise UnsafeSQL('Recursive queries are disabled.')
        if isinstance(node, exp.Func):
            name = node.name.upper() if isinstance(node, exp.Anonymous) else node.sql_name().upper()
            if name not in SAFE_FUNCTIONS:
                raise UnsafeSQL(f'Function {name} is not allowed.')
        if isinstance(node, exp.Column) and (node.catalog or node.db and node.db not in access.schemas):
            raise UnsafeSQL('Column schema qualifier is not authorized.')
    if len(list(tree.walk())) > 3000 or len(list(tree.find_all(exp.Join))) > 8:
        raise UnsafeSQL('Statement exceeds the complexity budget.')
    warnings = []
    target_name = ''
    if operation == 'SELECT':
        tree = check_read(tree, metadata, access)
    elif operation == 'CREATE':
        kind = tree.args.get('kind')
        if kind not in ('TABLE', 'INDEX', 'VIEW') or tree.args.get('replace') or tree.args.get('properties'):
            raise UnsafeSQL('Only ordinary CREATE TABLE, VIEW and INDEX statements are allowed.')
        if kind == 'TABLE':
            if not isinstance(tree.this, exp.Schema) or tree.args.get('expression'):
                raise UnsafeSQL('Create tables with explicit column definitions; CREATE AS is disabled.')
            target = tree.this.this
            if metadata_table(target, metadata, access, False):
                raise UnsafeSQL('The table already exists.')
            defs = [d for d in tree.this.expressions if isinstance(d, exp.ColumnDef)]
            names = [d.name for d in defs]
            if not defs or len(names) != len(set(names)) or len(defs) > 50:
                raise UnsafeSQL('Use 1–50 distinct column definitions.')
            for definition in defs:
                check_definition(definition)
            for constraint in tree.this.expressions:
                if not isinstance(constraint, exp.ColumnDef):
                    check_constraint(constraint, names, metadata, access)
            for ref in tree.find_all(exp.Reference):
                # Inline foreign keys need the same authorization checks as table-level keys.
                referenced = metadata_table(ref.this.this, metadata, access)
                for c in ref.this.expressions:
                    column_exists(c.name, referenced)
            warnings.append('Column types, defaults, keys and uniqueness shown in SQL are proposed rules; review them before approval.')
        elif kind == 'INDEX':
            index = tree.this
            identifier(index.name)
            target = index.args.get('table')
            table = metadata_table(target, metadata, access)
            for col in index.find_all(exp.Column):
                column_exists(col.name, table)
        else:
            target = tree.this
            if metadata_table(target, metadata, access, False):
                raise UnsafeSQL('The object already exists.')
            tree.set('expression', check_read(tree.args.get('expression'), metadata, access, cap=False))
        target_name = target.name
    elif operation == 'ALTER':
        target = tree.this
        table = metadata_table(target, metadata, access)
        if table['kind'] != 'table' or tree.args.get('kind') != 'TABLE':
            raise UnsafeSQL('Only ordinary tables can be altered.')
        actions = tree.args.get('actions', [])
        if len(actions) != 1:
            raise UnsafeSQL('Preview one ALTER action at a time.')
        action = actions[0]
        if isinstance(action, exp.ColumnDef):
            check_definition(action)
            if any(c['name'] == action.name for c in table['columns']):
                raise UnsafeSQL('Column already exists.')
        elif isinstance(action, exp.RenameColumn):
            column_exists(action.this.name, table)
            identifier(action.args['to'].name)
            if any(c['name'] == action.args['to'].name for c in table['columns']):
                raise UnsafeSQL('Target column already exists.')
        elif isinstance(action, exp.AlterRename):
            if metadata_table(action.this, metadata, access, False):
                raise UnsafeSQL('Target table already exists.')
            if action.this.db and action.this.db != target.db:
                raise UnsafeSQL('Moving tables between schemas is disabled.')
        elif isinstance(action, (exp.AlterColumn, exp.ModifyColumn)):
            name = action.this.name
            column_exists(name, table)
            if isinstance(action, exp.ModifyColumn):
                check_definition(action.this)
            elif not isinstance(action.args.get('dtype'), exp.DataType) or action.args['dtype'].this.value.upper() not in TYPES or action.args.get('using'):
                raise UnsafeSQL('Only reviewed type changes without USING expressions are supported.')
            warnings.append('Type changes can lose precision or fail on existing values. Back up data and review compatibility.')
        elif isinstance(action, exp.AddConstraint):
            for constraint in action.expressions:
                check_constraint(constraint, [c['name'] for c in table['columns']], metadata, access)
                if isinstance(constraint, exp.PrimaryKey) and any(c['primary_key'] for c in table['columns']):
                    raise UnsafeSQL('This table already has a primary key.')
        else:
            raise UnsafeSQL('Supported ALTER actions: add/rename column, rename table, change type, add primary/foreign/unique constraint.')
        target_name = target.name
        warnings.append('Schema changes can break saved queries and dependent applications.')
    elif operation == 'INSERT':
        if not isinstance(tree.this, exp.Schema) or not isinstance(tree.args.get('expression'), exp.Values) or tree.args.get('conflict') or tree.args.get('returning'):
            raise UnsafeSQL('INSERT requires explicit columns and literal VALUES; bulk imports and INSERT SELECT are disabled.')
        table = metadata_table(tree.this.this, metadata, access)
        if table['kind'] != 'table':
            raise UnsafeSQL('Views are read-only in QueryMind.')
        names = [c.name for c in tree.this.expressions]
        if not names or len(names) != len(set(names)):
            raise UnsafeSQL('Use distinct INSERT columns.')
        for name in names:
            column_exists(name, table)
        rows = tree.args['expression'].expressions
        if len(rows) > settings.max_affected_rows:
            raise UnsafeSQL('INSERT exceeds the row budget.')
        for row in rows:
            if len(row.expressions) != len(names) or any(not isinstance(v, (exp.Literal, exp.Boolean, exp.Null, exp.Neg)) or isinstance(v, exp.Neg) and not isinstance(v.this, exp.Literal) for v in row.expressions):
                raise UnsafeSQL('INSERT values must be literals and match the column count.')
        target_name = table['name']
    elif operation in ('UPDATE', 'DELETE'):
        table = metadata_table(tree.this, metadata, access)
        if not tree.args.get('where'):
            raise UnsafeSQL('UPDATE and DELETE require an explicit WHERE condition.')
        if tree.args.get('joins') or tree.this.args.get('joins') or tree.args.get('using') or tree.args.get('returning') or list(tree.find_all(exp.Subquery)) or len(list(tree.find_all(exp.Table))) != 1:
            raise UnsafeSQL('Mutations support one target table and no subqueries, joins or RETURNING clauses.')
        if table['kind'] != 'table':
            raise UnsafeSQL('Views are read-only in QueryMind.')
        for col in tree.find_all(exp.Column):
            column_exists(col.name, table)
            if col.db or (col.table and col.table not in (table['name'], tree.this.alias)):
                raise UnsafeSQL('Unauthorized mutation column qualifier.')
        target_name = table['name']
        warnings.append('The WHERE condition is not a guarantee of a small change. Review the matching-row count; execution enforces a row budget.')
    else:
        targets = tree.args.get('tables') or ([tree.this] if tree.this is not None else []) if operation == 'DROP' else tree.expressions
        if len(targets) != 1 or (operation == 'DROP' and tree.args.get('kind') not in ('TABLE', 'VIEW')) or tree.args.get('cascade'):
            raise UnsafeSQL('Only a single table/view DROP or table TRUNCATE without CASCADE is supported.')
        target_name = metadata_table(targets[0], metadata, access)['name']
        warnings.append('This operation removes data. Restore requires a separately maintained backup.')
    if operation != 'SELECT' and access.schemas:
        for table_ref in tree.find_all(exp.Table):
            if access.dialect == 'sqlite' and isinstance(table_ref.parent, exp.Index):
                table_ref.set('db', None)
                continue
            if isinstance(table_ref.parent, exp.AlterRename) and access.dialect in ('sqlite', 'postgres'):
                continue
            if access.dialect == 'sqlite' and isinstance(table_ref.parent, exp.Schema) and isinstance(table_ref.parent.parent, exp.Reference):
                if table_ref.db and table_ref.db != 'main':
                    raise UnsafeSQL('SQLite foreign keys must stay in the main schema.')
                table_ref.set('db', None)
                continue
            if not table_ref.db:
                table_ref.set('db', exp.to_identifier(access.schemas[0]))
    destructive = operation in ('DELETE', 'DROP', 'TRUNCATE') or operation == 'ALTER'
    explanation = {'SELECT': 'Read authorized records; results are capped by the server.', 'CREATE': f'Create a database object for {target_name}.', 'ALTER': f'Change the structure of {target_name}; existing records may be affected.', 'INSERT': f'Insert the displayed records into {target_name}.', 'UPDATE': f'Update matching records in {target_name}.', 'DELETE': f'Permanently delete matching records from {target_name}.', 'DROP': f'Permanently remove {target_name} and its stored data or view definition.', 'TRUNCATE': f'Remove every record from {target_name}.'}[operation]
    return ValidatedOperation(tree.sql(dialect=access.dialect), tree, operation, target_name, destructive, operation in ('CREATE', 'ALTER', 'DROP'), warnings, explanation)
