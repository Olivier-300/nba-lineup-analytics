"""Extract the 30 NBA franchises into a raw teams CSV.

Team identity is stable, so this uses nba_api's bundled static data (no
network call) and enriches it with a hard-coded conference mapping.
"""

from __future__ import annotations

import pandas as pd
from nba_api.stats.static import teams as static_teams

from src.config import RAW_DIR, get_logger

logger = get_logger(__name__)

RAW_TEAMS_PATH = RAW_DIR / "teams.csv"

# Conference is not part of nba_api static data; this mapping is stable.
EASTERN_CONFERENCE_ABBR: frozenset[str] = frozenset(
    {"ATL", "BOS", "BKN", "CHA", "CHI", "CLE", "DET", "IND",
     "MIA", "MIL", "NYK", "ORL", "PHI", "TOR", "WAS"}
)


def _resolve_conference(abbreviation: str) -> str:
    """Return 'East' or 'West' for a team abbreviation."""
    return "East" if abbreviation in EASTERN_CONFERENCE_ABBR else "West"


def extract_teams() -> pd.DataFrame:
    """Build a raw teams DataFrame and persist it to data/raw.

    Returns:
        DataFrame with one row per franchise.
    """
    raw_team_records = static_teams.get_teams()
    teams_frame = pd.DataFrame(raw_team_records)

    teams_frame = teams_frame.rename(
        columns={
            "id": "team_id",
            "full_name": "team_name",
            "abbreviation": "team_abbreviation",
        }
    )
    teams_frame["conference"] = teams_frame["team_abbreviation"].map(_resolve_conference)

    columns = ["team_id", "team_name", "team_abbreviation", "city", "conference"]
    teams_frame = teams_frame[columns]

    teams_frame.to_csv(RAW_TEAMS_PATH, index=False)
    logger.info("Extracted %d teams -> %s", len(teams_frame), RAW_TEAMS_PATH.name)
    return teams_frame


if __name__ == "__main__":
    extract_teams()
