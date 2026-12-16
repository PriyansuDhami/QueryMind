"""Provision durable cloud workspaces with database-enforced schema isolation."""
import json
import secrets
import psycopg
from psycopg import sql
from sqlalchemy.engine import make_url
from .config import settings
from .models import Connection, uid


def administration_url():
    """Validate the administrative target before any remote mutation."""
    admin = make_url(settings.workspace_admin_database_url)
    application = make_url(settings.app_database_url)
    if admin.get_backend_name() != 'postgresql':
        raise ValueError('PostgreSQL workspace administration must be configured.')
    identity = lambda url: (url.get_backend_name(), url.host, url.port, url.database)
    if identity(admin) == identity(application):
        raise ValueError('Personal workspaces require a database separate from application metadata.')
    if not admin.query.get('sslmode') in {'require', 'verify-ca', 'verify-full'}:
        raise ValueError('Cloud workspace administration requires TLS.')
    if '-pooler.' in (admin.host or ''):
        raise ValueError('Use a direct connection for workspace provisioning.')
    if not admin.host or not admin.database or not admin.username or not admin.password:
        raise ValueError('Workspace administration requires a complete database connection.')
    return admin.set(drivername='postgresql+psycopg')


def create_workspace(db, user_id, name):
    from .connections import encrypt, OPERATIONS
    admin = administration_url()
    database_id = uid()
    suffix = database_id.replace('-', '')
    namespace, reader, writer = 'w_' + suffix, 'r_' + suffix, 'w_' + suffix
    reader_password, writer_password = secrets.token_hex(24), secrets.token_hex(24)
    read_url = admin.set(username=reader, password=reader_password).render_as_string(hide_password=False)
    write_url = admin.set(username=writer, password=writer_password).render_as_string(hide_password=False)
    config = {'read_url': read_url, 'write_url': write_url, 'tables': ['*'], 'schemas': [namespace], 'managed_postgres': True}
    # Encrypt before provisioning so a missing vault key cannot leave new roles behind.
    encrypted = encrypt(config)
    dsn = admin.set(drivername='postgresql').render_as_string(hide_password=False)
    with psycopg.connect(dsn, connect_timeout=10) as connection:
        connection.execute(sql.SQL('CREATE ROLE {} LOGIN PASSWORD {} NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT').format(sql.Identifier(reader), sql.Literal(reader_password)))
        connection.execute(sql.SQL('CREATE ROLE {} LOGIN PASSWORD {} NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT').format(sql.Identifier(writer), sql.Literal(writer_password)))
        # PostgreSQL 16+ does not automatically let a role creator SET ROLE.
        # Only the provisioning administrator receives this membership.
        connection.execute(sql.SQL('GRANT {} TO {} WITH INHERIT FALSE, SET TRUE').format(sql.Identifier(writer), sql.Identifier(admin.username)))
        connection.execute(sql.SQL('CREATE SCHEMA {} AUTHORIZATION {}').format(sql.Identifier(namespace), sql.Identifier(writer)))
        connection.execute(sql.SQL('SET LOCAL ROLE {}').format(sql.Identifier(writer)))
        connection.execute(sql.SQL('GRANT USAGE ON SCHEMA {} TO {}').format(sql.Identifier(namespace), sql.Identifier(reader)))
        connection.execute(sql.SQL('ALTER DEFAULT PRIVILEGES FOR ROLE {} IN SCHEMA {} GRANT SELECT ON TABLES TO {}').format(sql.Identifier(writer), sql.Identifier(namespace), sql.Identifier(reader)))
        connection.execute('RESET ROLE')
        for role in (reader, writer):
            connection.execute(sql.SQL('ALTER ROLE {} IN DATABASE {} SET search_path TO {}').format(sql.Identifier(role), sql.Identifier(admin.database), sql.Identifier(namespace)))
        record = Connection(id=database_id, owner_id=user_id, name=name, encrypted_config=encrypted, permissions=json.dumps(sorted(OPERATIONS)))
        db.add(record)
        db.flush()
    # A failure of the caller's later application commit can leave an inaccessible,
    # uniquely named schema/roles. Never delete user data as automatic compensation.
    return record
