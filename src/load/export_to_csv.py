"""Export the analytical model and Power BI views to clean CSV files.

This export is database-independent: the Power BI views are rebuilt in pandas
from the in-memory model, so Option B (CSV import) works even without a running
PostgreSQL instance.
"""

from __future__ import annotations

import pandas as pd

from src.config import EXPORTS_POWERBI_DIR, get_logger
from src.models import AnalyticalModel

logger = get_logger(__name__)


def _build_overview(model: AnalyticalModel) -> pd.DataFrame:
    """Join the fact with its dimensions into a denormalised overview."""
    overview = (
        model.fact_lineup_performance
        .merge(
            model.dim_lineup[
                ["lineup_id", "group_id", "group_name",
                 "player_1_name", "player_2_name", "player_3_name",
                 "player_4_name", "player_5_name"]
            ],
            on="lineup_id",
            how="left",
        )
        .merge(
            model.dim_team[["team_id", "team_name", "team_abbreviation", "conference"]],
            on="team_id",
            how="left",
        )
        .merge(
            model.dim_season[["season_id", "season_label"]],
            on="season_id",
            how="left",
        )
    )
    return overview


def _build_best_by_group(overview: pd.DataFrame, group_quantity: int, sort_column: str) -> pd.DataFrame:
    """Filter the overview to one group size and sort by a score column."""
    subset = overview[overview["group_quantity"] == group_quantity].copy()
    return subset.sort_values(sort_column, ascending=False).reset_index(drop=True)


def _build_underused(overview: pd.DataFrame) -> pd.DataFrame:
    """Lineups flagged as underused gems or with a high underused score."""
    mask = (overview["lineup_category"] == "Underused Gem") | (
        (overview["underused_score"] >= 60) & (overview["net_rating"] > 0)
    )
    return overview[mask].sort_values("underused_score", ascending=False).reset_index(drop=True)


def _build_chemistry_edges(overview: pd.DataFrame) -> pd.DataFrame:
    """Reshape duos into source/target graph edges."""
    duos = overview[overview["group_quantity"] == 2].copy()
    duos = duos.dropna(subset=["player_1_name", "player_2_name"])
    edges = pd.DataFrame(
        {
            "source_player": duos["player_1_name"],
            "target_player": duos["player_2_name"],
            "team": duos["team_name"],
            "season": duos["season_label"],
            "season_type": duos["season_type"],
            "minutes": duos["minutes"],
            "net_rating": duos["net_rating"],
            "chemistry_score": duos["chemistry_score"],
        }
    )
    return edges.reset_index(drop=True)


def _build_chemistry_nodes(edges: pd.DataFrame) -> pd.DataFrame:
    """Aggregate edge endpoints into player nodes for the network visual."""
    if edges.empty:
        return pd.DataFrame(
            columns=["player_name", "team", "total_minutes",
                     "avg_net_rating", "avg_chemistry_score"]
        )

    stacked = pd.concat(
        [
            edges.rename(columns={"source_player": "player_name"})[
                ["player_name", "team", "minutes", "net_rating", "chemistry_score"]
            ],
            edges.rename(columns={"target_player": "player_name"})[
                ["player_name", "team", "minutes", "net_rating", "chemistry_score"]
            ],
        ],
        ignore_index=True,
    )
    nodes = stacked.groupby(["player_name", "team"], dropna=False).agg(
        total_minutes=("minutes", "sum"),
        avg_net_rating=("net_rating", "mean"),
        avg_chemistry_score=("chemistry_score", "mean"),
    ).reset_index()
    nodes[["total_minutes", "avg_net_rating", "avg_chemistry_score"]] = nodes[
        ["total_minutes", "avg_net_rating", "avg_chemistry_score"]
    ].round(2)
    return nodes


def _build_team_rotation_summary(overview: pd.DataFrame) -> pd.DataFrame:
    """Aggregate rotation efficiency metrics per team / season / type."""
    grouped = overview.groupby(
        ["team_id", "team_name", "team_abbreviation", "conference",
         "season_label", "season_type"],
        dropna=False,
    )
    summary = grouped.agg(
        lineups_count=("lineup_perf_id", "count"),
        avg_lineup_impact_score=("lineup_impact_score", "mean"),
        avg_net_rating=("net_rating", "mean"),
        avg_two_way_balance_score=("two_way_balance_score", "mean"),
        total_minutes=("minutes", "sum"),
        best_net_rating=("net_rating", "max"),
        best_lineup_impact_score=("lineup_impact_score", "max"),
    ).reset_index()

    reliable = (
        overview[overview["sample_reliability_flag"] == "Reliable Sample"]
        .groupby(["team_id", "season_label", "season_type"], dropna=False)
        .size()
        .reset_index(name="reliable_lineups_count")
    )
    summary = summary.merge(
        reliable, on=["team_id", "season_label", "season_type"], how="left"
    )
    summary["reliable_lineups_count"] = summary["reliable_lineups_count"].fillna(0).astype(int)

    numeric_columns = [
        "avg_lineup_impact_score", "avg_net_rating", "avg_two_way_balance_score",
        "total_minutes", "best_net_rating", "best_lineup_impact_score",
    ]
    summary[numeric_columns] = summary[numeric_columns].round(2)
    return summary


def _write_csv(frame: pd.DataFrame, filename: str) -> None:
    """Write a DataFrame to the Power BI export folder."""
    output_path = EXPORTS_POWERBI_DIR / filename
    frame.to_csv(output_path, index=False, encoding="utf-8-sig")
    logger.info("Exported %s (%d rows)", filename, len(frame))


def export_model_to_csv(model: AnalyticalModel) -> None:
    """Export dimensions, fact and Power BI views as CSV files.

    Args:
        model: The in-memory analytical model to export.
    """
    logger.info("=== EXPORT STEP (CSV for Power BI) ===")

    _write_csv(model.dim_team, "dim_team.csv")
    _write_csv(model.dim_player, "dim_player.csv")
    _write_csv(model.dim_season, "dim_season.csv")
    _write_csv(model.dim_lineup, "dim_lineup.csv")
    _write_csv(model.fact_lineup_performance, "fact_lineup_performance.csv")

    overview = _build_overview(model)
    _write_csv(overview, "vw_lineup_overview.csv")
    _write_csv(_build_best_by_group(overview, 2, "chemistry_score"), "vw_best_duos.csv")
    _write_csv(_build_best_by_group(overview, 3, "lineup_impact_score"), "vw_best_trios.csv")
    _write_csv(_build_best_by_group(overview, 5, "lineup_impact_score"), "vw_best_five_man_lineups.csv")
    _write_csv(_build_underused(overview), "vw_underused_lineups.csv")

    chemistry_edges = _build_chemistry_edges(overview)
    _write_csv(chemistry_edges, "vw_player_chemistry_edges.csv")
    _write_csv(_build_chemistry_nodes(chemistry_edges), "vw_player_chemistry_nodes.csv")

    _write_csv(_build_team_rotation_summary(overview), "vw_team_rotation_summary.csv")

    logger.info("CSV export complete -> %s", EXPORTS_POWERBI_DIR)
