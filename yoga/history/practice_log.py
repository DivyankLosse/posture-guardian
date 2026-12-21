import json
import logging
import uuid
from dataclasses import dataclass, asdict
from pathlib import Path
from datetime import datetime, timezone, timedelta
from typing import Optional

from common.paths import align_data_path

log = logging.getLogger(__name__)

@dataclass
class PracticeRecord:
    timestamp: str          # ISO 8601, UTC, e.g. "2026-08-18T14:03:11+00:00"
    pose_id: str
    display_name: str
    held_seconds: float     # time actually held in correct form
    target_seconds: float
    completed: bool
    session_id: Optional[str] = None
    started_at: Optional[str] = None
    ended_at: Optional[str] = None
    mode: str = "camera"

    def __post_init__(self) -> None:
        if self.mode is None:
            self.mode = "camera"
        if self.mode not in ("camera", "timer"):
            raise ValueError(f"Invalid practice mode: {self.mode!r}")
        if self.mode == "timer" and (self.held_seconds > 0 or self.completed):
            raise ValueError("Timer sessions cannot claim correct form (held_seconds must be 0 and completed False)")


def new_session_id() -> str:
    """Generate a unique identifier for a guided yoga practice session."""
    return uuid.uuid4().hex

def default_log_path() -> Path:
    return align_data_path("practice_log.jsonl")

def append_record(record: PracticeRecord, path: Optional[Path] = None) -> None:
    """Append one line. Creates the file if absent. Must never raise --
    log a warning and return on any IO error. Losing a history entry is
    acceptable; crashing a practice session is not."""
    if path is None:
        path = default_log_path()
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("a", encoding="utf-8") as f:
            json.dump(asdict(record), f)
            f.write("\n")
    except Exception as e:
        log.warning(f"Failed to append practice record: {e}")

def read_records(path: Optional[Path] = None) -> list[PracticeRecord]:
    """Return every valid record, oldest first. A missing file returns [].
    A malformed or truncated line is SKIPPED with a logged warning, not
    raised -- a partially written final line must never make the whole
    history unreadable. Unknown extra keys in a line are ignored so older
    logs stay loadable after the schema grows."""
    if path is None:
        path = default_log_path()
    if not path.exists():
        return []
    records = []
    try:
        with path.open("r", encoding="utf-8") as f:
            for line_no, line in enumerate(f, 1):
                line = line.strip()
                if not line:
                    continue
                try:
                    data = json.loads(line)
                    valid_keys = PracticeRecord.__dataclass_fields__.keys()
                    filtered_data = {k: v for k, v in data.items() if k in valid_keys}
                    records.append(PracticeRecord(**filtered_data))
                except Exception as e:
                    log.warning(f"Skipping malformed practice record at line {line_no}: {e}")
    except Exception as e:
        log.warning(f"Failed to read practice records: {e}")
    return records

@dataclass
class PracticeSummary:
    session_count: int
    total_held_seconds: float
    completed_count: int
    days_practised: int              # distinct calendar dates
    per_pose: dict                   # pose_id -> {"count": int,
                                     #             "best_held_seconds": float,
                                     #             "display_name": str}

def summarize(records: list[PracticeRecord], now: datetime, days: int = 7) -> PracticeSummary:
    """Summarise records within the last `days` days of `now`.
    `now` is passed in, never read from the clock, so this is
    deterministic and testable -- same contract as HoldTimer.
    Records with an unparseable timestamp are ignored rather than
    crashing the summary."""
    cutoff = now - timedelta(days=days)
    session_count = 0
    total_held_seconds = 0.0
    completed_count = 0
    practised_dates = set()
    per_pose = {}

    for record in records:
        try:
            dt = datetime.fromisoformat(record.timestamp)
        except Exception:
            continue
            
        if cutoff <= dt <= now:
            session_count += 1
            if record.mode != "timer":
                total_held_seconds += record.held_seconds
                if record.completed:
                    completed_count += 1
            
            practised_dates.add(dt.date())

            if record.pose_id not in per_pose:
                per_pose[record.pose_id] = {
                    "count": 0,
                    "best_held_seconds": 0.0,
                    "display_name": record.display_name
                }
            
            p = per_pose[record.pose_id]
            p["count"] += 1
            if record.mode != "timer" and record.held_seconds > p["best_held_seconds"]:
                p["best_held_seconds"] = record.held_seconds
                
    return PracticeSummary(
        session_count=session_count,
        total_held_seconds=total_held_seconds,
        completed_count=completed_count,
        days_practised=len(practised_dates),
        per_pose=per_pose
    )

def format_total_duration(seconds: float) -> str:
    """Human total, not a stopwatch. Rules:
       < 60      -> "45s"
       < 3600    -> "12m"   (whole minutes, floored)
       otherwise -> "1h 12m" (omit the minutes when they are 0: "2h")
       negative or zero -> "0s"
    """
    if seconds <= 0:
        return "0s"
    s = int(seconds)
    if s < 60:
        return f"{s}s"
    if s < 3600:
        return f"{s // 60}m"
    h = s // 3600
    m = (s % 3600) // 60
    if m == 0:
        return f"{h}h"
    return f"{h}h {m}m"

def format_relative_date(timestamp: str, now: datetime) -> str:
    """Calendar-day difference, not elapsed hours -- something at 11pm
    yesterday is "Yesterday" even if it was 2 hours ago.
       same date       -> "Today"
       1 day           -> "Yesterday"
       2..6 days       -> "3 days ago"
       7..13 days      -> "Last week"
       otherwise       -> "12 Aug" (day and abbreviated month)
    An unparseable timestamp returns "" rather than raising."""
    try:
        dt = datetime.fromisoformat(timestamp)
    except Exception:
        return ""
        
    diff = (now.date() - dt.date()).days
    if diff == 0:
        return "Today"
    if diff == 1:
        return "Yesterday"
    if 2 <= diff <= 6:
        return f"{diff} days ago"
    if 7 <= diff <= 13:
        return "Last week"
    return f"{dt.day} {dt.strftime('%b')}"

def recent_records(records: list[PracticeRecord], limit: int = 10) -> list[PracticeRecord]:
    """Newest first, capped at limit. Records with an unparseable
    timestamp are dropped. Does not mutate the input list."""
    valid = []
    for r in records:
        try:
            dt = datetime.fromisoformat(r.timestamp)
            valid.append((dt, r))
        except Exception:
            continue
    valid.sort(key=lambda x: x[0], reverse=True)
    return [r for _, r in valid][:limit]
