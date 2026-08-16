"""Core lineup scoring: impact, offensive/defensive profiles and categories.

These metrics power the executive overview, the offensive/defensive quadrant
and the lineup categorisation used throughout the Power BI report.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from src.analytics import NORMALIZATION_KEYS, grouped_normalize, minutes_weight
from src.config import THRESHOLDS

# Offensive blend weights (sum to 1.0).
_OFF_WEIGHTS: dict[str, float] = {
    "off_rating": 0.40,
    "efg_pct": 0.20,
    "ts_pct": 0.20,
    "ast_ratio": 0.10,
    "pace": 0.10,
}

# Defensive blend weights (sum to 1.0); def_rating is inverted (low = good).
_DEF_WEIGHTS: dict[str, float] = {
    "def_rating": 0.45,
    "dreb_pct": 0.25,
    "reb_pct": 0.15,
    "plus_minus": 0.15,
}


def compute_lineup_impact_score(frame: pd.DataFrame) -> pd.Series:
    """Net rating weighted by log-minutes, normalised to 0-100."""
    working = frame.copy()
    working["_impact_raw"] = (
        pd.to_numeric(working["net_rating"], errors="coerce")
        * minutes_weight(working["minutes"])
    )
    return grouped_normalize(working, "_impact_raw").round(2)


def compute_offensive_score(frame: pd.DataFrame) -> pd.Series:
    """Blend offensive indicators into a 0-100 score."""
    score = pd.Series(0.0, index=frame.index)
    for column, weight in _OFF_WEIGHTS.items():
        score += weight * (grouped_normalize(frame, column) / 100.0)
    working = frame.copy()
    working["_off_raw"] = score
    return grouped_normalize(working, "_off_raw").round(2)


def compute_defensive_score(frame: pd.DataFrame) -> pd.Series:
    """Blend defensive indicators (def_rating inverted) into a 0-100 score."""
    score = pd.Series(0.0, index=frame.index)
    for column, weight in _DEF_WEIGHTS.items():
        invert = column == "def_rating"
        score += weight * (grouped_normalize(frame, column, invert=invert) / 100.0)
    working = frame.copy()
    working["_def_raw"] = score
    return grouped_normalize(working, "_def_raw").round(2)


def compute_two_way_balance_score(frame: pd.DataFrame) -> pd.Series:
    """Average of normalised offence and inverted defence (0-100)."""
    normalized_off = grouped_normalize(frame, "off_rating")
    normalized_def_inverse = grouped_normalize(frame, "def_rating", invert=True)
    balance = (normalized_off + normalized_def_inverse) / 2.0
    return balance.round(2)


def compute_sample_reliability_flag(frame: pd.DataFrame) -> pd.Series:
    """Bucket each lineup by its minutes sample size."""
    minutes = pd.to_numeric(frame["minutes"], errors="coerce").fillna(0.0)

    conditions = [
        minutes < THRESHOLDS.low_sample_max,
        minutes <= THRESHOLDS.medium_sample_max,
    ]
    labels = ["Low Sample", "Medium Sample"]
    return pd.Series(
        np.select(conditions, labels, default="Reliable Sample"),
        index=frame.index,
    )


def _grouped_quantile(frame: pd.DataFrame, column: str, quantile: float) -> pd.Series:
    """Return the cohort quantile threshold broadcast to each row."""
    return frame.groupby(NORMALIZATION_KEYS, dropna=False)[column].transform(
        lambda values: values.quantile(quantile)
    )


def compute_lineup_category(frame: pd.DataFrame) -> pd.Series:
    """Classify each lineup into a business category.

    Uses cohort quantiles so "high" and "low" are relative to comparable
    lineups rather than to absolute, size-dependent thresholds.
    """
    net = pd.to_numeric(frame["net_rating"], errors="coerce")
    minutes = pd.to_numeric(frame["minutes"], errors="coerce")
    off = pd.to_numeric(frame["off_rating"], errors="coerce")
    deff = pd.to_numeric(frame["def_rating"], errors="coerce")

    high_net = net >= _grouped_quantile(frame, "net_rating", THRESHOLDS.high_net_rating_quantile)
    low_net = net <= _grouped_quantile(frame, "net_rating", THRESHOLDS.low_net_rating_quantile)
    high_min = minutes >= _grouped_quantile(frame, "minutes", THRESHOLDS.high_minutes_quantile)
    low_min = minutes <= _grouped_quantile(frame, "minutes", THRESHOLDS.low_minutes_quantile)
    high_off = off >= _grouped_quantile(frame, "off_rating", THRESHOLDS.high_net_rating_quantile)
    bad_def = deff >= _grouped_quantile(frame, "def_rating", THRESHOLDS.high_net_rating_quantile)
    good_def = deff <= _grouped_quantile(frame, "def_rating", THRESHOLDS.low_net_rating_quantile)

    conditions = [
        high_net & high_min,
        high_net & low_min,
        high_min & low_net,
        high_off & bad_def,
        good_def & ~high_off,
    ]
    labels = [
        "Elite Lineup",
        "Underused Gem",
        "High Usage / Low Impact",
        "Offensive Firepower",
        "Defensive Anchor",
    ]
    return pd.Series(
        np.select(conditions, labels, default="Balanced Lineup"),
        index=frame.index,
    )
