"""
Scoring rules module.
Contains fixed geometric rules and angle thresholds to calculate posture deviations.

NOTE: Threshold defaults are v1 engineering estimates, not clinically validated values,
and are expected to be tuned after real-world testing.

NOTE: `trunk_lean` is a CONDITIONAL check that requires hip landmarks to be visible.
This is common with external/higher-mounted webcams but often NOT available on 
built-in laptop webcams at typical desk-sitting distance. This is an accepted v1 limitation.
"""

import math
import logging
from dataclasses import dataclass
from typing import Optional

@dataclass
class DeviationScore:
    deviation_type: str
    measured_value: float   # degrees for angle-based checks, or a percentage (0-100 scale)
    threshold: float
    is_flagged: bool
    severity: float         # measured_value / threshold, minimum 0.0
    display_angle_deg: Optional[float] = None

def _angle_from_horizontal(p1: tuple, p2: tuple) -> float:
    """
    Compute absolute angle from horizontal between two points.
    0° = perfectly level.
    """
    dx = p2[0] - p1[0]
    dy = p2[1] - p1[1]
    if dx < 0:
        dx = -dx
        dy = -dy
    # math.atan2(dy, dx) gives angle from -pi/2 to pi/2 if dx >= 0
    return abs(math.degrees(math.atan2(dy, dx)))

def _angle_from_vertical(p1: tuple, p2: tuple) -> float:
    """
    Compute absolute angle from vertical between two points.
    0° = perfectly upright.
    """
    dx = p2[0] - p1[0]
    dy = p2[1] - p1[1]
    if dy < 0:
        dx = -dx
        dy = -dy
    # Swap dx and dy to get angle relative to vertical (y-axis)
    return abs(math.degrees(math.atan2(dx, dy)))


def _signed_aspect_angle_from_horizontal(
    left_pt: tuple, right_pt: tuple, aspect_ratio: float = 1.0
) -> float:
    """Compute signed angle from horizontal in degrees, corrected for frame aspect ratio.

    The engine expects an unmirrored frame (the interface mirrors for display).
    Positive means the person's own RIGHT side is lower; negative means LEFT.
    """
    scale_x = aspect_ratio if aspect_ratio > 0 else 1.0
    dx = abs(right_pt[0] - left_pt[0]) * scale_x
    dy = right_pt[1] - left_pt[1]
    if dx == 0.0 and dy == 0.0:
        return 0.0
    return math.degrees(math.atan2(dy, dx))


def check_lateral_head_tilt(
    pts: dict, threshold_deg: float = 10.0, aspect_ratio: float = 1.0
) -> DeviationScore:
    """Checks for lateral head tilt deviation."""
    angle = _angle_from_horizontal(pts["left_ear"], pts["right_ear"])
    display_angle = _signed_aspect_angle_from_horizontal(
        pts["left_ear"], pts["right_ear"], aspect_ratio=aspect_ratio
    )
    is_flagged = angle > threshold_deg
    severity = max(0.0, angle / threshold_deg if threshold_deg > 0 else 0.0)
    return DeviationScore(
        deviation_type="lateral_head_tilt",
        measured_value=angle,
        threshold=threshold_deg,
        is_flagged=is_flagged,
        severity=severity,
        display_angle_deg=display_angle,
    )

def check_shoulder_tilt(
    pts: dict, threshold_deg: float = 8.0, aspect_ratio: float = 1.0
) -> DeviationScore:
    """Checks for shoulder tilt deviation."""
    angle = _angle_from_horizontal(pts["left_shoulder"], pts["right_shoulder"])
    display_angle = _signed_aspect_angle_from_horizontal(
        pts["left_shoulder"], pts["right_shoulder"], aspect_ratio=aspect_ratio
    )
    is_flagged = angle > threshold_deg
    severity = max(0.0, angle / threshold_deg if threshold_deg > 0 else 0.0)
    return DeviationScore(
        deviation_type="shoulder_tilt",
        measured_value=angle,
        threshold=threshold_deg,
        is_flagged=is_flagged,
        severity=severity,
        display_angle_deg=display_angle,
    )

def check_trunk_lean(pts: dict, threshold_deg: float = 12.0) -> DeviationScore:
    """Checks for trunk lean deviation."""
    if "mid_hip" not in pts:
        raise ValueError("mid_hip not available - hips not visible in frame")
        
    angle = _angle_from_vertical(pts["mid_shoulder"], pts["mid_hip"])
    is_flagged = angle > threshold_deg
    severity = max(0.0, angle / threshold_deg if threshold_deg > 0 else 0.0)
    return DeviationScore(
        deviation_type="trunk_lean",
        measured_value=angle,
        threshold=threshold_deg,
        is_flagged=is_flagged,
        severity=severity
    )

