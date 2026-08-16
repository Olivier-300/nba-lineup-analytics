"""Database access helpers built on SQLAlchemy.

Exposes a lazily-created engine, a small helper to run the SQL DDL files and
a context manager for connections. No business logic lives here - the module
only knows how to talk to PostgreSQL.
"""

from __future__ import annotations

from contextlib import contextmanager
from collections.abc import Iterator
from pathlib import Path

from sqlalchemy import create_engine, text
from sqlalchemy.engine import Connection, Engine

from src.config import DB_SCHEMA, DB_SETTINGS, SQL_DIR, get_logger

logger = get_logger(__name__)

_engine: Engine | None = None


def get_engine() -> Engine:
    """Return a singleton SQLAlchemy engine for the configured database."""
    global _engine
    if _engine is None:
        logger.debug("Creating SQLAlchemy engine for %s", DB_SETTINGS.host)
        _engine = create_engine(
            DB_SETTINGS.sqlalchemy_url,
            pool_pre_ping=True,
            future=True,
        )
    return _engine


@contextmanager
def get_connection() -> Iterator[Connection]:
    """Yield a transactional connection that commits on success."""
    engine = get_engine()
    with engine.begin() as connection:
        yield connection


def test_connection() -> bool:
    """Return ``True`` if the database accepts a trivial query."""
    try:
        with get_connection() as connection:
            connection.execute(text("SELECT 1"))
        return True
    except Exception as error:  # noqa: BLE001 - surfaced to the caller as a flag
        logger.error("Database connection failed: %s", error)
        return False


def execute_sql_file(path: Path) -> None:
    """Execute a single ``.sql`` file as a raw script.

    Args:
        path: Absolute path to the SQL file.

    Raises:
        FileNotFoundError: If the file does not exist.
    """
    if not path.exists():
        raise FileNotFoundError(f"SQL file not found: {path}")

    sql_script = path.read_text(encoding="utf-8")
    logger.info("Executing SQL file: %s", path.name)
    with get_connection() as connection:
        connection.execute(text(sql_script))


def apply_schema() -> None:
    """Run every ``*.sql`` file in the sql/ folder in lexical order.

    The files are written to be idempotent (CREATE ... IF NOT EXISTS /
    CREATE OR REPLACE VIEW), so this can be called on every pipeline run.
    """
    sql_files = sorted(SQL_DIR.glob("*.sql"))
    if not sql_files:
        logger.warning("No SQL files found in %s", SQL_DIR)
        return

    for sql_file in sql_files:
        execute_sql_file(sql_file)
    logger.info("Schema applied (%d SQL files).", len(sql_files))


def truncate_table(table_name: str) -> None:
    """Empty a table (CASCADE) before a full refresh load."""
    with get_connection() as connection:
        connection.execute(
            text(f'TRUNCATE TABLE {DB_SCHEMA}."{table_name}" CASCADE')
        )
    logger.debug("Truncated %s.%s", DB_SCHEMA, table_name)
