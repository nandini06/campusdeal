import os

from alembic import context
from sqlalchemy import create_engine, pool

from backend.database.base import Base
from backend.models import (
    listing,  # noqa: F401 -- register listing metadata
    user,  # noqa: F401 -- register feature metadata
)

url = os.environ["DATABASE_URL"]
if context.is_offline_mode():
    context.configure(url=url, target_metadata=Base.metadata, literal_binds=True)
    with context.begin_transaction():
        context.run_migrations()
else:
    engine = create_engine(url, poolclass=pool.NullPool)
    with engine.connect() as connection:
        context.configure(connection=connection, target_metadata=Base.metadata)
        with context.begin_transaction():
            context.run_migrations()
    engine.dispose()
