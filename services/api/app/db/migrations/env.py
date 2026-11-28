from alembic import context
from sqlalchemy import create_engine, pool

from app.db.config import database_url
from app.db.tables import Base

if context.is_offline_mode():
    raise RuntimeError("Offline (--sql) modu desteklenmiyor.")

engine = create_engine(database_url(), poolclass=pool.NullPool, connect_args={"connect_timeout": 5})
with engine.connect() as connection:
    context.configure(connection=connection, target_metadata=Base.metadata)
    with context.begin_transaction():
        context.run_migrations()
