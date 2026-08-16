"""Parse NBA lineup group identifiers into structured player slots.

The NBA API encodes a lineup as ``group_id`` (e.g. ``"-201939-202691-"``) and
``group_name`` (e.g. ``"Stephen Curry - Klay Thompson"``). This module turns
those into a clean ``dim_lineup`` table with up to five player id/name slots
and a stable ``lineup_id``.
"""

from __future__ import annotations

import pandas as pd

from src.config import get_logger

logger = get_logger(__name__)

_MAX_PLAYERS = 5
_NAME_SEPARATOR = " - "


def _parse_player_ids(group_id: str) -> list[int | None]:
    """Split a raw group id into up to five integer player ids."""
    if not isinstance(group_id, str):
        return [None] * _MAX_PLAYERS
    tokens = [token for token in group_id.split("-") if token.strip()]
    ids: list[int | None] = []
    for token in tokens[:_MAX_PLAYERS]:
        try:
            ids.append(int(token))
        except ValueError:
            ids.append(None)
    ids.extend([None] * (_MAX_PLAYERS - len(ids)))
    return ids


def _parse_player_names(group_name: str) -> list[str | None]:
    """Split a raw group name into up to five player names."""
    if not isinstance(group_name, str):
        return [None] * _MAX_PLAYERS
    names = [name.strip() for name in group_name.split(_NAME_SEPARATOR) if name.strip()]
    names = names[:_MAX_PLAYERS]
    names.extend([None] * (_MAX_PLAYERS - len(names)))
    return names


def _normalise_lineup_id(group_id: str) -> str:
    """Return a stable lineup id (the group id without padding dashes)."""
    return str(group_id).strip("-")


def build_lineup_dimension(clean_lineups: pd.DataFrame) -> pd.DataFrame:
    """Build the ``dim_lineup`` table from cleaned lineup rows.

    Args:
        clean_lineups: Output of :func:`clean_lineups`.

    Returns:
        One row per unique lineup with parsed player slots.
    """
    if clean_lineups.empty:
        return clean_lineups

    unique_lineups = clean_lineups.drop_duplicates(subset="group_id").copy()
    unique_lineups["lineup_id"] = unique_lineups["group_id"].map(_normalise_lineup_id)

    parsed_ids = unique_lineups["group_id"].map(_parse_player_ids)
    parsed_names = unique_lineups["group_name"].map(_parse_player_names)

    for slot in range(_MAX_PLAYERS):
        unique_lineups[f"player_{slot + 1}_id"] = parsed_ids.map(lambda ids, s=slot: ids[s])
        unique_lineups[f"player_{slot + 1}_name"] = parsed_names.map(lambda names, s=slot: names[s])

    id_columns = [f"player_{i + 1}_id" for i in range(_MAX_PLAYERS)]
    for column in id_columns:
        unique_lineups[column] = unique_lineups[column].astype("Int64")

    columns = (
        ["lineup_id", "group_id", "group_name", "group_quantity"]
        + id_columns
        + [f"player_{i + 1}_name" for i in range(_MAX_PLAYERS)]
    )
    dim_lineup = unique_lineups[columns].reset_index(drop=True)
    logger.info("Built dim_lineup: %d unique lineups", len(dim_lineup))
    return dim_lineup


def attach_lineup_id(clean_lineups: pd.DataFrame) -> pd.DataFrame:
    """Add the normalised ``lineup_id`` column to the cleaned lineup rows."""
    if clean_lineups.empty:
        return clean_lineups
    lineups = clean_lineups.copy()
    lineups["lineup_id"] = lineups["group_id"].map(_normalise_lineup_id)
    return lineups
