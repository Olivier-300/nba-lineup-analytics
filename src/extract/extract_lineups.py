"""Extract lineup statistics from the NBA Stats ``TeamDashLineups`` endpoint.

For every (team, season, season type, group quantity) the extractor pulls the
Advanced measure (ratings, four factors) and the Base measure (for
``PLUS_MINUS``) and merges them on the lineup group id. Raw payloads are saved
per combination so the extraction can resume without re-hitting the API.
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd
from nba_api.stats.endpoints import teamdashlineups

from src.config import NBA_API_SETTINGS, RAW_DIR, get_logger
from src.extract.nba_client import (
    NBA_STATS_HEADERS,
    call_with_retry,
    endpoint_to_dataframe,
)

logger = get_logger(__name__)

RAW_LINEUPS_DIR = RAW_DIR / "lineups"
RAW_LINEUPS_DIR.mkdir(parents=True, exist_ok=True)

# Advanced columns we keep; PLUS_MINUS is merged in from the Base measure.
_ADVANCED_COLUMNS: list[str] = [
    "GROUP_ID", "GROUP_NAME", "GP", "W", "L", "W_PCT", "MIN",
    "OFF_RATING", "DEF_RATING", "NET_RATING", "AST_PCT", "AST_TO", "AST_RATIO",
    "OREB_PCT", "DREB_PCT", "REB_PCT", "TM_TOV_PCT", "EFG_PCT", "TS_PCT",
    "PACE", "PIE",
]

# The endpoint returns several tables; the per-lineup table is index 1.
_LINEUPS_DATASET_INDEX = 1


def _build_raw_path(season: str, season_type: str, group_quantity: int, team_id: int) -> Path:
    """Return the raw CSV path for one extraction combination."""
    safe_season_type = season_type.replace(" ", "_").lower()
    filename = f"lineups_{season}_{safe_season_type}_gq{group_quantity}_team{team_id}.csv"
    return RAW_LINEUPS_DIR / filename


def _fetch_measure(
    team_id: int,
    season: str,
    season_type: str,
    group_quantity: int,
    measure_type: str,
) -> pd.DataFrame:
    """Fetch a single measure type (Advanced or Base) for one combination."""
    description = (
        f"TeamDashLineups team={team_id} season={season} "
        f"type={season_type} gq={group_quantity} measure={measure_type}"
    )
    endpoint = call_with_retry(
        lambda: teamdashlineups.TeamDashLineups(
            team_id=team_id,
            group_quantity=group_quantity,
            season=season,
            season_type_all_star=season_type,
            measure_type_detailed_defense=measure_type,
            per_mode_detailed="Totals",
            headers=NBA_STATS_HEADERS,
            timeout=NBA_API_SETTINGS.timeout,
        ),
        description=description,
    )
    return endpoint_to_dataframe(endpoint, dataset_index=_LINEUPS_DATASET_INDEX)


def extract_team_lineups(
    team_id: int,
    season: str,
    season_type: str,
    group_quantity: int,
    skip_existing: bool = True,
) -> pd.DataFrame:
    """Extract one team's lineups for a season / type / group quantity.

    Args:
        team_id: NBA team id.
        season: Season label such as ``"2024-25"``.
        season_type: ``"Regular Season"`` or ``"Playoffs"``.
        group_quantity: Number of players in the lineup (2-5).
        skip_existing: Reuse the raw CSV if it already exists (resume support).

    Returns:
        DataFrame of lineups (possibly empty) with extraction context columns.
    """
    raw_path = _build_raw_path(season, season_type, group_quantity, team_id)
    if skip_existing and raw_path.exists():
        logger.debug("Skip existing raw file %s", raw_path.name)
        return pd.read_csv(raw_path)

    advanced_frame = _fetch_measure(
        team_id, season, season_type, group_quantity, "Advanced"
    )
    if advanced_frame.empty:
        logger.warning(
            "No advanced lineup data for team=%s season=%s gq=%s",
            team_id, season, group_quantity,
        )
        return pd.DataFrame()

    available_columns = [c for c in _ADVANCED_COLUMNS if c in advanced_frame.columns]
    advanced_frame = advanced_frame[available_columns].copy()

    base_frame = _fetch_measure(team_id, season, season_type, group_quantity, "Base")
    if not base_frame.empty and "PLUS_MINUS" in base_frame.columns:
        plus_minus = base_frame[["GROUP_ID", "PLUS_MINUS"]].copy()
        advanced_frame = advanced_frame.merge(plus_minus, on="GROUP_ID", how="left")
    else:
        advanced_frame["PLUS_MINUS"] = pd.NA

    advanced_frame["season"] = season
    advanced_frame["season_type"] = season_type
    advanced_frame["group_quantity"] = group_quantity
    advanced_frame["team_id"] = team_id

    advanced_frame.to_csv(raw_path, index=False)
    logger.info(
        "Extracted %d lineups (team=%s, %s, %s, gq=%s)",
        len(advanced_frame), team_id, season, season_type, group_quantity,
    )
    return advanced_frame


def extract_lineups(
    team_ids: list[int],
    seasons: list[str],
    season_types: list[str],
    group_quantities: list[int],
    skip_existing: bool = True,
) -> pd.DataFrame:
    """Extract lineups across every requested combination and concatenate them.

    Args:
        team_ids: Teams to extract.
        seasons: Season labels.
        season_types: Season types (Regular Season / Playoffs).
        group_quantities: Lineup sizes (2-5).
        skip_existing: Resume by reusing already-downloaded raw files.

    Returns:
        A single concatenated DataFrame of all extracted lineups.
    """
    collected: list[pd.DataFrame] = []
    total_combinations = (
        len(team_ids) * len(seasons) * len(season_types) * len(group_quantities)
    )
    logger.info("Starting lineup extraction over %d combinations", total_combinations)

    for season in seasons:
        for season_type in season_types:
            for group_quantity in group_quantities:
                for team_id in team_ids:
                    frame = extract_team_lineups(
                        team_id=team_id,
                        season=season,
                        season_type=season_type,
                        group_quantity=group_quantity,
                        skip_existing=skip_existing,
                    )
                    if not frame.empty:
                        collected.append(frame)

    if not collected:
        cached = _load_cached_lineups()
        if not cached.empty:
            logger.info("Loaded %d lineup rows from local cache.", len(cached))
            return cached
        logger.warning("Lineup extraction produced no data.")
        return pd.DataFrame()

    combined = pd.concat(collected, ignore_index=True)
    combined_path = RAW_DIR / "lineups_combined.csv"
    combined.to_csv(combined_path, index=False)
    logger.info("Combined %d lineup rows -> %s", len(combined), combined_path.name)
    return combined


def _load_cached_lineups() -> pd.DataFrame:
    """Load previously saved lineup CSVs when the live API returns nothing."""
    candidates: list[Path] = [
        RAW_DIR / "lineups_combined.csv",
        RAW_DIR / "lineups_combined_demo.csv",
    ]
    candidates.extend(sorted(RAW_LINEUPS_DIR.glob("lineups_*.csv")))

    collected: list[pd.DataFrame] = []
    for path in candidates:
        if path.exists():
            try:
                frame = pd.read_csv(path)
                if not frame.empty:
                    collected.append(frame)
            except Exception as error:  # noqa: BLE001
                logger.debug("Could not read cache file %s: %s", path.name, error)

    if not collected:
        return pd.DataFrame()
    return pd.concat(collected, ignore_index=True).drop_duplicates(
        subset=["GROUP_ID", "team_id", "season", "season_type"],
        keep="last",
    )
