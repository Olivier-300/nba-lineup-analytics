"""Chemistry score: how well a group of players performs together.

Blends a minutes-weighted net rating with winning percentage and raw plus
minus, then normalises within cohort. Although it works for any group size,
it is most meaningful for duos and trios where chemistry is the story.
"""

from __future__ import annotations

import pandas as pd

from src.analytics import grouped_normalize, minutes_weight

# Blend weights for the three chemistry components (sum to 1.0).
_NET_RATING_WEIGHT = 0.55
_WIN_PCT_WEIGHT = 0.20
_PLUS_MINUS_WEIGHT = 0.25


def compute_chemistry_score(frame: pd.DataFrame) -> pd.Series:
    """Compute the 0-100 chemistry score for each lineup row.

    Args:
        frame: DataFrame with ``net_rating``, ``minutes``, ``win_pct`` and
            ``plus_minus`` columns.

    Returns:
        Normalised chemistry score Series aligned to ``frame``.
    """
    working = frame.copy()

    # Minutes-weighted net rating rewards sustained, not fluky, performance.
    working["_weighted_net_rating"] = (
        pd.to_numeric(working["net_rating"], errors="coerce")
        * minutes_weight(working["minutes"])
    )

    normalized_net = grouped_normalize(working, "_weighted_net_rating") / 100.0
    normalized_win = grouped_normalize(working, "win_pct") / 100.0
    normalized_plus_minus = grouped_normalize(working, "plus_minus") / 100.0

    blended = (
        _NET_RATING_WEIGHT * normalized_net
        + _WIN_PCT_WEIGHT * normalized_win
        + _PLUS_MINUS_WEIGHT * normalized_plus_minus
    )

    working["_chemistry_raw"] = blended
    return grouped_normalize(working, "_chemistry_raw").round(2)
