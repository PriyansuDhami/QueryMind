import hashlib
import json
import sqlite3
from pathlib import Path
from sqlalchemy import inspect
from sqlalchemy.engine import make_url
from .config import settings
from .db import engine_for
from .fixtures import populate


def seed_local():
    # Only synthetic, shared, read-only sample data may be rebuilt on ephemeral hosts.
    if settings.query_database_url.startswith('sqlite') and (settings.environment == 'development' or settings.bootstrap_sample_database):
        path = Path(make_url(settings.query_database_url).database).resolve()
        if not path.exists():
            path.parent.mkdir(exist_ok=True, parents=True)
            with sqlite3.connect(path) as conn:
                populate(conn)


def inspect_schema(access=None):
    from .connections import default_access, SYSTEM_NAMES
    access = access or default_access()
    engine = engine_for(access.read_url)
    try:
        inspector = inspect(engine)
        namespaces = access.schemas or [None]
        tables = []
        for namespace in namespaces:
            if namespace and namespace.lower() in SYSTEM_NAMES and namespace != 'main':
                raise ValueError('System schema access is prohibited.')
            views = set(inspector.get_view_names(schema=namespace))
            names = set(inspector.get_table_names(schema=namespace)) | views
            for name in sorted(names):
                if name.lower().startswith(('sqlite_', 'pg_', 'qm_internal_')):
                    continue
                qualified = f'{namespace}.{name}' if namespace else name
                if '*' not in access.tables and name not in access.tables and qualified not in access.tables:
                    continue
                pk = [] if name in views else inspector.get_pk_constraint(name, schema=namespace).get('constrained_columns', [])
                fks = [] if name in views else inspector.get_foreign_keys(name, schema=namespace)
                indexes = [] if name in views else inspector.get_indexes(name, schema=namespace)
                unique = [] if name in views else inspector.get_unique_constraints(name, schema=namespace)
                tables.append({'name': name, 'schema': namespace, 'qualified_name': qualified, 'kind': 'view' if name in views else 'table', 'columns': [{'name': c['name'], 'type': str(c['type']), 'nullable': c['nullable'], 'primary_key': c['name'] in pk, 'default': str(c['default']) if c.get('default') is not None else None} for c in inspector.get_columns(name, schema=namespace)], 'indexes': [{'name': i['name'], 'columns': i['column_names'], 'unique': bool(i.get('unique'))} for i in indexes], 'unique_constraints': [u['column_names'] for u in unique], 'foreign_keys': [{'columns': f['constrained_columns'], 'referred_schema': f.get('referred_schema') or namespace, 'referred_table': f['referred_table'], 'referred_columns': f['referred_columns']} for f in fks if (f.get('referred_schema') or namespace) in namespaces and ('*' in access.tables or f['referred_table'] in access.tables or f"{f.get('referred_schema') or namespace}.{f['referred_table']}" in access.tables)]})
        fingerprint = hashlib.sha256(json.dumps(tables, sort_keys=True).encode()).hexdigest()
        available = inspector.get_schema_names()
        return {'database_id': access.id, 'name': access.name, 'dialect': engine.dialect.name, 'sql_dialect': access.dialect, 'tables': tables, 'fingerprint': fingerprint, 'schemas': [s for s in available if s in namespaces], 'database': make_url(access.read_url).database if engine.dialect.name != 'sqlite' else access.name, 'permissions': sorted(access.permissions)}
    finally:
        engine.dispose()


def schema_mapping(metadata):
    return {t['name']: {c['name']: c['type'] for c in t['columns']} for t in metadata['tables']}
