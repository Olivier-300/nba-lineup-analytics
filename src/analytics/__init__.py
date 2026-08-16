"""Analytics layer: derived lineup metrics and scores.

All scores are normalised on a 0-100 scale *within comparable cohorts*
(same season, season type and group quantity) so that duos are ranked against
duos and five-man units against five-man units.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

# Cohort within which scores are normalised for fair comparison.
NORMALIZATION_KEYS: list[str] = ["season", "season_type", "group_quantity"]


def min_max_normalize(series: pd.Series) -> pd.Series:
    """Scale a numeric series to the 0-100 range.

    A constant (or empty) series maps to 50 so it never dominates blends.

    Args:
        series: Numeric series to scale.

    Returns:
        Series scaled to [0, 100].
    """
    numeric = pd.to_numeric(series, errors="coerce")
    minimum = numeric.min()
    maximum = numeric.max()

    if pd.isna(minimum) or pd.isna(maximum) or maximum == minimum:
        return pd.Series(50.0, index=series.index)

    return (numeric - minimum) / (maximum - minimum) * 100.0


def grouped_normalize(
    frame: pd.DataFrame,
    value_column: str,
    group_keys: list[str] | None = None,
    invert: bool = False,
) -> pd.Series:
    """Normalise a column to 0-100 within each cohort.

    Args:
        frame: Source DataFrame.
        value_column: Column to normalise.
        group_keys: Cohort keys; defaults to :data:`NORMALIZATION_KEYS`.
        invert: When True, lower raw values yield higher scores (useful for
            defensive rating where smaller is better).

    Returns:
        Normalised Series aligned to ``frame``'s index.
    """
    keys = group_keys or NORMALIZATION_KEYS
    normalized = frame.groupby(keys, dropna=False)[value_column].transform(
        min_max_normalize
    )
    if invert:
        return 100.0 - normalized
    return normalized


def minutes_weight(minutes: pd.Series) -> pd.Series:
    """Return a log-based minutes weight that dampens small samples."""
    return np.log1p(pd.to_numeric(minutes, errors="coerce").fillna(0.0))
