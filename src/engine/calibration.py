"""
Calibration module.
Captures a short baseline window at session start to establish the user's neutral posture.
"""

import math
from typing import Optional, List, Dict

class CalibrationManager:
    def __init__(self, window_seconds: float = 4.0, min_samples: int = 20):
        self.window_seconds = window_seconds
        self.min_samples = min_samples
        self.samples: List[Dict[str, float]] = []
        self.start_time: Optional[float] = None
        self.last_time: Optional[float] = None
        
    def add_sample(self, pts: Optional[dict], timestamp: float) -> None:
        """
        Call once per frame during the calibration window, passing the 
        output of PoseExtractor.extract() and the current timestamp.
        """
        if self.start_time is None:
            self.start_time = timestamp
            
        self.last_time = timestamp
        
        if pts is None:
            return
            
        try:
            # Epsilon guard against division by zero
            eps = 1e-6
            
            left_shoulder = pts["left_shoulder"]
            right_shoulder = pts["right_shoulder"]
            mid_shoulder = pts["mid_shoulder"]
            mid_ear = pts["mid_ear"]
            nose = pts["nose"]
            
            # Euclidean distance for shoulder width
            dx = left_shoulder[0] - right_shoulder[0]
            dy = left_shoulder[1] - right_shoulder[1]
            shoulder_width = math.sqrt(dx * dx + dy * dy)
            
            if shoulder_width < eps:
                return  # Skip degenerate frame
                
            # These formulas MUST stay in sync with src/scoring/rules.py 
            # (they are duplicated here to keep this module self-contained 
            # and to avoid changing the live checks API).
            forward_head_offset_pct = (abs(mid_ear[0] - mid_shoulder[0]) / shoulder_width) * 100.0
            slouch_distance_pct = (abs(mid_shoulder[1] - nose[1]) / shoulder_width) * 100.0
            
            self.samples.append({
                "forward_head_offset_pct": forward_head_offset_pct,
                "slouch_distance_pct": slouch_distance_pct
            })
        except KeyError:
            # Missing required landmarks
            pass

    def _elapsed_time(self) -> float:
        """Helper to get time elapsed since the first sample."""
        if self.start_time is None or self.last_time is None:
            return 0.0
        return self.last_time - self.start_time
        
    def is_complete(self) -> bool:
        """
        Returns True only when BOTH:
        - at least window_seconds have elapsed since the first sample was added, AND
        - at least min_samples valid (non-None) samples were collected
        """
        if self.start_time is None:
            return False
        return self._elapsed_time() >= self.window_seconds and len(self.samples) >= self.min_samples
        
    def failed(self) -> bool:
        """
        Returns True if window_seconds have elapsed but min_samples was NOT reached.
        """
        if self.start_time is None:
            return False
        return self._elapsed_time() >= self.window_seconds and len(self.samples) < self.min_samples

    def get_baseline(self) -> Optional[dict]:
        """
        Returns the averaged baseline dict. Returns None if calibration is not complete.
        """
        if not self.is_complete():
            return None
            
        total_fh = sum(s["forward_head_offset_pct"] for s in self.samples)
        total_slouch = sum(s["slouch_distance_pct"] for s in self.samples)
        count = len(self.samples)
        
        return {
            "forward_head_offset_pct": total_fh / count,
            "slouch_distance_pct": total_slouch / count
        }
        
    def reset(self) -> None:
        """
        Clears all collected samples and timing state, ready to start a fresh calibration window.
        """
        self.samples.clear()
        self.start_time = None
        self.last_time = None
