from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker
from .config import settings


def engine_for(url):
    if url.startswith('sqlite'):
        options = {'check_same_thread': False, 'timeout': 3}
    elif url.startswith('mysql'):
        options = {'connect_timeout': 5, 'read_timeout': 5, 'write_timeout': 5}
    elif url.startswith('postgresql'):
        options = {'connect_timeout': 5, 'options': '-c statement_timeout=3000 -c lock_timeout=3000'}
    elif url.startswith('mssql'):
        options = {'timeout': 5}
    else:
        raise ValueError('Database driver is not configured.')
    engine = create_engine(url, pool_pre_ping=True, connect_args=options)
    if url.startswith('sqlite'):
        @event.listens_for(engine, 'connect')
        def pragmas(conn, _):
            conn.execute('PRAGMA foreign_keys=ON')
    return engine


app_engine = engine_for(settings.app_database_url)
SessionLocal = sessionmaker(app_engine, expire_on_commit=False)


def get_db():
    with SessionLocal() as db:
        yield db
