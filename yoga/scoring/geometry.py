"""
Core geometry toolkit for yoga pose evaluation.

Analogous to the posture engine's angle helpers, but generalized for 
full-body 3-point joint angles. Yoga needs true joint-vertex angles 
(not just horizontal/vertical reference angles like posture mode).
"""
import math
import logging

logger = logging.getLogger(__name__)

def angle_at_vertex(a: tuple, b: tuple, c: tuple) -> float:
    """
    Returns the angle in degrees AT point b, formed by the two segments 
    b->a and b->c.
    Range: 0-180 degrees.
    """
    vector1 = (a[0] - b[0], a[1] - b[1])
    vector2 = (c[0] - b[0], c[1] - b[1])
    
    mag1 = math.hypot(vector1[0], vector1[1])
    mag2 = math.hypot(vector2[0], vector2[1])
    
    if mag1 < 1e-6 or mag2 < 1e-6:
        logger.warning(f"Degenerate vector(s) in angle_at_vertex. mag1: {mag1}, mag2: {mag2}")
        return 0.0
        
    dot_product = vector1[0] * vector2[0] + vector1[1] * vector2[1]
    
    # Clamp to [-1.0, 1.0] to avoid acos domain errors due to float imprecision
    cos_val = dot_product / (mag1 * mag2)
    cos_val = max(-1.0, min(1.0, cos_val))
    
    return math.degrees(math.acos(cos_val))

def angle_from_horizontal(p1: tuple, p2: tuple) -> float:
    """
    Returns absolute angle in degrees from horizontal (0 = perfectly level), 
    range 0-90.
    """
    dx = p2[0] - p1[0]
    dy = p2[1] - p1[1]
    
    # Flip vector if dx < 0 so we always measure in the positive x half-plane
    if dx < 0:
        dx = -dx
        dy = -dy
        
    angle = math.degrees(math.atan2(dy, dx))
    return abs(angle)

def torso_length(mid_shoulder: tuple, mid_hip: tuple) -> float:
    """
    Euclidean distance between mid_shoulder and mid_hip.
    Used for scale normalization.
    """
    return math.hypot(mid_hip[0] - mid_shoulder[0], mid_hip[1] - mid_shoulder[1])

def relative_height_check(point_a: tuple, point_b: tuple, comparison: str, 
                          tolerance_pct: float, torso_len: float) -> tuple[bool, float]:
    """
    Compares point_a's y-coordinate against point_b's y-coordinate.
    IMPORTANT: image y-coordinates increase DOWNWARD.
    "point_a is above_or_equal to point_b" means point_a[1] <= point_b[1] + tolerance.
    
    Returns (is_within_tolerance, measured_difference)
    """
    if torso_len < 1e-6:
        logger.warning(f"Degenerate torso_length ({torso_len}) in relative_height_check.")
        return False, 0.0
        
    measured_difference = point_b[1] - point_a[1]
    tolerance_amount = tolerance_pct * torso_len
    
    if comparison == "above_or_equal":
        # point_a is allowed to be up to tolerance_amount BELOW point_b's y
        # >= means point_a can be higher (positive diff) or slightly lower (diff >= -tolerance_amount)
        is_within_tolerance = measured_difference >= -tolerance_amount
    elif comparison == "below_or_equal":
        # point_a is allowed to be up to tolerance_amount ABOVE point_b's y
        # <= means point_a can be lower (negative diff) or slightly higher (diff <= tolerance_amount)
        is_within_tolerance = measured_difference <= tolerance_amount
    else:
        logger.warning(f"Unknown comparison '{comparison}' in relative_height_check.")
        return False, measured_difference
        
    return is_within_tolerance, measured_difference
