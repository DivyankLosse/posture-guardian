import re

import yaml
from yoga.models.pose_definition import PoseDefinition, PoseCheck
from yoga.scoring.evaluator import CHECK_TYPE_HANDLERS
from yoga.scoring.side_rules import SIDE_RULE_HANDLERS, mirror_landmark_name

# Matches "left"/"right" as whole words only, so ordinary cues like
# "keep your torso upright" aren't mistaken for side-specific wording.
SIDE_WORD_PATTERN = re.compile(r"\b(left|right)\b", re.IGNORECASE)

VALID_CATEGORIES = ("standing", "balance", "strength", "floor", 
                    "seated", "backbend", "twist", "inversion")

def load_pose_library(yaml_path: str) -> dict[str, PoseDefinition]:
    """
    Reads the YAML file, parses each pose entry into a PoseDefinition 
    object (with its checks parsed into PoseCheck objects), returns a 
    dict keyed by pose_id.
    """
    with open(yaml_path, 'r', encoding='utf-8') as f:
        data = yaml.safe_load(f)
        
    if not data:
        return {}
        
    poses = {}
    for pose_id, pose_data in data.items():
        # Validate required pose fields
        required_pose_fields = ["display_name", "reference_image", "difficulty", "required_landmarks", "checks"]
        for field in required_pose_fields:
            if field not in pose_data:
                raise ValueError(f"Pose '{pose_id}' is missing required field: '{field}'")
                
        if not pose_data["checks"]:
            raise ValueError(f"Pose '{pose_id}' must have at least one check.")
            
        side_rule = pose_data.get("side_rule", None)
        if side_rule is not None and side_rule not in SIDE_RULE_HANDLERS:
            raise ValueError(f"Pose '{pose_id}' has unrecognized 'side_rule': {side_rule}")
            
        hold_seconds = pose_data.get("hold_seconds", 30)
        if not isinstance(hold_seconds, int) or hold_seconds <= 0:
            raise ValueError(f"Pose '{pose_id}' has invalid 'hold_seconds': {hold_seconds}")
            
        camera_view = pose_data.get("camera_view", "front")
        if camera_view not in ("front", "side"):
            raise ValueError(f"Pose '{pose_id}' has invalid camera_view: '{camera_view}'")
            
        category = pose_data.get("category", "standing")
        if category not in VALID_CATEGORIES:
            raise ValueError(f"Pose '{pose_id}' has invalid category: '{category}'. Valid options are: {VALID_CATEGORIES}")
            
        setup_hint = pose_data.get("setup_hint", None)
        if camera_view == "side":
            if not setup_hint:
                raise ValueError(f"Pose '{pose_id}' with camera_view 'side' must provide a setup_hint.")
            if "mid_hip" in pose_data.get("required_landmarks", []) or "mid_shoulder" in pose_data.get("required_landmarks", []):
                raise ValueError(f"Pose '{pose_id}' with camera_view 'side' cannot require mid_hip or mid_shoulder.")

            
        parsed_checks = []
        for check_data in pose_data["checks"]:
            # Validate required check fields
            if "name" not in check_data:
                raise ValueError(f"A check in pose '{pose_id}' is missing a 'name'.")
                
            check_name = check_data["name"]
            
            if "check_type" not in check_data:
                raise ValueError(f"Check '{check_name}' in pose '{pose_id}' is missing 'check_type'.")
                
            check_type = check_data["check_type"]
            if check_type not in CHECK_TYPE_HANDLERS:
                raise ValueError(f"Unrecognized check_type '{check_type}' in check '{check_name}' for pose '{pose_id}'.")
                
            if "points" not in check_data:
                raise ValueError(f"Check '{check_name}' in pose '{pose_id}' is missing 'points'.")
                
            points = check_data["points"]
            if not isinstance(points, list):
                raise ValueError(f"'points' in check '{check_name}' for pose '{pose_id}' must be a list.")
                
            # Validate point counts
            if check_type == "angle" and len(points) != 3:
                raise ValueError(f"Check '{check_name}' in pose '{pose_id}' with type 'angle' must have exactly 3 points.")
            elif check_type in ("angle_horizontal", "relative_height") and len(points) != 2:
                raise ValueError(f"Check '{check_name}' in pose '{pose_id}' with type '{check_type}' must have exactly 2 points.")
                
            if camera_view == "side" and check_type == "relative_height":
                raise ValueError(f"Check '{check_name}' in side-view pose '{pose_id}' cannot use relative_height.")

                
            feedback_low = check_data.get("feedback_if_low")
            feedback_high = check_data.get("feedback_if_high")
            feedback_fail = check_data.get("feedback_if_fail")
            label = check_data.get("label")
            
            if side_rule is not None:
                for fb in (feedback_low, feedback_high, feedback_fail):
                    if fb and SIDE_WORD_PATTERN.search(fb):
                        raise ValueError(f"Check '{check_name}' in sided pose '{pose_id}' contains side-specific feedback: '{fb}'")
                if label and SIDE_WORD_PATTERN.search(label):
                    raise ValueError(f"Check '{check_name}' in sided pose '{pose_id}' contains side-specific label: '{label}'")
                
            check = PoseCheck(
                name=check_name,
                check_type=check_type,
                points=points,
                target_degrees=check_data.get("target_degrees"),
                tolerance_degrees=check_data.get("tolerance_degrees"),
                comparison=check_data.get("comparison"),
                tolerance_pct=check_data.get("tolerance_pct"),
                feedback_if_low=feedback_low,
                feedback_if_high=feedback_high,
                feedback_if_fail=feedback_fail,
                label=label
            )
            parsed_checks.append(check)
            
        # Every landmark a check touches must be gated by required_landmarks.
        # The evaluator indexes the landmarks dict directly -- verifying
        # presence is explicitly the caller's job -- so a point that is not
        # gated raises KeyError mid-session the moment that body part leaves
        # the frame. Catch it at load time instead.
        required = pose_data["required_landmarks"]
        for check in parsed_checks:
            for point in check.points:
                if point not in required:
                    raise ValueError(
                        f"Check '{check.name}' in pose '{pose_id}' uses '{point}', "
                        f"which is not in required_landmarks. Every point a check "
                        f"reads must be gated, or the evaluator raises KeyError "
                        f"when that landmark is not visible."
                    )
            # relative_height derives torso length from the mid points, so those
            # must be gated too even though no check lists them in `points`.
            if check.check_type == "relative_height":
                for point in ("mid_shoulder", "mid_hip"):
                    if point not in required:
                        raise ValueError(
                            f"Check '{check.name}' in pose '{pose_id}' is a "
                            f"relative_height check, so '{point}' must be in "
                            f"required_landmarks (it is needed for torso length)."
                        )

        display_name = pose_data["display_name"]

        pose = PoseDefinition(
            pose_id=pose_id,
            display_name=display_name,
            reference_image=pose_data["reference_image"],
            difficulty=pose_data["difficulty"],
            required_landmarks=pose_data["required_landmarks"],
            checks=parsed_checks,
            hold_seconds=hold_seconds,
            side_rule=side_rule,
            camera_view=camera_view,
            setup_hint=setup_hint,
            category=category
        )
        poses[pose_id] = pose
        
    return poses
