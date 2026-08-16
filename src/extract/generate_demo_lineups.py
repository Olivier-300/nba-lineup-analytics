"""Generate realistic demo lineup data when the NBA Stats API is unreachable.

Used for local development, Power BI prototyping and portfolio demos. Data is
synthetic but structurally identical to real API payloads.
"""

from __future__ import annotations

import itertools
from pathlib import Path

import numpy as np
import pandas as pd

from src.config import RAW_DIR, get_logger

logger = get_logger(__name__)

RAW_LINEUPS_DIR = RAW_DIR / "lineups"
MAX_LINEUPS_PER_COMBO = 18
PLAYERS_PER_TEAM = 8

# Small fixed rosters so group names look realistic in Power BI.
_TEAM_ROSTERS: dict[int, list[tuple[int, str]]] = {
    1610612737: [  # Atlanta Hawks
        (1629027, "Trae Young"),
        (1630552, "Jalen Johnson"),
        (1630168, "Onyeka Okongwu"),
        (1630249, "De'Andre Hunter"),
        (1629631, "Clint Capela"),
        (1630700, "AJ Griffin"),
        (1630180, "Keaton Wallace"),
        (1642259, "Zaccharie Risacher"),
    ],
    1610612738: [  # Boston Celtics
        (1628369, "Jayson Tatum"),
        (1627759, "Jaylen Brown"),
        (201143, "Al Horford"),
        (1628401, "Derrick White"),
        (1629674, "Kristaps Porzingis"),
        (1630202, "Payton Pritchard"),
        (1630573, "Sam Hauser"),
        (1630214, "Xavier Tillman"),
    ],
    1610612744: [  # Golden State Warriors
        (201939, "Stephen Curry"),
        (202691, "Klay Thompson"),
        (203110, "Draymond Green"),
        (1626172, "Kevon Looney"),
        (203952, "Andrew Wiggins"),
        (1630541, "Jonathan Kuminga"),
        (1630228, "Jordan Poole"),
        (1627780, "Gary Payton II"),
    ],
    1610612747: [  # Los Angeles Lakers
        (2544, "LeBron James"),
        (203076, "Anthony Davis"),
        (1629029, "Austin Reaves"),
        (1629216, "D'Angelo Russell"),
        (1629060, "Rui Hachimura"),
        (1629636, "Jarred Vanderbilt"),
        (1627752, "Taurean Prince"),
        (1630559, "Cam Reddish"),
    ],
}


def _roster_for_team(team_id: int, players: pd.DataFrame) -> list[tuple[int, str]]:
    """Return a player roster for demo generation."""
    if team_id in _TEAM_ROSTERS:
        return _TEAM_ROSTERS[team_id]

    fallback = players.head(PLAYERS_PER_TEAM)
    roster = [
        (int(row.player_id), str(row.player_name))
        for row in fallback.itertuples(index=False)
    ]
    return roster or [(999001, "Demo Player A"), (999002, "Demo Player B")]


def _build_group_id(player_ids: list[int]) -> str:
    return "-" + "-".join(str(pid) for pid in player_ids) + "-"


def _build_group_name(player_names: list[str]) -> str:
    return " - ".join(player_names)


def generate_demo_lineups(
    teams: pd.DataFrame,
    players: pd.DataFrame,
    team_ids: list[int],
    seasons: list[str],
    season_types: list[str],
    group_quantities: list[int],
) -> pd.DataFrame:
    """Build synthetic lineup rows matching the raw API column layout."""
    rows: list[dict[str, object]] = []

    for team_id in team_ids:
        roster = _roster_for_team(team_id, players)
        if len(roster) < 2:
            continue

        for season in seasons:
            for season_type in season_types:
                for group_quantity in group_quantities:
                    if len(roster) < group_quantity:
                        continue

                    seed = hash((team_id, season, season_type, group_quantity)) % (2**31)
                    rng = np.random.default_rng(seed)

                    combos = list(itertools.combinations(roster, group_quantity))
                    rng.shuffle(combos)
                    selected = combos[:MAX_LINEUPS_PER_COMBO]

                    for combo in selected:
                        player_ids = [pid for pid, _ in combo]
                        player_names = [name for _, name in combo]
                        minutes = float(rng.integers(35, 900))
                        gp = max(1, int(minutes // rng.integers(8, 20)))
                        wins = int(gp * rng.uniform(0.35, 0.75))
                        losses = gp - wins
                        off_rating = float(rng.uniform(102, 122))
                        def_rating = float(rng.uniform(102, 118))
                        net_rating = round(off_rating - def_rating, 1)

                        rows.append(
                            {
                                "GROUP_ID": _build_group_id(player_ids),
                                "GROUP_NAME": _build_group_name(player_names),
                                "GP": gp,
                                "W": wins,
                                "L": losses,
                                "W_PCT": round(wins / gp, 3),
                                "MIN": minutes,
                                "OFF_RATING": round(off_rating, 1),
                                "DEF_RATING": round(def_rating, 1),
                                "NET_RATING": net_rating,
                                "AST_PCT": round(float(rng.uniform(0.45, 0.75)), 3),
                                "AST_TO": round(float(rng.uniform(1.4, 2.8)), 2),
                                "AST_RATIO": round(float(rng.uniform(14, 24)), 1),
                                "OREB_PCT": round(float(rng.uniform(0.18, 0.32)), 3),
                                "DREB_PCT": round(float(rng.uniform(0.68, 0.82)), 3),
                                "REB_PCT": round(float(rng.uniform(0.42, 0.55)), 3),
                                "TM_TOV_PCT": round(float(rng.uniform(0.10, 0.16)), 3),
                                "EFG_PCT": round(float(rng.uniform(0.48, 0.58)), 3),
                                "TS_PCT": round(float(rng.uniform(0.52, 0.62)), 3),
                                "PACE": round(float(rng.uniform(96, 104)), 1),
                                "PIE": round(float(rng.uniform(0.45, 0.58)), 3),
                                "PLUS_MINUS": round(float(rng.uniform(-80, 120)), 1),
                                "season": season,
                                "season_type": season_type,
                                "group_quantity": group_quantity,
                                "team_id": team_id,
                            }
                        )

    if not rows:
        logger.warning("Demo generator produced no rows.")
        return pd.DataFrame()

    demo_frame = pd.DataFrame(rows)
    RAW_LINEUPS_DIR.mkdir(parents=True, exist_ok=True)
    demo_path = RAW_DIR / "lineups_combined_demo.csv"
    demo_frame.to_csv(demo_path, index=False)
    logger.info(
        "Generated %d demo lineup rows (API bypass) -> %s",
        len(demo_frame),
        demo_path.name,
    )
    return demo_frame
