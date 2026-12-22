"""
Decision engine module.
Tracks deviations over time, applying timers and grace periods to determine when to alert.
"""

from typing import Dict, List, Optional
from dataclasses import dataclass
from src.scoring.rules import DeviationScore
from src.events.emitter import PostureAlertEvent

@dataclass
class DeviationState:
    """Internal state for a single deviation type. Not part of the public API."""
    status: str = "NEUTRAL"  # "NEUTRAL" | "TIMING" | "GRACE" | "ALERTED"
    start_time: Optional[float] = None
    grace_deadline: Optional[float] = None
    already_alerted: bool = False

class DecisionEngine:
    def __init__(self, alert_duration_s: float, grace_period_s: float):
        self.alert_duration_s = alert_duration_s
        self.grace_period_s = grace_period_s
        self.states: Dict[str, DeviationState] = {}
        self.paused_at: Optional[float] = None
        
    def update(self, scores: dict[str, DeviationScore], timestamp: float) -> list[PostureAlertEvent]:
        """
        Called once per frame with the latest scores. Runs the state 
        machine for EACH deviation_type present in `scores` independently. 
        Returns a list of newly-fired events this call (usually empty).
        """
        events = []
        for dev_type, score in scores.items():
            if dev_type not in self.states:
                self.states[dev_type] = DeviationState()
                
            state = self.states[dev_type]
            
            if state.status == "NEUTRAL":
                if score.is_flagged:
                    state.status = "TIMING"
                    state.start_time = timestamp
                    
            elif state.status == "TIMING":
                if score.is_flagged:
                    duration = timestamp - state.start_time
                    if duration >= self.alert_duration_s and not state.already_alerted:
                        state.status = "ALERTED"
                        state.already_alerted = True
                        events.append(PostureAlertEvent(
                            deviation_type=dev_type,
                            severity=score.severity,
                            duration_seconds=duration,
                            timestamp=timestamp,
                            message=""
                        ))
                else:
                    state.status = "GRACE"
                    state.grace_deadline = timestamp + self.grace_period_s
                    
            elif state.status == "GRACE":
                if score.is_flagged:
                    state.status = "TIMING"
                    state.grace_deadline = None
                else:
                    if timestamp >= state.grace_deadline:
                        state.status = "NEUTRAL"
                        state.start_time = None
                        state.grace_deadline = None
                        state.already_alerted = False
                        
            elif state.status == "ALERTED":
                if not score.is_flagged:
                    state.status = "GRACE"
                    state.grace_deadline = timestamp + self.grace_period_s
                    
        return events

    def handle_tracking_lost(self, timestamp: float) -> None:
        """
        Freezes all timers when tracking is lost.
        """
        if self.paused_at is None:
            self.paused_at = timestamp

    def resume_tracking(self, timestamp: float) -> None:
        """
        Resumes timers, shifting start times and deadlines forward by the gap duration.
        """
        if self.paused_at is not None:
            gap = timestamp - self.paused_at
            for state in self.states.values():
                if state.start_time is not None:
                    state.start_time += gap
                if state.grace_deadline is not None:
                    state.grace_deadline += gap
            self.paused_at = None

    def reset(self) -> None:
        """Resets all deviation timers so sustained drift must restart from zero."""
        self.states.clear()
        self.paused_at = None

    def get_state(self, deviation_type: str) -> str:
        """
        Returns current status string for a given deviation type — 
        useful for tests and for session analytics later.
        """
        return self.states.get(deviation_type, DeviationState()).status
