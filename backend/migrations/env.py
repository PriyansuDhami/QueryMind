from alembic import context
from app.config import settings
from app.db import engine_for
from app.models import Base

if context.is_offline_mode():
    context.configure(url=settings.app_database_url, target_metadata=Base.metadata, literal_binds=True)
    with context.begin_transaction():
        context.run_migrations()
else:
    engine = engine_for(settings.app_database_url)
    with engine.connect() as connection:
        context.configure(connection=connection, target_metadata=Base.metadata, compare_type=True)
        with context.begin_transaction():
            context.run_migrations()
    engine.dispose()
