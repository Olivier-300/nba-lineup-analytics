"""Stability score: how consistently a lineup is deployed.

A lineup that logs many minutes per game played is a coaching staple; one that
appears only sporadically is unstable. ``minutes / games_played`` captures that
intuition before normalisation.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from src.analytics import grouped_normalize


def compute_stability_score(frame: pd.DataFrame) -> pd.Series:
    """Compute the 0-100 stability score for each lineup row.

    Args:
        frame: DataFrame with ``minutes`` and ``games_played`` columns.

    Returns:
        Normalised stability score Series aligned to ``frame``.
    """
    minutes = pd.to_numeric(frame["minutes"], errors="coerce")
    games_played = pd.to_numeric(frame["games_played"], errors="coerce")

    minutes_per_game = minutes / games_played.replace(0, np.nan)

    working = frame.copy()
    working["_minutes_per_game"] = minutes_per_game.fillna(0.0)

    return grouped_normalize(working, "_minutes_per_game").round(2)
