"""Clean the raw players dataset into the ``dim_player`` shape."""

from __future__ import annotations

import pandas as pd

from src.config import get_logger

logger = get_logger(__name__)


def clean_players(raw_players: pd.DataFrame) -> pd.DataFrame:
    """Normalise and de-duplicate the players dimension.

    Args:
        raw_players: Raw players DataFrame from extraction.

    Returns:
        Cleaned DataFrame ready for ``dim_player``.
    """
    if raw_players.empty:
        logger.warning("Received empty players frame.")
        return raw_players

    players = raw_players.copy()
    players["player_id"] = players["player_id"].astype("int64")
    players["player_name"] = players["player_name"].astype("string").str.strip()
    players["is_active"] = players["is_active"].astype("boolean")

    # team_id is unknown at this stage; keep it nullable integer.
    if "team_id" in players.columns:
        players["team_id"] = pd.to_numeric(players["team_id"], errors="coerce").astype("Int64")
    else:
        players["team_id"] = pd.array([pd.NA] * len(players), dtype="Int64")

    players = players.drop_duplicates(subset="player_id").reset_index(drop=True)
    logger.info("Cleaned players dimension: %d rows", len(players))
    return players[["player_id", "player_name", "is_active", "team_id"]]