def check_forward_head(pts: dict, baseline: dict, threshold_pct: float = 15.0) -> DeviationScore:
    """Checks for forward head posture deviation based on horizontal offset."""
    if not baseline or "forward_head_offset_pct" not in baseline:
        raise ValueError("Baseline missing required key 'forward_head_offset_pct'")
        
    left_sh = pts["left_shoulder"]
    right_sh = pts["right_shoulder"]
    shoulder_width = math.hypot(right_sh[0] - left_sh[0], right_sh[1] - left_sh[1])
    if shoulder_width < 1e-6:
        shoulder_width = 1e-6

    offset_x = abs(pts["mid_ear"][0] - pts["mid_shoulder"][0])
    current_pct = (offset_x / shoulder_width) * 100.0
    
    baseline_pct = baseline["forward_head_offset_pct"]
    measured_value = abs(current_pct - baseline_pct)
    
    is_flagged = measured_value > threshold_pct
    severity = max(0.0, measured_value / threshold_pct if threshold_pct > 0 else 0.0)
    return DeviationScore(
        deviation_type="forward_head",
        measured_value=measured_value,
        threshold=threshold_pct,
        is_flagged=is_flagged,
        severity=severity
    )

def check_slouch(pts: dict, baseline: dict, threshold_pct: float = 15.0) -> DeviationScore:
    """Checks for slouching deviation based on vertical distance reduction."""
    if not baseline or "slouch_distance_pct" not in baseline:
        raise ValueError("Baseline missing required key 'slouch_distance_pct'")
        
    left_sh = pts["left_shoulder"]
    right_sh = pts["right_shoulder"]
    shoulder_width = math.hypot(right_sh[0] - left_sh[0], right_sh[1] - left_sh[1])
    if shoulder_width < 1e-6:
        shoulder_width = 1e-6
        
    dist_y = abs(pts["mid_shoulder"][1] - pts["nose"][1])
    current_pct = (dist_y / shoulder_width) * 100.0
    
    baseline_pct = baseline["slouch_distance_pct"]
    
    # We want percentage REDUCTION from baseline. Absolute value of reduction.
    # If they are slouching, current_pct is smaller than baseline_pct.
    reduction = baseline_pct - current_pct
    measured_value = abs(reduction) if reduction > 0 else 0.0
    
    is_flagged = measured_value > threshold_pct
    severity = max(0.0, measured_value / threshold_pct if threshold_pct > 0 else 0.0)
    return DeviationScore(
        deviation_type="slouch",
        measured_value=measured_value,
        threshold=threshold_pct,
        is_flagged=is_flagged,
        severity=severity
    )

def _get_threshold(config: dict, key: str, default: float) -> float:
    try:
        val = config.get("thresholds", {}).get(key, {}).get("threshold_value")
        if val is None or val == "TBD":
            return default
        return float(val)
    except (TypeError, ValueError):
        return default

def compute_front_scores(
    pts: dict,
    baseline: dict,
    config: dict,
    aspect_ratio: float = 1.0,
    log_skipped_trunk: bool = True,
) -> dict[str, DeviationScore]:
    """
    Computes all frontal posture scores based on input points, baseline, and config.
    Returns a dictionary of DeviationScore objects.
    Expects landmarks from an unmirrored frame.
    """
    scores = {}
    
    t_lat = _get_threshold(config, "lateral_head_tilt", 10.0)
    scores["lateral_head_tilt"] = check_lateral_head_tilt(pts, t_lat, aspect_ratio=aspect_ratio)
    
    t_sh = _get_threshold(config, "shoulder_tilt", 8.0)
    scores["shoulder_tilt"] = check_shoulder_tilt(pts, t_sh, aspect_ratio=aspect_ratio)
    
    t_trunk = _get_threshold(config, "trunk_lean", 12.0)
    try:
        scores["trunk_lean"] = check_trunk_lean(pts, t_trunk)
    except ValueError as e:
        if log_skipped_trunk:
            logging.warning(f"Skipping trunk_lean check: {e}")
    
    t_fwd = _get_threshold(config, "forward_head", 15.0)
    try:
        scores["forward_head"] = check_forward_head(pts, baseline, t_fwd)
    except ValueError as e:
        logging.warning(f"Skipping forward_head check: {e}")
        
    t_slouch = _get_threshold(config, "slouch", 15.0)
    try:
        scores["slouch"] = check_slouch(pts, baseline, t_slouch)
    except ValueError as e:
        logging.warning(f"Skipping slouch check: {e}")
        
    return scores
