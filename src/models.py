"""Lightweight container describing the star-schema tables in memory."""

from __future__ import annotations

from dataclasses import dataclass

import pandas as pd


@dataclass
class AnalyticalModel:
    """In-memory representation of the analytical star schema.

    Attributes are ordered by load dependency: dimensions first, fact last.
    """

    dim_team: pd.DataFrame
    dim_player: pd.DataFrame
    dim_season: pd.DataFrame
    dim_lineup: pd.DataFrame
    fact_lineup_performance: pd.DataFrame

    def as_ordered_tables(self) -> list[tuple[str, pd.DataFrame]]:
        """Return (table_name, dataframe) pairs in foreign-key-safe order."""
        return [
            ("dim_team", self.dim_team),
            ("dim_player", self.dim_player),
            ("dim_season", self.dim_season),
            ("dim_lineup", self.dim_lineup),
            ("fact_lineup_performance", self.fact_lineup_performance),
        ]
