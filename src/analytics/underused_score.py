"""Underused score: strong lineups the coaching staff barely plays.

High net rating combined with low minutes flags a hidden gem. Lineups below a
minimum minutes threshold are excluded because a handful of minutes is noise,
not an underused asset.
"""

from __future__ import annotations

import pandas as pd

from src.analytics import grouped_normalize
from src.config import THRESHOLDS


def compute_underused_score(frame: pd.DataFrame) -> pd.Series:
    """Compute the 0-100 underused score for each lineup row.

    Args:
        frame: DataFrame with ``net_rating`` and ``minutes`` columns.

    Returns:
        Underused score Series; rows under the minutes threshold score 0.
    """
    normalized_net_rating = grouped_normalize(frame, "net_rating") / 100.0
    normalized_minutes = grouped_normalize(frame, "minutes") / 100.0

    raw_score = normalized_net_rating * (1.0 - normalized_minutes)

    minutes = pd.to_numeric(frame["minutes"], errors="coerce").fillna(0.0)
    below_threshold = minutes < THRESHOLDS.min_minutes_for_underused
    raw_score = raw_score.mask(below_threshold, other=0.0)

    working = frame.copy()
    working["_underused_raw"] = raw_score
    return grouped_normalize(working, "_underused_raw").round(2)
