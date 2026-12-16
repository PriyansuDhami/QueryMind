"""Connection authorization and credential vault. No model or browser receives DSNs."""
from dataclasses import dataclass
import hashlib
import json
import os
from pathlib import Path
from cryptography.fernet import Fernet
from fastapi import HTTPException
from sqlalchemy.engine import make_url
from .config import settings
from .models import Connection, uid

OPERATIONS = {'SELECT', 'CREATE', 'ALTER', 'INSERT', 'UPDATE', 'DELETE', 'DROP', 'TRUNCATE'}
SYSTEM_NAMES = {'information_schema', 'pg_catalog', 'mysql', 'performance_schema', 'sys', 'temp', 'sqlite_master', 'sqlite_schema'}


@dataclass
class DatabaseAccess:
    id: str
    name: str
    read_url: str
    write_url: str | None
    permissions: set[str]
    tables: list[str]
    schemas: list[str]
    managed: bool = False

    @property
    def dialect(self):
        name = make_url(self.read_url).get_backend_name()
        return {'postgresql': 'postgres', 'mssql': 'tsql'}.get(name, name)

    @property
    def permission_hash(self):
        return hashlib.sha256(json.dumps([sorted(self.permissions), self.tables, self.schemas, self.read_url, self.write_url], sort_keys=True).encode()).hexdigest()


def cipher():
    key = settings.connection_encryption_key
    if not key:
        if settings.environment == 'production':
            raise RuntimeError('CONNECTION_ENCRYPTION_KEY is required in production.')
        path = Path('data/connection.key')
        path.parent.mkdir(exist_ok=True, parents=True)
        if not path.exists():
            try:
                with path.open('xb') as handle:
                    handle.write(Fernet.generate_key())
                os.chmod(path, 0o600)
            except FileExistsError:
                pass
        key = path.read_bytes()
    return Fernet(key)


def encrypt(config):
    return cipher().encrypt(json.dumps(config).encode()).decode()


def default_access():
    return DatabaseAccess(settings.database_id, settings.database_name, settings.query_database_url, None, {'SELECT'}, [t.strip() for t in settings.allowed_tables.split(',')], [])


def resolve(db, user_id, database_id=None):
    if not database_id or database_id == settings.database_id:
        return default_access()
    record = db.get(Connection, database_id)
    if not record or record.owner_id != user_id:
        raise HTTPException(404, 'Database connection not found.')
    config = json.loads(cipher().decrypt(record.encrypted_config.encode()))
    if config.get('managed', False):
        # Managed files belong under the current server's workspace root.
        # Recompute their location when moving between Windows and Docker.
        url = 'sqlite:///' + managed_path(record.id).as_posix()
        config['read_url'] = url
        config['write_url'] = url
    return DatabaseAccess(record.id, record.name, config['read_url'], config.get('write_url'), set(json.loads(record.permissions)), config['tables'], config['schemas'], config.get('managed', False) or config.get('managed_postgres', False))


def managed_path(database_id):
    root = Path(settings.workspace_directory).resolve()
    root.mkdir(parents=True, exist_ok=True)
    path = (root / f'{database_id}.db').resolve()
    if path.parent != root:
        raise ValueError('Invalid managed database location.')
    return path


def create_sqlite(db, user_id, name):
    if settings.workspace_provider == 'postgres':
        from .postgres_workspaces import create_workspace
        return create_workspace(db, user_id, name)
    if settings.workspace_provider != 'sqlite':
        raise ValueError('Unsupported workspace provider.')
    database_id = uid()
    path = managed_path(database_id)
    # Only a new file under the server-owned workspace directory can be created by HTTP.
    import sqlite3
    with sqlite3.connect(path) as conn:
        conn.execute('PRAGMA foreign_keys=ON')
    url = 'sqlite:///' + path.as_posix()
    record = Connection(id=database_id, owner_id=user_id, name=name, encrypted_config=encrypt({'read_url': url, 'write_url': url, 'tables': ['*'], 'schemas': ['main'], 'managed': True}), permissions=json.dumps(sorted(OPERATIONS)))
    db.add(record)
    db.flush()
    return record


def public_access(access):
    return {'id': access.id, 'name': access.name, 'dialect': access.dialect, 'permissions': sorted(access.permissions), 'managed': access.managed, 'schemas': access.schemas, 'experimental': access.dialect == 'tsql', 'provisioning': ('personal PostgreSQL' if access.dialect == 'postgres' else 'personal SQLite') if access.managed else 'administrator configured'}


def provision(db, owner_id, name, read_url, write_url, tables, schemas, permissions):
    url = make_url(read_url)
    if url.get_backend_name() not in {'sqlite', 'mysql', 'postgresql', 'mssql'}:
        raise ValueError('Unsupported database driver.')
    application = make_url(settings.app_database_url)
    identity = lambda u: (u.get_backend_name(), u.host, u.port, str(Path(u.database).resolve()) if u.get_backend_name() == 'sqlite' else u.database)
    if identity(url) == identity(application):
        raise ValueError('The internal application database cannot be a user query connection.')
    if write_url and identity(make_url(write_url)) != identity(url):
        raise ValueError('Reader and writer must target the same database identity.')
    if write_url and url.get_backend_name() != 'sqlite' and make_url(write_url).username == url.username:
        raise ValueError('Configure distinct reader and writer database accounts.')
    if url.get_backend_name() == 'sqlite' and schemas != ['main']:
        raise ValueError('SQLite connections are restricted to their main file schema.')
    if url.get_backend_name() == 'mysql' and (schemas != [url.database]):
        raise ValueError('MySQL authorization is restricted to the configured database schema.')
    if url.get_backend_name() != 'sqlite' and not schemas:
        raise ValueError('Provision an explicit schema allowlist.')
    if any(s.lower() in SYSTEM_NAMES or s.lower().startswith('pg_') for s in schemas):
        raise ValueError('System schemas are prohibited.')
    if not set(permissions) <= OPERATIONS or not permissions:
        raise ValueError('Invalid operation permissions.')
    if set(permissions) - {'SELECT'} and not write_url:
        raise ValueError('Write permissions require a separate writer configuration.')
    record = Connection(owner_id=owner_id, name=name, encrypted_config=encrypt({'read_url': read_url, 'write_url': write_url, 'tables': tables, 'schemas': schemas, 'managed': False}), permissions=json.dumps(permissions))
    db.add(record)
    db.flush()
    return record
