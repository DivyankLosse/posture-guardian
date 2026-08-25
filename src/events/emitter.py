"""
Event Emitter module.
Handles dispatching posture alert events to registered callbacks.
"""

import logging
from dataclasses import dataclass
from typing import Callable, List

@dataclass
class PostureAlertEvent:
    deviation_type: str
    severity: float
    duration_seconds: float
    timestamp: float
    message: str

MESSAGES = {
    "lateral_head_tilt": "Your head is tilting to one side — try leveling it.",
    "shoulder_tilt": "Your shoulders are uneven — try relaxing and centering them.",
    "trunk_lean": "You're leaning to one side — try sitting centered.",
    "forward_head": "Your head is pushing forward — try aligning your ears over your shoulders.",
    "slouch": "You're slouching down — try sitting up a bit taller.",
}
DEFAULT_MESSAGE = "Your posture has drifted — take a moment to adjust."

class EventEmitter:
    def __init__(self):
        self._callbacks: List[Callable[[PostureAlertEvent], None]] = []
        
    def register_callback(self, callback: Callable[[PostureAlertEvent], None]) -> None:
        """Registers a function to be called whenever an event is emitted."""
        if callback not in self._callbacks:
            self._callbacks.append(callback)
            
    def unregister_callback(self, callback: Callable[[PostureAlertEvent], None]) -> None:
        """Removes a previously registered callback. No-op if not registered."""
        if callback in self._callbacks:
            self._callbacks.remove(callback)
            
    def emit(self, event: PostureAlertEvent) -> None:
        """
        Calls all registered callbacks synchronously.
        Auto-fills message text if empty.
        """
        if not event.message:
            event.message = MESSAGES.get(event.deviation_type, DEFAULT_MESSAGE)
            
        for callback in self._callbacks:
            try:
                callback(event)
            except Exception as e:
                logging.error(f"Callback {callback} raised an exception: {e}")
