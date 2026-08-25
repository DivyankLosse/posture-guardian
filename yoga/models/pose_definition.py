from dataclasses import dataclass
from typing import Optional

@dataclass
class PoseCheck:
    name: str
    check_type: str  # "angle" | "angle_horizontal" | "relative_height"
    points: list[str]
    target_degrees: Optional[float] = None
    tolerance_degrees: Optional[float] = None
    comparison: Optional[str] = None
    tolerance_pct: Optional[float] = None
    feedback_if_low: Optional[str] = None
    feedback_if_high: Optional[str] = None
    feedback_if_fail: Optional[str] = None
    label: Optional[str] = None

@dataclass
class PoseDefinition:
    pose_id: str
    display_name: str
    reference_image: str
    difficulty: str
    required_landmarks: list[str]
    checks: list[PoseCheck]
    hold_seconds: int = 30
    side_rule: Optional[str] = None
    camera_view: str = "front"          # "front" or "side"
    setup_hint: Optional[str] = None
    category: str = "standing"

@dataclass
class CheckResult:
    check_name: str
    is_within_tolerance: bool
    measured_value: float
    feedback_message: Optional[str]
