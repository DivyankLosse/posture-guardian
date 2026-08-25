from typing import Optional
from yoga.scoring import geometry
from yoga.models.pose_definition import PoseDefinition, PoseCheck, CheckResult
from yoga.scoring.side_rules import mirror_landmark_name

def _evaluate_angle_check(check: PoseCheck, landmarks: dict,
                          torso_len: Optional[float] = None) -> CheckResult:
    # torso_len is accepted and ignored so every handler shares one
    # signature and can be dispatched uniformly via CHECK_TYPE_HANDLERS.
    """
    3-point vertex angle check. check.points = [a_name, b_name, c_name] 
    where b is the vertex. Look up each point's coordinates in landmarks 
    dict. Call geometry.angle_at_vertex(a, b, c). Compare to 
    check.target_degrees ± check.tolerance_degrees.
    """
    a = landmarks[check.points[0]]
    b = landmarks[check.points[1]]
    c = landmarks[check.points[2]]
    
    measured_value = geometry.angle_at_vertex(a, b, c)
    target = check.target_degrees
    tol = check.tolerance_degrees
    
    if target is None or tol is None:
        raise ValueError(f"Angle check '{check.name}' is missing target_degrees or tolerance_degrees")
        
    is_within = (target - tol) <= measured_value <= (target + tol)
    
    feedback = None
    if not is_within:
        if measured_value < (target - tol):
            feedback = check.feedback_if_low
        elif measured_value > (target + tol):
            feedback = check.feedback_if_high
            
        if feedback is None:
            feedback = check.feedback_if_fail if check.feedback_if_fail else f"{check.name} is out of range"
            
    return CheckResult(
        check_name=check.name,
        is_within_tolerance=is_within,
        measured_value=measured_value,
        feedback_message=feedback
    )


def _evaluate_angle_horizontal_check(check: PoseCheck, landmarks: dict,
                                     torso_len: Optional[float] = None) -> CheckResult:
    # torso_len accepted and ignored -- see _evaluate_angle_check.
    """
    2-point horizontal-reference check. check.points = [p1_name, p2_name].
    Call geometry.angle_from_horizontal(p1, p2). Same tolerance/feedback 
    logic pattern as _evaluate_angle_check.
    """
    p1 = landmarks[check.points[0]]
    p2 = landmarks[check.points[1]]
    
    measured_value = geometry.angle_from_horizontal(p1, p2)
    target = check.target_degrees
    tol = check.tolerance_degrees
    
    if target is None or tol is None:
        raise ValueError(f"Angle horizontal check '{check.name}' is missing target_degrees or tolerance_degrees")

    is_within = (target - tol) <= measured_value <= (target + tol)
    
    feedback = None
    if not is_within:
        if measured_value < (target - tol):
            feedback = check.feedback_if_low
        elif measured_value > (target + tol):
            feedback = check.feedback_if_high
            
        if feedback is None:
            feedback = check.feedback_if_fail if check.feedback_if_fail else f"{check.name} is out of range"
            
    return CheckResult(
        check_name=check.name,
        is_within_tolerance=is_within,
        measured_value=measured_value,
        feedback_message=feedback
    )


def _evaluate_relative_height_check(check: PoseCheck, landmarks: dict, torso_len: float) -> CheckResult:
    """
    check.points = [point_a_name, point_b_name]. Call 
    geometry.relative_height_check(point_a, point_b, check.comparison, 
    check.tolerance_pct, torso_len). Use check.feedback_if_fail when out 
    of tolerance.
    """
    a = landmarks[check.points[0]]
    b = landmarks[check.points[1]]
    
    if check.comparison is None or check.tolerance_pct is None:
        raise ValueError(f"Relative height check '{check.name}' is missing comparison or tolerance_pct")
        
    is_within, measured_diff = geometry.relative_height_check(
        point_a=a, 
        point_b=b, 
        comparison=check.comparison, 
        tolerance_pct=check.tolerance_pct, 
        torso_len=torso_len
    )
    
    feedback = None
    if not is_within:
        feedback = check.feedback_if_fail if check.feedback_if_fail else f"{check.name} failed relative height check"
        
    return CheckResult(
        check_name=check.name,
        is_within_tolerance=is_within,
        measured_value=measured_diff,
        feedback_message=feedback
    )


CHECK_TYPE_HANDLERS = {
    "angle": _evaluate_angle_check,
    "angle_horizontal": _evaluate_angle_horizontal_check,
    "relative_height": _evaluate_relative_height_check,
}


def evaluate_pose(pose_def: PoseDefinition, landmarks: dict, side: Optional[str] = None) -> list[CheckResult]:
    """
    Evaluates a pose definition against a set of landmarks.
    """
    results = []
    torso_len = None
    
    needs_torso_len = any(check.check_type == "relative_height" for check in pose_def.checks)
    if needs_torso_len:
        if "mid_shoulder" not in landmarks or "mid_hip" not in landmarks:
            raise KeyError(
                "Missing 'mid_shoulder' or 'mid_hip' in landmarks. Required for relative_height checks "
                f"in pose '{pose_def.pose_id}'."
            )
        mid_shoulder = landmarks["mid_shoulder"]
        mid_hip = landmarks["mid_hip"]
        torso_len = geometry.torso_length(mid_shoulder, mid_hip)

    for check in pose_def.checks:
        handler = CHECK_TYPE_HANDLERS.get(check.check_type)
        if not handler:
            raise ValueError(
                f"Unrecognized check_type '{check.check_type}' in check '{check.name}' "
                f"for pose '{pose_def.pose_id}'."
            )
            
        points = check.points
        if side == "right":
            points = [mirror_landmark_name(p) for p in check.points]
            
        # Create a local copy of the check with the potentially mirrored points
        # Do not mutate the original PoseCheck!
        local_check = PoseCheck(
            name=check.name,
            check_type=check.check_type,
            points=points,
            target_degrees=check.target_degrees,
            tolerance_degrees=check.tolerance_degrees,
            comparison=check.comparison,
            tolerance_pct=check.tolerance_pct,
            feedback_if_low=check.feedback_if_low,
            feedback_if_high=check.feedback_if_high,
            feedback_if_fail=check.feedback_if_fail,
            label=check.label
        )
            
        # Dispatched through CHECK_TYPE_HANDLERS only. An if/elif chain here
        # would be a second list of check types, and the loader validates
        # against the dict -- a new type would pass loading then fail here.
        results.append(handler(check=local_check, landmarks=landmarks, torso_len=torso_len))
        
    return results
