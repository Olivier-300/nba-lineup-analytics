"""Extract NBA players into a raw players CSV.

Uses nba_api's bundled static player list (no network call). The current
team is not part of the static data and is filled later from lineup data.
"""

from __future__ import annotations

import pandas as pd
from nba_api.stats.static import players as static_players

from src.config import RAW_DIR, get_logger

logger = get_logger(__name__)

RAW_PLAYERS_PATH = RAW_DIR / "players.csv"


def extract_players(active_only: bool = True) -> pd.DataFrame:
    """Build a raw players DataFrame and persist it to data/raw.

    Args:
        active_only: When True keep only currently active players to keep the
            dimension lean and relevant to recent seasons.

    Returns:
        DataFrame with one row per player.
    """
    raw_player_records = static_players.get_players()
    players_frame = pd.DataFrame(raw_player_records)

    players_frame = players_frame.rename(
        columns={"id": "player_id", "full_name": "player_name"}
    )

    if active_only:
        players_frame = players_frame[players_frame["is_active"]].copy()

    players_frame["team_id"] = pd.NA
    columns = ["player_id", "player_name", "is_active", "team_id"]
    players_frame = players_frame[columns]

    players_frame.to_csv(RAW_PLAYERS_PATH, index=False)
    logger.info("Extracted %d players -> %s", len(players_frame), RAW_PLAYERS_PATH.name)
    return players_frame


if __name__ == "__main__":
    extract_players()
