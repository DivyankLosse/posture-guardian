from typing import Optional
from yoga.scoring import geometry

def mirror_landmark_name(name: str) -> str:
    if name.startswith("left_"):
        return "right_" + name[len("left_"):]
    if name.startswith("right_"):
        return "left_" + name[len("right_"):]
    return name

def _lower_ankle_rule(landmarks: dict) -> tuple[Optional[str], float]:
    """The standing leg is the one whose ankle sits LOWER in frame.
    Image y increases downward, so the standing ankle has the LARGER y.
    Returns (side, margin) where side is "left"/"right"/None and margin
    is the absolute y difference, normalized by torso length.
    Returns (None, 0.0) if either ankle or the torso reference is
    missing."""
    required = ["left_ankle", "right_ankle", "mid_shoulder", "mid_hip"]
    if not all(k in landmarks for k in required):
        return None, 0.0
        
    torso = geometry.torso_length(landmarks["mid_shoulder"], landmarks["mid_hip"])
    if torso <= 1e-6:
        return None, 0.0
        
    left_y = landmarks["left_ankle"][1]
    right_y = landmarks["right_ankle"][1]
    
    margin = abs(left_y - right_y) / torso
    side = "left" if left_y > right_y else "right"
    return side, margin

SIDE_RULE_DEFAULT_MARGIN = {
    "lower_ankle": 0.12,
    "bent_knee": 0.08,     # ~14 degrees of difference between knees
    "lower_wrist": 0.20,
}

def _bent_knee_rule(landmarks: dict) -> tuple[Optional[str], float]:
    """The FRONT leg is the one whose knee is more bent, i.e. the
    smaller knee angle. Used by lunging poses like Warrior II.
    Needs left/right hip, knee and ankle; returns (None, 0.0) if any
    are missing."""
    required = ["left_hip", "left_knee", "left_ankle", "right_hip", "right_knee", "right_ankle"]
    if not all(k in landmarks for k in required):
        return None, 0.0
        
    angle_left = geometry.angle_at_vertex(landmarks["left_hip"], landmarks["left_knee"], landmarks["left_ankle"])
    angle_right = geometry.angle_at_vertex(landmarks["right_hip"], landmarks["right_knee"], landmarks["right_ankle"])
    side = "left" if angle_left < angle_right else "right"
    margin = abs(angle_left - angle_right) / 180.0
    return side, margin

def _lower_wrist_rule(landmarks: dict) -> tuple[Optional[str], float]:
    """The FRONT side is the one whose wrist is LOWER in frame. Image y
    increases downward, so the lower wrist has the LARGER y. Used by
    laterally-tilted poses like Triangle.
    Needs left_wrist, right_wrist, mid_shoulder, mid_hip; returns
    (None, 0.0) if any are missing, or if torso_length is near zero."""
    required = ["left_wrist", "right_wrist", "mid_shoulder", "mid_hip"]
    if not all(k in landmarks for k in required):
        return None, 0.0
        
    torso = geometry.torso_length(landmarks["mid_shoulder"], landmarks["mid_hip"])
    if torso <= 1e-6:
        return None, 0.0
        
    left_y = landmarks["left_wrist"][1]
    right_y = landmarks["right_wrist"][1]
    side = "left" if left_y > right_y else "right"
    margin = abs(left_y - right_y) / torso
    return side, margin

SIDE_RULE_HANDLERS = {
    "lower_ankle": _lower_ankle_rule,
    "bent_knee": _bent_knee_rule,
    "lower_wrist": _lower_wrist_rule,
}

class StickySideResolver:
    """Holds a decided side until the opposite side wins by a clear
    margin for a sustained number of frames. Without this the detected
    side flips during transitions and the feedback becomes unreadable."""

    def __init__(self, rule_name: str, min_margin: Optional[float] = None,
                 switch_frames: int = 8):
        if rule_name not in SIDE_RULE_HANDLERS:
            raise ValueError(f"Unknown side rule: {rule_name}")
        self.rule = SIDE_RULE_HANDLERS[rule_name]
        if min_margin is not None:
            self.min_margin = min_margin
        else:
            self.min_margin = SIDE_RULE_DEFAULT_MARGIN.get(rule_name, 0.12)
        self.switch_frames = switch_frames
        
        self._held_side = None
        self._pending_side = None
        self._pending_count = 0

    def resolve(self, landmarks: dict) -> Optional[str]:
        side, margin = self.rule(landmarks)
        
        if side is None or margin < self.min_margin:
            self._pending_count = 0
            self._pending_side = None
            return self._held_side
            
        if side == self._held_side:
            self._pending_count = 0
            self._pending_side = None
            return self._held_side
            
        if self._held_side is None:
            self._held_side = side
            self._pending_count = 0
            self._pending_side = None
            return self._held_side
            
        if side != self._pending_side:
            self._pending_side = side
            self._pending_count = 1
        else:
            self._pending_count += 1
            
        if self._pending_count >= self.switch_frames:
            self._held_side = side
            self._pending_count = 0
            self._pending_side = None
            
        return self._held_side

    def reset(self) -> None:
        self._held_side = None
        self._pending_side = None
        self._pending_count = 0

    @property
    def current_side(self) -> Optional[str]:
        return self._held_side
