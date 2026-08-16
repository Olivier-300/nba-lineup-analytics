"""End-to-end pipeline entry point.

Runs extraction -> cleaning -> metric computation -> PostgreSQL load -> CSV
export. Configure it through the CLI, e.g.::

    python -m src.main --seasons 2023-24 2024-25 --season_type "Regular Season" \
        --group_quantities 2 3 4 5

Or run a fast smoke test (1 season, 2 teams, group quantities 2 and 5)::

    python -m src.main --test_mode
"""

from __future__ import annotations

import argparse
import sys

from src.config import (
    PIPELINE_DEFAULTS,
    VALID_GROUP_QUANTITIES,
    VALID_SEASON_TYPES,
    get_logger,
)
from src.database import test_connection
from src.extract.extract_all import run_extraction
from src.load.export_to_csv import export_model_to_csv
from src.load.load_to_postgres import load_model
from src.models import AnalyticalModel
from src.transform.build_lineup_ids import attach_lineup_id, build_lineup_dimension
from src.transform.build_metrics import (
    build_fact_lineup_performance,
    build_season_dimension,
)
from src.transform.clean_lineups import clean_lineups
from src.transform.clean_players import clean_players

logger = get_logger(__name__)


def _parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    """Parse command-line arguments for the pipeline."""
    parser = argparse.ArgumentParser(
        description="NBA Lineup Analytics ETL pipeline.",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    parser.add_argument(
        "--seasons", nargs="+", default=list(PIPELINE_DEFAULTS.seasons),
        help='Season labels, e.g. 2023-24 2024-25.',
    )
    parser.add_argument(
        "--season_type", nargs="+", default=list(PIPELINE_DEFAULTS.season_types),
        choices=list(VALID_SEASON_TYPES),
        help="Season type(s) to extract.",
    )
    parser.add_argument(
        "--group_quantities", nargs="+", type=int,
        default=list(PIPELINE_DEFAULTS.group_quantities),
        choices=list(VALID_GROUP_QUANTITIES),
        help="Lineup sizes to extract (2-5).",
    )
    parser.add_argument(
        "--test_mode", action="store_true",
        help="Fast smoke run: 1 season, 2 teams, group quantities 2 and 5.",
    )
    parser.add_argument(
        "--demo_mode", action="store_true",
        help="Skip the NBA API and generate synthetic demo lineups (Power BI / local dev).",
    )
    parser.add_argument(
        "--no_db", action="store_true",
        help="Skip the PostgreSQL load and only export CSV files.",
    )
    parser.add_argument(
        "--refresh", action="store_true",
        help="Re-download raw lineup files instead of reusing cached ones.",
    )
    return parser.parse_args(argv)


def _resolve_parameters(args: argparse.Namespace) -> tuple[list[str], list[str], list[int], int | None]:
    """Resolve effective run parameters, honouring test mode overrides."""
    if args.test_mode:
        logger.info("Running in TEST MODE (reduced scope).")
        return (
            list(PIPELINE_DEFAULTS.test_seasons),
            list(PIPELINE_DEFAULTS.season_types),
            list(PIPELINE_DEFAULTS.test_group_quantities),
            PIPELINE_DEFAULTS.test_team_count,
        )
    return args.seasons, args.season_type, args.group_quantities, None


def _build_model(raw_bundle) -> AnalyticalModel:
    """Clean raw data and assemble the analytical star schema."""
    logger.info("=== TRANSFORM STEP ===")
    dim_player = clean_players(raw_bundle.players)
    clean_lineup_rows = clean_lineups(raw_bundle.lineups)

    if clean_lineup_rows.empty:
        raise RuntimeError(
            "No lineup data after cleaning. The NBA API may be unreachable — "
            "retry later or run: python -m src.main --test_mode --demo_mode --no_db"
        )

    clean_lineup_rows = attach_lineup_id(clean_lineup_rows)
    dim_lineup = build_lineup_dimension(clean_lineup_rows)
    dim_season = build_season_dimension(clean_lineup_rows)
    fact = build_fact_lineup_performance(clean_lineup_rows)

    return AnalyticalModel(
        dim_team=raw_bundle.teams,
        dim_player=dim_player,
        dim_season=dim_season,
        dim_lineup=dim_lineup,
        fact_lineup_performance=fact,
    )


def run_pipeline(args: argparse.Namespace) -> int:
    """Execute the full pipeline and return a process exit code."""
    seasons, season_types, group_quantities, team_limit = _resolve_parameters(args)
    logger.info(
        "Pipeline parameters | seasons=%s | types=%s | groups=%s",
        seasons, season_types, group_quantities,
    )

    raw_bundle = run_extraction(
        seasons=seasons,
        season_types=season_types,
        group_quantities=group_quantities,
        team_limit=team_limit,
        skip_existing=not args.refresh,
        demo_mode=args.demo_mode,
    )

    model = _build_model(raw_bundle)

    if args.no_db:
        logger.info("Skipping PostgreSQL load (--no_db).")
    elif test_connection():
        load_model(model)
    else:
        logger.warning(
            "Database unreachable; skipping load and exporting CSV only. "
            "Start PostgreSQL (docker compose up -d) to enable the DB load."
        )

    export_model_to_csv(model)
    logger.info("Pipeline finished successfully.")
    return 0


def main(argv: list[str] | None = None) -> int:
    """CLI entry point with top-level error handling."""
    args = _parse_args(argv)
    try:
        return run_pipeline(args)
    except Exception as error:  # noqa: BLE001 - top-level guard for clean exit
        logger.exception("Pipeline failed: %s", error)
        return 1


if __name__ == "__main__":
    sys.exit(main())
