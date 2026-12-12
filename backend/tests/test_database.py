"""Migrations and schema rules, on a real database."""

from collections.abc import Iterator

import pytest
from alembic.autogenerate import compare_metadata
from alembic.config import Config
from alembic.migration import MigrationContext
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.engine import make_url

from alembic import command
from app.core.config import get_settings
from app.core.database import Base
from tests.conftest import BACKEND

SCRATCH = "asalari_migration_test"


@pytest.fixture
def scratch_url() -> Iterator[str]:
    url = make_url(get_settings().sqlalchemy_url)
    server = create_engine(url.set(database="postgres"), isolation_level="AUTOCOMMIT")
    with server.connect() as connection:
        connection.execute(text(f"DROP DATABASE IF EXISTS {SCRATCH} WITH (FORCE)"))
        connection.execute(text(f"CREATE DATABASE {SCRATCH}"))
    yield url.set(database=SCRATCH).render_as_string(hide_password=False)
    with server.connect() as connection:
        connection.execute(text(f"DROP DATABASE {SCRATCH} WITH (FORCE)"))
    server.dispose()


def test_migrations_up_down_up_and_match_models(scratch_url: str) -> None:
    cfg = Config(str(BACKEND / "alembic.ini"))
    cfg.set_main_option("script_location", str(BACKEND / "alembic"))
    cfg.cmd_opts = type("Opts", (), {"x": [f"url={scratch_url}"]})()
    engine = create_engine(scratch_url)
    try:
        command.upgrade(cfg, "head")
        with engine.connect() as connection:
            context = MigrationContext.configure(connection, opts={"compare_type": True})
            manual = {"ix_customers_full_name_trgm", "ix_customers_phone_trgm"}
            drift = [
                d
                for d in compare_metadata(context, Base.metadata)
                if not (d[0] == "remove_index" and d[1].name in manual)
            ]
        assert drift == []
        command.downgrade(cfg, "base")
        assert set(inspect(engine).get_table_names()) == {"alembic_version"}
        command.upgrade(cfg, "head")
        assert len(inspect(engine).get_table_names()) == len(Base.metadata.tables) + 1
    finally:
        engine.dispose()


def test_every_foreign_key_to_money_or_people_is_restricted() -> None:
    """Deleting a parent must never silently delete financial, stock or colony history."""
    protected = {
        "payments",
        "sales",
        "expenses",
        "audit_logs",
        "harvests",
        "inspections",
        "treatments",
        "product_movements",
    }
    for name in protected:
        for fk in Base.metadata.tables[name].foreign_keys:
            assert fk.ondelete == "RESTRICT", f"{name}.{fk.parent.name}"


def test_money_columns_are_numeric() -> None:
    from sqlalchemy import Float

    for table in Base.metadata.tables.values():
        for column in table.columns:
            assert not isinstance(column.type, Float), f"{table.name}.{column.name}"
