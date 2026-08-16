"""Thin resilient wrapper around the nba_api endpoints.

The public NBA Stats API is rate-limited and frequently times out. Every call
goes through :func:`call_with_retry` (backoff, warmup, browser-like headers).
"""

from __future__ import annotations

import time
from collections.abc import Callable
from typing import TypeVar

import pandas as pd
import requests
from requests.adapters import HTTPAdapter
from requests.exceptions import ReadTimeout, RequestException
from urllib3.util.retry import Retry

from src.config import NBA_API_SETTINGS, get_logger

logger = get_logger(__name__)

T = TypeVar("T")

_warmed_up = False

# Headers mimicking a real browser session on nba.com -> stats.nba.com.
NBA_STATS_HEADERS: dict[str, str] = {
    "Host": "stats.nba.com",
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
    ),
    "Accept": "application/json, text/plain, */*",
    "Accept-Language": "en-US,en;q=0.9",
    "Accept-Encoding": "gzip, deflate, br",
    "Referer": "https://www.nba.com/",
    "Origin": "https://www.nba.com",
    "Connection": "keep-alive",
    "Sec-Fetch-Dest": "empty",
    "Sec-Fetch-Mode": "cors",
    "Sec-Fetch-Site": "same-site",
}


def _build_session() -> requests.Session:
    """Return a requests session with retries configured for transient errors."""
    session = requests.Session()
    session.headers.update(NBA_STATS_HEADERS)
    retry_policy = Retry(
        total=2,
        connect=2,
        read=2,
        backoff_factor=1.0,
        status_forcelist=(429, 500, 502, 503, 504),
        allowed_methods=("GET",),
    )
    adapter = HTTPAdapter(max_retries=retry_policy)
    session.mount("https://", adapter)
    return session


def warmup_nba_stats() -> None:
    """Prime cookies by hitting nba.com before the first stats.nba.com call."""
    global _warmed_up
    if _warmed_up:
        return
    try:
        session = _build_session()
        session.get("https://www.nba.com/", timeout=30)
        time.sleep(2.0)
        _warmed_up = True
        logger.debug("NBA Stats warmup completed.")
    except RequestException as error:
        logger.debug("NBA Stats warmup skipped: %s", error)


def call_with_retry(endpoint_factory: Callable[[], T], description: str) -> T | None:
    """Call an nba_api endpoint factory with retries and backoff."""
    warmup_nba_stats()
    settings = NBA_API_SETTINGS

    for attempt in range(1, settings.max_retries + 1):
        try:
            result = endpoint_factory()
            time.sleep(settings.sleep_seconds)
            return result
        except (ReadTimeout, RequestException) as error:
            backoff = settings.sleep_seconds * (2 ** attempt)
            logger.warning(
                "NBA API call failed (%s) attempt %d/%d: %s -> retry in %.1fs",
                description,
                attempt,
                settings.max_retries,
                error,
                backoff,
            )
            time.sleep(backoff)
        except Exception as error:  # noqa: BLE001
            logger.error("Unexpected NBA API error (%s): %s", description, error)
            return None

    logger.error(
        "Giving up on NBA API call after %d attempts: %s",
        settings.max_retries,
        description,
    )
    return None


def endpoint_to_dataframe(endpoint_object: object, dataset_index: int = 0) -> pd.DataFrame:
    """Convert an nba_api endpoint result into a DataFrame."""
    if endpoint_object is None:
        return pd.DataFrame()
    try:
        frames = endpoint_object.get_data_frames()  # type: ignore[attr-defined]
    except Exception as error:  # noqa: BLE001
        logger.error("Could not parse endpoint payload: %s", error)
        return pd.DataFrame()

    if not frames or dataset_index >= len(frames):
        return pd.DataFrame()
    return frames[dataset_index]
