"""Clean raw lineup payloads into a tidy, typed DataFrame.

Renames the NBA API columns to the project's snake_case convention, coerces
numeric types, removes duplicates and drops rows that carry no usable signal.
"""

from __future__ import annotations

import pandas as pd

from src.config import get_logger

logger = get_logger(__name__)

# Map raw NBA Stats columns -> project column names.
_COLUMN_RENAME: dict[str, str] = {
    "GROUP_ID": "group_id",
    "GROUP_NAME": "group_name",
    "GP": "games_played",
    "W": "wins",
    "L": "losses",
    "W_PCT": "win_pct",
    "MIN": "minutes",
    "OFF_RATING": "off_rating",
    "DEF_RATING": "def_rating",
    "NET_RATING": "net_rating",
    "AST_PCT": "ast_pct",
    "AST_TO": "ast_to",
    "AST_RATIO": "ast_ratio",
    "OREB_PCT": "oreb_pct",
    "DREB_PCT": "dreb_pct",
    "REB_PCT": "reb_pct",
    "TM_TOV_PCT": "tm_tov_pct",
    "EFG_PCT": "efg_pct",
    "TS_PCT": "ts_pct",
    "PACE": "pace",
    "PIE": "pie",
    "PLUS_MINUS": "plus_minus",
}

_NUMERIC_COLUMNS: list[str] = [
    "games_played", "wins", "losses", "win_pct", "minutes",
    "off_rating", "def_rating", "net_rating", "ast_pct", "ast_to", "ast_ratio",
    "oreb_pct", "dreb_pct", "reb_pct", "tm_tov_pct", "efg_pct", "ts_pct",
    "pace", "pie", "plus_minus",
]


def clean_lineups(raw_lineups: pd.DataFrame) -> pd.DataFrame:
    """Clean and type the raw lineup dataset.

    Args:
        raw_lineups: Concatenated raw lineup DataFrame from extraction.

    Returns:
        Cleaned DataFrame, one row per (lineup, team, season, type).
    """
    if raw_lineups.empty:
        logger.warning("Received empty lineups frame.")
        return raw_lineups

    lineups = raw_lineups.rename(columns=_COLUMN_RENAME).copy()

    lineups["group_id"] = lineups["group_id"].astype("string").str.strip()
    lineups["group_name"] = lineups["group_name"].astype("string").str.strip()
    lineups["season"] = lineups["season"].astype("string")
    lineups["season_type"] = lineups["season_type"].astype("string")
    lineups["team_id"] = lineups["team_id"].astype("int64")
    lineups["group_quantity"] = lineups["group_quantity"].astype("int64")

    for column in _NUMERIC_COLUMNS:
        if column in lineups.columns:
            lineups[column] = pd.to_numeric(lineups[column], errors="coerce")
        else:
            lineups[column] = pd.NA

    # Drop lineups with no minutes or no group identity: they carry no signal.
    before = len(lineups)
    lineups = lineups[lineups["minutes"].fillna(0) > 0]
    lineups = lineups.dropna(subset=["group_id"])

    # A lineup is unique per group_id + team + season + season_type.
    lineups = lineups.drop_duplicates(
        subset=["group_id", "team_id", "season", "season_type"]
    ).reset_index(drop=True)

    logger.info("Cleaned lineups: %d rows (dropped %d)", len(lineups), before - len(lineups))
    return lineups
