"""Assemble the fact table and the season dimension with all derived metrics.

This module is the bridge between cleaned lineups and the analytical model:
it calls every analytics function, builds ``dim_season`` and produces the fully
scored ``fact_lineup_performance`` table.
"""

from __future__ import annotations

import pandas as pd

from src.analytics.chemistry_score import compute_chemistry_score
from src.analytics.lineup_ranking import (
    compute_defensive_score,
    compute_lineup_category,
    compute_lineup_impact_score,
    compute_offensive_score,
    compute_sample_reliability_flag,
    compute_two_way_balance_score,
)
from src.analytics.stability_score import compute_stability_score
from src.analytics.underused_score import compute_underused_score
from src.config import get_logger

logger = get_logger(__name__)

_SEASON_TYPE_CODE: dict[str, str] = {
    "Regular Season": "RS",
    "Playoffs": "PO",
}

_FACT_NUMERIC_COLUMNS: list[str] = [
    "games_played", "wins", "losses", "win_pct", "minutes",
    "off_rating", "def_rating", "net_rating", "ast_pct", "ast_to", "ast_ratio",
    "oreb_pct", "dreb_pct", "reb_pct", "tm_tov_pct", "efg_pct", "ts_pct",
    "pace", "pie", "plus_minus",
]


def build_season_dimension(clean_lineups: pd.DataFrame) -> pd.DataFrame:
    """Build ``dim_season`` from the season labels present in the data."""
    labels = sorted(clean_lineups["season"].dropna().unique().tolist())
    records: list[dict[str, object]] = []
    for label in labels:
        start_year = int(str(label)[:4])
        records.append(
            {
                "season_id": start_year,
                "season_label": str(label),
                "start_year": start_year,
                "end_year": start_year + 1,
            }
        )
    dim_season = pd.DataFrame(records)
    logger.info("Built dim_season: %d seasons", len(dim_season))
    return dim_season


def _season_label_to_id(label: str) -> int:
    """Convert a season label such as ``"2023-24"`` to its id (start year)."""
    return int(str(label)[:4])


def _build_perf_id(row: pd.Series) -> str:
    """Build a stable surrogate key for a fact row."""
    season_code = _SEASON_TYPE_CODE.get(str(row["season_type"]), "NA")
    return f"{row['lineup_id']}_{int(row['team_id'])}_{row['season_id']}_{season_code}"


def build_fact_lineup_performance(clean_lineups_with_ids: pd.DataFrame) -> pd.DataFrame:
    """Compute every metric and assemble the lineup performance fact table.

    Args:
        clean_lineups_with_ids: Cleaned lineups carrying a ``lineup_id`` column.

    Returns:
        The ``fact_lineup_performance`` DataFrame, fully scored.
    """
    if clean_lineups_with_ids.empty:
        logger.warning("No lineups to score; returning empty fact table.")
        return clean_lineups_with_ids

    fact = clean_lineups_with_ids.copy()
    fact["season_id"] = fact["season"].map(_season_label_to_id)

    logger.info("Computing derived lineup metrics...")
    fact["lineup_impact_score"] = compute_lineup_impact_score(fact)
    fact["stability_score"] = compute_stability_score(fact)
    fact["underused_score"] = compute_underused_score(fact)
    fact["two_way_balance_score"] = compute_two_way_balance_score(fact)
    fact["offensive_score"] = compute_offensive_score(fact)
    fact["defensive_score"] = compute_defensive_score(fact)
    fact["chemistry_score"] = compute_chemistry_score(fact)
    fact["sample_reliability_flag"] = compute_sample_reliability_flag(fact)
    fact["lineup_category"] = compute_lineup_category(fact)

    fact["lineup_perf_id"] = fact.apply(_build_perf_id, axis=1)
    fact = fact.drop_duplicates(subset="lineup_perf_id").reset_index(drop=True)

    fact_columns = [
        "lineup_perf_id", "lineup_id", "team_id", "season_id", "season_type",
        "group_quantity", *_FACT_NUMERIC_COLUMNS,
        "lineup_impact_score", "stability_score", "underused_score",
        "two_way_balance_score", "offensive_score", "defensive_score",
        "chemistry_score", "sample_reliability_flag", "lineup_category",
    ]
    fact = fact[fact_columns]
    logger.info("Built fact_lineup_performance: %d rows", len(fact))
    return fact
