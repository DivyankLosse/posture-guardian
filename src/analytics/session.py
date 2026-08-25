"""
Session analytics module.
Tracks running statistics for a session and persists them to a local JSON file.
"""

import os
import json
import logging
from typing import Dict, Any, Optional
from src.scoring.rules import DeviationScore
from src.events.emitter import PostureAlertEvent

class SessionRecorder:
    def __init__(self, output_path: str):
        self.output_path = output_path
        self._session_start: Optional[float] = None
        self._last_update_time: Optional[float] = None
        
        # Structure: { "trunk_lean": {"flagged_seconds": 0.0, "good_seconds": 0.0, "alert_count": 0, "longest_alert_duration": 0.0} }
        self._deviations: Dict[str, Dict[str, Any]] = {}

    def _ensure_deviation(self, dev_type: str) -> None:
        if dev_type not in self._deviations:
            self._deviations[dev_type] = {
                "flagged_seconds": 0.0,
                "good_seconds": 0.0,
                "alert_count": 0,
                "longest_alert_duration": 0.0
            }

    def update(self, scores: dict[str, DeviationScore], timestamp: float) -> None:
        """
        Called once per frame (same cadence as DecisionEngine.update()).
        For EACH deviation_type present in `scores`, accumulate time spent 
        flagged (is_flagged=True) vs not flagged (is_flagged=False).
        """
        # Ensure all incoming deviation types are tracked
        for dev_type in scores:
            self._ensure_deviation(dev_type)
            
        if self._session_start is None:
            self._session_start = timestamp
            self._last_update_time = timestamp
            return
            
        delta = timestamp - self._last_update_time
        
        # Guard against negative or zero delta (out-of-order calls, or duplicate timestamps)
        if delta <= 0:
            self._last_update_time = timestamp
            return
            
        for dev_type, score in scores.items():
            if score.is_flagged:
                self._deviations[dev_type]["flagged_seconds"] += delta
            else:
                self._deviations[dev_type]["good_seconds"] += delta
                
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

    def get_summary(self) -> dict:
        """
        Returns the current stats as a plain dict.
        """
        return {
            "session_start": self._session_start,
            "session_end": self._last_update_time,
            "deviations": self._deviations
        }
        
    def save(self) -> None:
        """
        Writes get_summary() as JSON to self.output_path.
        """
        summary = self.get_summary()
        try:
            # Create parent directories if they don't exist
            parent_dir = os.path.dirname(os.path.abspath(self.output_path))
            if parent_dir:
                os.makedirs(parent_dir, exist_ok=True)
                
            with open(self.output_path, 'w', encoding='utf-8') as f:
                json.dump(summary, f, indent=2)
        except Exception as e:
            # Log the error but do NOT crash
            logging.error(f"Failed to save session analytics to {self.output_path}: {e}")
