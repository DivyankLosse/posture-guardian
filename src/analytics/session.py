"""
Session analytics module.
Tracks running statistics for a session, segments, and persists them to local JSON / JSONL files.

Anti-flicker segment rule:
A state transition for a check (between 'good', 'drifting', and 'unavailable') is only
committed once the new state persists continuously for at least `min_segment_seconds`
(default 1.0 s). Brief blips shorter than `min_segment_seconds` are absorbed into the
current segment. Neighbouring segments for the same check and state are merged.
"""

import os
import json
import logging
import uuid
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Dict, Any, Optional, List
from src.scoring.rules import DeviationScore
from src.events.emitter import PostureAlertEvent
from common.paths import poise_data_path

log = logging.getLogger(__name__)

HISTORY_SCHEMA_VERSION = 1


@dataclass
class SessionHistoryRecord:
    session_id: str
    schema_version: int
    start: Optional[float]
    end: Optional[float]
    tracked_seconds: float
    untracked_seconds: float
    checks: Dict[str, Dict[str, Any]]
    reminders: int
    segments: List[Dict[str, Any]]


def default_history_path() -> Path:
    return poise_data_path("session_history.jsonl")


def append_session_record(record: SessionHistoryRecord, path: Optional[Path] = None) -> None:
    """Append one session history record as JSONL. Never raises."""
    target = Path(path) if path is not None else default_history_path()
    try:
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open("a", encoding="utf-8") as f:
            json.dump(asdict(record), f)
            f.write("\n")
    except Exception as e:
        log.warning(f"Failed to append session history record: {e}")


def read_session_records(
    path: Optional[Path] = None,
    start_ts: Optional[float] = None,
    end_ts: Optional[float] = None,
) -> List[SessionHistoryRecord]:
    """Read session history records, optionally filtered by [start_ts, end_ts].
    Skips damaged or truncated lines with a warning and never crashes."""
    target = Path(path) if path is not None else default_history_path()
    if not target.exists():
        return []
    records: List[SessionHistoryRecord] = []
    valid_keys = SessionHistoryRecord.__dataclass_fields__.keys()
    try:
        with target.open("r", encoding="utf-8") as f:
            for line_no, line in enumerate(f, 1):
                line = line.strip()
                if not line:
                    continue
                try:
                    data = json.loads(line)
                    if not isinstance(data, dict):
                        raise ValueError("Record is not a JSON object")
                    filtered = {k: v for k, v in data.items() if k in valid_keys}
                    rec = SessionHistoryRecord(**filtered)
                    if start_ts is not None and (rec.start is None or rec.start < start_ts):
                        continue
                    if end_ts is not None and (rec.start is None or rec.start > end_ts):
                        continue
                    records.append(rec)
                except Exception as e:
                    log.warning(f"Skipping malformed session history at line {line_no}: {e}")
    except Exception as e:
        log.warning(f"Failed to read session history: {e}")
    return records


def delete_session_history(path: Optional[Path] = None) -> bool:
    """Delete the session history file if it exists. Never raises."""
    target = Path(path) if path is not None else default_history_path()
    try:
        if target.exists():
            target.unlink()
            return True
        return False
    except Exception as e:
        log.warning(f"Failed to delete session history: {e}")
        return False


class _SegmentTracker:
    """Tracks anti-flicker segments for a single check."""

    def __init__(self, check: str, min_segment_seconds: float = 1.0):
        self.check = check
        self.min_segment_seconds = min_segment_seconds
        self.segments: List[Dict[str, Any]] = []
        self._current: Optional[Dict[str, Any]] = None
        self._pending_state: Optional[str] = None
        self._pending_since: Optional[float] = None

    def update(self, state: str, timestamp: float) -> None:
        if self._current is None:
            self._current = {
                "check": self.check,
                "state": state,
                "start": timestamp,
                "end": timestamp,
            }
            return

        if state == self._current["state"]:
            self._pending_state = None
            self._pending_since = None
            if timestamp > self._current["end"]:
                self._current["end"] = timestamp
            return

        if self._pending_state != state:
            self._pending_state = state
            self._pending_since = timestamp
            return

        # Same pending state persisted
        if timestamp - self._pending_since >= self.min_segment_seconds:
            split_t = self._pending_since
            self._current["end"] = split_t
            self._append_merged(self._current)
            self._current = {
                "check": self.check,
                "state": state,
                "start": split_t,
                "end": timestamp,
            }
            self._pending_state = None
            self._pending_since = None

    def _append_merged(self, seg: Dict[str, Any]) -> None:
        if seg["end"] < seg["start"]:
            return
        if self.segments and self.segments[-1]["state"] == seg["state"]:
            self.segments[-1]["end"] = max(self.segments[-1]["end"], seg["end"])
        else:
            self.segments.append(dict(seg))

    def finalize(self, end_timestamp: Optional[float] = None) -> List[Dict[str, Any]]:
        result = [dict(s) for s in self.segments]
        if self._current is not None:
            last = dict(self._current)
            if end_timestamp is not None and end_timestamp > last["end"]:
                last["end"] = end_timestamp
            if result and result[-1]["state"] == last["state"]:
                result[-1]["end"] = max(result[-1]["end"], last["end"])
            else:
                result.append(last)
        return result


