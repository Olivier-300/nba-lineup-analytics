"""Orchestrate the full extraction step (teams, players, lineups)."""

from __future__ import annotations

from dataclasses import dataclass

import pandas as pd

from src.config import get_logger
from src.extract.extract_lineups import extract_lineups
from src.extract.extract_players import extract_players
from src.extract.extract_teams import extract_teams
from src.extract.generate_demo_lineups import generate_demo_lineups

logger = get_logger(__name__)


@dataclass
class RawDataBundle:
    """Container for the three raw datasets produced by extraction."""

    teams: pd.DataFrame
    players: pd.DataFrame
    lineups: pd.DataFrame


def run_extraction(
    seasons: list[str],
    season_types: list[str],
    group_quantities: list[int],
    team_limit: int | None = None,
    skip_existing: bool = True,
    demo_mode: bool = False,
) -> RawDataBundle:
    """Run teams, players and lineups extraction in sequence.

    Args:
        seasons: Season labels to extract.
        season_types: Season types to extract.
        group_quantities: Lineup sizes to extract.
        team_limit: Optional cap on number of teams (used by test mode).
        skip_existing: Reuse already-downloaded raw lineup files.

    Returns:
        A :class:`RawDataBundle` with the raw teams, players and lineups.
    """
    logger.info("=== EXTRACTION STEP ===")
    teams_frame = extract_teams()
    players_frame = extract_players(active_only=True)

    team_ids = teams_frame["team_id"].tolist()
    if team_limit is not None:
        team_ids = team_ids[:team_limit]
        logger.info("Test mode: limiting extraction to %d teams", len(team_ids))

    if demo_mode:
        logger.warning(
            "DEMO MODE: skipping live NBA API calls, generating synthetic lineups."
        )
        lineups_frame = generate_demo_lineups(
            teams=teams_frame,
            players=players_frame,
            team_ids=team_ids,
            seasons=seasons,
            season_types=season_types,
            group_quantities=group_quantities,
        )
    else:
        lineups_frame = extract_lineups(
            team_ids=team_ids,
            seasons=seasons,
            season_types=season_types,
            group_quantities=group_quantities,
            skip_existing=skip_existing,
        )
        if lineups_frame.empty:
            logger.warning(
                "Live API returned no data. Retry later or run with --demo_mode."
            )

    return RawDataBundle(
        teams=teams_frame,
        players=players_frame,
        lineups=lineups_frame,
    )
