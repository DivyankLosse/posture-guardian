"""Reading the desk session summary for the Poise landing window.

session_stats.json is written by src/analytics/session.py and looks like:

    {"session_start": 1700000000.0, "session_end": 1700000600.0,
     "deviations": {"slouch": {"flagged_seconds": 12.5, "good_seconds": 587.5,
                               "alert_count": 2, "longest_alert_duration": 8.0}}}

summarize_session() is pure: it takes the parsed dict and never touches the
clock or the filesystem, so it can be tested against fixed input. Only
load_session_summary() does I/O, and it never raises -- a corrupt stats file
must not stop the app opening.
"""

from dataclasses import dataclass
from pathlib import Path
from typing import Optional
import json
import os


@dataclass(frozen=True)
class PoiseSummary:
    monitored_seconds: float
    alert_count: int
    good_ratio: float          # 0.0-1.0; 0.0 when nothing was measured
    has_data: bool


EMPTY = PoiseSummary(0.0, 0, 0.0, False)


def _number(value, default=0.0) -> float:
    """bool is a subclass of int, so it is rejected explicitly -- a JSON
    `true` must not be read as the number 1."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return default
    return float(value)


def summarize_session(data) -> PoiseSummary:
    if not isinstance(data, dict):
        return EMPTY

    deviations = data.get("deviations")
    if not isinstance(deviations, dict) or not deviations:
        return EMPTY

    good = flagged = 0.0
    alerts = 0
    for entry in deviations.values():
        if not isinstance(entry, dict):
            continue
        good += _number(entry.get("good_seconds"))
        flagged += _number(entry.get("flagged_seconds"))
        count = entry.get("alert_count")
        if isinstance(count, int) and not isinstance(count, bool) and count > 0:
            alerts += count

    measured = good + flagged
    if measured <= 0:
        return EMPTY

    # Each deviation type is measured over the same wall-clock span, so the
    # per-type seconds are parallel measurements of one session rather than
    # additive. Dividing by the number of types recovers the real duration.
    monitored = measured / max(1, len(deviations))
    return PoiseSummary(
        monitored_seconds=monitored,
        alert_count=alerts,
        good_ratio=good / measured,
        has_data=True,
    )


def load_session_summary(path: Optional[Path] = None) -> PoiseSummary:
    """Never raises. A missing or corrupt file reads as "no data yet",
    which is also what a first run looks like."""
    if path is None:
        from common.paths import poise_data_path
        path = poise_data_path("session_stats.json")
    try:
        if not os.path.exists(path):
            return EMPTY
        with open(path, "r", encoding="utf-8") as handle:
            return summarize_session(json.load(handle))
    except Exception:
        return EMPTY


def format_duration(seconds: float) -> str:
    """Short and human: '42s', '7 min', '1h 20m'."""
    seconds = max(0.0, _number(seconds))
    if seconds < 60:
        return f"{int(seconds)}s"
    minutes = int(seconds // 60)
    if minutes < 60:
        return f"{minutes} min"
    hours, remainder = divmod(minutes, 60)
    return f"{hours}h {remainder:02d}m"


def format_ratio(ratio: float) -> str:
    return f"{int(round(max(0.0, min(1.0, _number(ratio))) * 100))}%"


__all__ = [
    "EMPTY", "PoiseSummary", "format_duration", "format_ratio",
    "load_session_summary", "summarize_session",
]