class SessionRecorder:
    def __init__(
        self,
        output_path: str,
        history_path: Optional[str] = None,
        min_segment_seconds: float = 1.0,
        grace_period_s: float = 2.0,
    ):
        self.output_path = output_path
        self.history_path = history_path
        self.min_segment_seconds = min_segment_seconds
        self.grace_period_s = grace_period_s
        self.session_id = uuid.uuid4().hex
        self._session_start: Optional[float] = None
        self._last_update_time: Optional[float] = None
        self._last_seen_time: Optional[float] = None
        self._tracked_seconds: float = 0.0
        self._untracked_seconds: float = 0.0
        self._untracked_since: Optional[float] = None
        self._active_alert_start: Dict[str, float] = {}
        self._active_alert_grace_deadline: Dict[str, float] = {}
        self._segment_trackers: Dict[str, _SegmentTracker] = {}
        self._history_saved: bool = False

        # Structure: { "trunk_lean": {"flagged_seconds": 0.0, "good_seconds": 0.0, "alert_count": 0, "longest_alert_duration": 0.0} }
        self._deviations: Dict[str, Dict[str, Any]] = {}

    def _ensure_deviation(self, dev_type: str) -> None:
        if dev_type not in self._deviations:
            self._deviations[dev_type] = {
                "flagged_seconds": 0.0,
                "good_seconds": 0.0,
                "alert_count": 0,
                "longest_alert_duration": 0.0,
            }
        if dev_type not in self._segment_trackers:
            self._segment_trackers[dev_type] = _SegmentTracker(
                dev_type, min_segment_seconds=self.min_segment_seconds
            )

    def handle_tracking_lost(self, timestamp: float) -> None:
        """Marks the start of an untracked gap (tracking lost or paused)."""
        if self._session_start is None:
            self._session_start = timestamp
        self._last_seen_time = max(self._last_seen_time or timestamp, timestamp)
        if self._untracked_since is None:
            self._untracked_since = timestamp
        for tracker in self._segment_trackers.values():
            tracker.update("unavailable", timestamp)

    def pause(self, timestamp: float) -> None:
        """Alias for handle_tracking_lost when engine is paused."""
        self.handle_tracking_lost(timestamp)

    def resume_tracking(self, timestamp: float) -> None:
        """Closes an untracked gap and records its duration as untracked_seconds."""
        self._last_seen_time = max(self._last_seen_time or timestamp, timestamp)
        if self._untracked_since is not None:
            gap = max(0.0, timestamp - self._untracked_since)
            self._untracked_seconds += gap
            for dev_type in list(self._active_alert_start):
                self._active_alert_start[dev_type] += gap
            for dev_type in list(self._active_alert_grace_deadline):
                self._active_alert_grace_deadline[dev_type] += gap
            for tracker in self._segment_trackers.values():
                tracker.update("unavailable", timestamp)
            self._untracked_since = None
            self._last_update_time = timestamp

    def resume(self, timestamp: float) -> None:
        """Alias for resume_tracking when engine resumes from pause."""
        self.resume_tracking(timestamp)

    def update(self, scores: dict[str, DeviationScore], timestamp: float) -> None:
        """
        Called once per frame (same cadence as DecisionEngine.update()).
        For EACH deviation_type present in `scores`, accumulate time spent
        flagged (is_flagged=True) vs not flagged (is_flagged=False).
        """
        if self._untracked_since is not None:
            self.resume_tracking(timestamp)

        for dev_type in scores:
            self._ensure_deviation(dev_type)

        self._last_seen_time = max(self._last_seen_time or timestamp, timestamp)

        if self._session_start is None:
            self._session_start = timestamp
            self._last_update_time = timestamp
            for dev_type, score in scores.items():
                state = "drifting" if score.is_flagged else "good"
                self._segment_trackers[dev_type].update(state, timestamp)
            return

        delta = timestamp - self._last_update_time

        # Guard against negative or zero delta (out-of-order calls, or duplicate timestamps)
        if delta <= 0:
            self._last_update_time = timestamp
            return

        self._tracked_seconds += delta

        for dev_type, score in scores.items():
            if score.is_flagged:
                self._deviations[dev_type]["flagged_seconds"] += delta
                self._segment_trackers[dev_type].update("drifting", timestamp)
            else:
                self._deviations[dev_type]["good_seconds"] += delta
                self._segment_trackers[dev_type].update("good", timestamp)

            if dev_type in self._active_alert_start:
                if score.is_flagged:
                    duration = max(0.0, timestamp - self._active_alert_start[dev_type])
                    if duration > self._deviations[dev_type]["longest_alert_duration"]:
                        self._deviations[dev_type]["longest_alert_duration"] = duration
                    self._active_alert_grace_deadline.pop(dev_type, None)
                else:
                    if self.grace_period_s <= 0:
                        del self._active_alert_start[dev_type]
                        self._active_alert_grace_deadline.pop(dev_type, None)
                    elif dev_type not in self._active_alert_grace_deadline:
                        self._active_alert_grace_deadline[dev_type] = timestamp + self.grace_period_s
                    elif timestamp >= self._active_alert_grace_deadline[dev_type]:
                        del self._active_alert_start[dev_type]
                        del self._active_alert_grace_deadline[dev_type]

        # Any previously seen check missing from this frame (e.g. trunk_lean when hips disappear)
        for dev_type, tracker in self._segment_trackers.items():
            if dev_type not in scores:
                tracker.update("unavailable", timestamp)

        self._last_update_time = timestamp

    def record_event(self, event: PostureAlertEvent) -> None:
        """
        Called whenever DecisionEngine fires an alert.
        Increments alert_count and tracks longest_alert_duration.
        """
        self._ensure_deviation(event.deviation_type)
        stats = self._deviations[event.deviation_type]
        stats["alert_count"] += 1
        if event.duration_seconds > stats["longest_alert_duration"]:
            stats["longest_alert_duration"] = event.duration_seconds
        self._active_alert_start[event.deviation_type] = event.timestamp - event.duration_seconds
        self._active_alert_grace_deadline.pop(event.deviation_type, None)

    def get_segments(self, end_timestamp: Optional[float] = None) -> List[Dict[str, Any]]:
        """Return merged, anti-flicker segments across all checks."""
        end_t = end_timestamp if end_timestamp is not None else self._last_seen_time
        segments: List[Dict[str, Any]] = []
        for dev_type in sorted(self._segment_trackers):
            segments.extend(self._segment_trackers[dev_type].finalize(end_t))
        return segments

    def get_summary(self, end_timestamp: Optional[float] = None) -> dict:
        """
        Returns the current stats as a plain dict (preserves legacy session_stats.json keys).
        """
        end_t = end_timestamp if end_timestamp is not None else (self._last_seen_time or self._last_update_time)
        untracked = self._untracked_seconds
        if self._untracked_since is not None and end_t is not None and end_t > self._untracked_since:
            untracked += end_t - self._untracked_since

        return {
            "session_id": self.session_id,
            "schema_version": HISTORY_SCHEMA_VERSION,
            "session_start": self._session_start,
            "session_end": end_t,
            "tracked_seconds": self._tracked_seconds,
            "untracked_seconds": untracked,
            "deviations": self._deviations,
            "segments": self.get_segments(end_t),
        }

    def to_history_record(self, end_timestamp: Optional[float] = None) -> SessionHistoryRecord:
        summary = self.get_summary(end_timestamp=end_timestamp)
        reminders = sum(
            int(d.get("alert_count", 0)) for d in self._deviations.values()
        )
        return SessionHistoryRecord(
            session_id=self.session_id,
            schema_version=HISTORY_SCHEMA_VERSION,
            start=summary["session_start"],
            end=summary["session_end"],
            tracked_seconds=summary["tracked_seconds"],
            untracked_seconds=summary["untracked_seconds"],
            checks=summary["deviations"],
            reminders=reminders,
            segments=summary["segments"],
        )

    def save(self, end_timestamp: Optional[float] = None) -> None:
        """
        Writes get_summary() as JSON to self.output_path (for the current interface)
        and appends a SessionHistoryRecord to self.history_path if configured.
        """
        if end_timestamp is not None and self._untracked_since is not None:
            self.resume_tracking(end_timestamp)
        summary = self.get_summary(end_timestamp=end_timestamp)
        try:
            parent_dir = os.path.dirname(os.path.abspath(self.output_path))
            if parent_dir:
                os.makedirs(parent_dir, exist_ok=True)

            with open(self.output_path, "w", encoding="utf-8") as f:
                json.dump(summary, f, indent=2)
        except Exception as e:
            log.error(f"Failed to save session analytics to {self.output_path}: {e}")

        if self.history_path is not None and not self._history_saved:
            append_session_record(
                self.to_history_record(end_timestamp=end_timestamp),
                path=Path(self.history_path),
            )
            self._history_saved = True
