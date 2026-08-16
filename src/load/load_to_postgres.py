"""Load the analytical model into PostgreSQL.

Applies the SQL schema (idempotent), performs a full refresh by truncating in
foreign-key-safe order, then appends each table. Views are created by the SQL
files, so after the load they automatically reflect the new data.
"""

from __future__ import annotations

import pandas as pd

from src.config import DB_SCHEMA, get_logger
from src.database import apply_schema, get_engine, truncate_table
from src.models import AnalyticalModel

logger = get_logger(__name__)

# Pandas chunk size keeps memory flat on large inserts.
_CHUNK_SIZE = 1_000


def _load_table(table_name: str, frame: pd.DataFrame) -> None:
    """Append a single DataFrame to its PostgreSQL table."""
    if frame.empty:
        logger.warning("Skipping load of empty table %s", table_name)
        return
    frame.to_sql(
        name=table_name,
        con=get_engine(),
        schema=DB_SCHEMA,
        if_exists="append",
        index=False,
        chunksize=_CHUNK_SIZE,
        method="multi",
    )
    logger.info("Loaded %d rows into %s.%s", len(frame), DB_SCHEMA, table_name)


def load_model(model: AnalyticalModel) -> None:
    """Apply the schema and full-refresh every table in the model.

    Args:
        model: The in-memory analytical model to persist.
    """
    logger.info("=== LOAD STEP (PostgreSQL) ===")
    apply_schema()

    tables = model.as_ordered_tables()

    # Truncate in reverse dependency order so foreign keys never block us.
    for table_name, _ in reversed(tables):
        truncate_table(table_name)

    for table_name, frame in tables:
        _load_table(table_name, frame)

    logger.info("PostgreSQL load complete.")
