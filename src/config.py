"""Central configuration for the NBA Lineup Analytics pipeline.

Loads environment variables, exposes filesystem paths, analytics thresholds
and a configured logger factory. Importing this module never triggers I/O
beyond reading the .env file, so it is safe to import anywhere.
"""

from __future__ import annotations

import logging
import os
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

# ---------------------------------------------------------------------------
# Filesystem paths
# ---------------------------------------------------------------------------
PROJECT_ROOT: Path = Path(__file__).resolve().parents[1]
DATA_DIR: Path = PROJECT_ROOT / "data"
RAW_DIR: Path = DATA_DIR / "raw"
PROCESSED_DIR: Path = DATA_DIR / "processed"
EXPORTS_POWERBI_DIR: Path = DATA_DIR / "exports_powerbi"
SQL_DIR: Path = PROJECT_ROOT / "sql"
LOGS_DIR: Path = PROJECT_ROOT / "logs"

for _directory in (RAW_DIR, PROCESSED_DIR, EXPORTS_POWERBI_DIR, LOGS_DIR):
    _directory.mkdir(parents=True, exist_ok=True)

# Database schema that holds the star model.
DB_SCHEMA: str = "nba"


@dataclass(frozen=True)
class DatabaseSettings:
    """PostgreSQL connection settings read from the environment."""

    user: str = os.getenv("POSTGRES_USER", "nba_user")
    password: str = os.getenv("POSTGRES_PASSWORD", "nba_password")
    database: str = os.getenv("POSTGRES_DB", "nba_lineup_db")
    host: str = os.getenv("POSTGRES_HOST", "localhost")
    port: int = int(os.getenv("POSTGRES_PORT", "5433"))

    @property
    def sqlalchemy_url(self) -> str:
        """Return the SQLAlchemy connection string for psycopg2."""
        return (
            f"postgresql+psycopg2://{self.user}:{self.password}"
            f"@{self.host}:{self.port}/{self.database}"
        )


@dataclass(frozen=True)
class NbaApiSettings:
    """Tuning for the (rate-limited) NBA Stats API."""

    timeout: int = int(os.getenv("NBA_API_TIMEOUT", "120"))
    sleep_seconds: float = float(os.getenv("NBA_API_SLEEP_SECONDS", "3.0"))
    max_retries: int = int(os.getenv("NBA_API_MAX_RETRIES", "5"))


@dataclass(frozen=True)
class AnalyticsThresholds:
    """Business thresholds used to flag and classify lineups.

    Centralising them keeps the metric logic readable and tweakable in one
    place rather than scattering magic numbers across the analytics modules.
    """

    # Minimum minutes for a lineup to qualify for the underused analysis.
    min_minutes_for_underused: float = 30.0

    # Sample reliability buckets (in minutes).
    low_sample_max: float = 30.0
    medium_sample_max: float = 150.0

    # Percentile cut-offs (0-1) used by the lineup categorisation logic.
    high_net_rating_quantile: float = 0.70
    low_net_rating_quantile: float = 0.30
    high_minutes_quantile: float = 0.70
    low_minutes_quantile: float = 0.30


@dataclass(frozen=True)
class PipelineDefaults:
    """Default parameters used when the CLI does not override them."""

    seasons: tuple[str, ...] = ("2023-24", "2024-25")
    season_types: tuple[str, ...] = ("Regular Season",)
    group_quantities: tuple[int, ...] = (2, 3, 4, 5)

    # Test mode keeps API usage tiny for quick smoke runs.
    test_seasons: tuple[str, ...] = ("2024-25",)
    test_group_quantities: tuple[int, ...] = (2, 5)
    test_team_count: int = 2


DB_SETTINGS = DatabaseSettings()
NBA_API_SETTINGS = NbaApiSettings()
THRESHOLDS = AnalyticsThresholds()
PIPELINE_DEFAULTS = PipelineDefaults()

VALID_SEASON_TYPES: tuple[str, ...] = ("Regular Season", "Playoffs")
VALID_GROUP_QUANTITIES: tuple[int, ...] = (2, 3, 4, 5)


# ---------------------------------------------------------------------------
# Logging
# ---------------------------------------------------------------------------
_LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO").upper()
_LOG_FORMAT = "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s"


def get_logger(name: str) -> logging.Logger:
    """Return a module logger configured with console + file handlers.

    Args:
        name: Logger name, conventionally ``__name__`` of the caller.

    Returns:
        A configured :class:`logging.Logger` (idempotent across calls).
    """
    logger = logging.getLogger(name)
    if logger.handlers:
        return logger

    logger.setLevel(_LOG_LEVEL)
    formatter = logging.Formatter(_LOG_FORMAT)

    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)

    file_handler = logging.FileHandler(LOGS_DIR / "pipeline.log", encoding="utf-8")
    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)

    logger.propagate = False
    return logger
