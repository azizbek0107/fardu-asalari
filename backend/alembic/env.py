from sqlalchemy import create_engine, pool

import app.modules.registry  # noqa: F401  (registers all tables)
from alembic import context
from app.core.config import get_settings
from app.core.database import Base

# Objects created by hand in migrations, which SQLAlchemy metadata does not describe.
MANUAL_INDEXES = {"ix_customers_full_name_trgm", "ix_customers_phone_trgm"}


def include_object(obj: object, name: str | None, type_: str, reflected: bool, compare_to: object) -> bool:
    return not (type_ == "index" and name in MANUAL_INDEXES)


def run_migrations() -> None:
    # Tests and scripts may pass their own URL: `alembic -x url=...`
    url = context.get_x_argument(as_dictionary=True).get("url") or get_settings().sqlalchemy_url
    engine = create_engine(url, poolclass=pool.NullPool)
    with engine.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=Base.metadata,
            include_object=include_object,
            compare_type=True,
            compare_server_default=False,
        )
        with context.begin_transaction():
            # Never queue behind long transactions on a live system.
            connection.exec_driver_sql("SET LOCAL lock_timeout = '10s'")
            context.run_migrations()


run_migrations()
