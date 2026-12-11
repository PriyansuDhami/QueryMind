"""Adopt the original create_all database without dropping or recreating user data."""
from pathlib import Path
from sqlalchemy import inspect
from alembic import command
from alembic.config import Config
from .db import app_engine


def initialize():
    if app_engine.dialect.name == 'sqlite':
        with app_engine.connect() as connection:
            connection.exec_driver_sql('PRAGMA journal_mode=WAL')
            connection.commit()
    config = Config(str(Path(__file__).resolve().parents[1] / 'alembic.ini'))
    config.set_main_option('script_location', str(Path(__file__).resolve().parents[1] / 'migrations'))
    tables = set(inspect(app_engine).get_table_names())
    if 'users' in tables and 'alembic_version' not in tables:
        command.stamp(config, '0001')
    command.upgrade(config, 'head')


if __name__ == '__main__':
    initialize()
