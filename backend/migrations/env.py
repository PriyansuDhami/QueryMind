from alembic import context
from app.config import settings
from app.db import engine_for
from app.models import Base

migration_url = settings.migration_database_url or settings.app_database_url

if context.is_offline_mode():
    context.configure(url=migration_url, target_metadata=Base.metadata, literal_binds=True)
    with context.begin_transaction():
        context.run_migrations()
else:
    engine = engine_for(migration_url)
    with engine.connect() as connection:
        context.configure(connection=connection, target_metadata=Base.metadata, compare_type=True)
        with context.begin_transaction():
            context.run_migrations()
    engine.dispose()
