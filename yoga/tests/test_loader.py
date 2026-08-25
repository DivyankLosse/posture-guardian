import os
import tempfile
import pytest
import yaml
from yoga.poses.loader import load_pose_library, VALID_CATEGORIES

# Get the path to the real pose_library.yaml
CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
REAL_YAML_PATH = os.path.join(CURRENT_DIR, "..", "poses", "pose_library.yaml")

def create_temp_yaml(data):
    fd, path = tempfile.mkstemp(suffix=".yaml")
    with os.fdopen(fd, 'w', encoding='utf-8') as f:
        yaml.dump(data, f)
    return path

def test_load_real_library():
    poses = load_pose_library(REAL_YAML_PATH)
    
    assert len(poses) == 50
    
    from common.paths import resource_path
    for pose_id in poses:
        svg_path = resource_path("yoga", "poses", "images", f"{pose_id}.svg")
        assert svg_path.exists(), f"Missing SVG for {pose_id}"
    
    mountain = poses["mountain_pose"]
    assert mountain.display_name == "Mountain Pose (Tadasana)"
    assert len(mountain.checks) == 3
    assert mountain.side_rule is None
    assert mountain.hold_seconds == 30
    
    tree = poses["tree_pose"]
    assert tree.display_name == "Tree Pose (Vrksasana)"
    assert len(tree.checks) == 3
    assert tree.hold_seconds == 20
    assert tree.side_rule == "lower_ankle"
    
    plank = poses["plank_pose"]
    assert plank.hold_seconds == 30
    assert plank.camera_view == "side"
    
    cobra = poses["cobra_pose"]
    assert cobra.camera_view == "side"
    assert cobra.setup_hint is not None

    childs = poses["childs_pose"]
    assert childs.camera_view == "side"
    assert childs.setup_hint is not None

    bridge = poses["bridge_pose"]
    assert bridge.camera_view == "side"
    assert bridge.setup_hint is not None

    
    # Check that every shipped pose has a category within VALID_CATEGORIES
    for pose in poses.values():
        assert hasattr(pose, "category")
        assert pose.category in VALID_CATEGORIES
    
    warrior = poses["warrior_two"]
    assert warrior.side_rule == "bent_knee"
    assert warrior.hold_seconds == 20
    
    triangle = poses["triangle_pose"]
    assert triangle.side_rule == "lower_wrist"
    assert triangle.hold_seconds == 20
    assert "mid_shoulder" in triangle.required_landmarks
    assert "mid_hip" in triangle.required_landmarks
    
    # 2. Spot check mountain_pose's checks
    left_leg_check = next((c for c in mountain.checks if c.name == "left_leg_straight"), None)
    assert left_leg_check is not None
    assert left_leg_check.check_type == "angle"
    assert left_leg_check.points == ["left_hip", "left_knee", "left_ankle"]
    assert left_leg_check.target_degrees == 178
    assert left_leg_check.feedback_if_low == "Straighten your left leg fully."
    
    shoulders_check = next((c for c in mountain.checks if c.name == "shoulders_level"), None)
    assert shoulders_check is not None
    assert shoulders_check.check_type == "angle_horizontal"
    assert len(shoulders_check.points) == 2

def test_shipped_library_checks_have_labels():
    poses = load_pose_library(REAL_YAML_PATH)
    for pose in poses.values():
        for check in pose.checks:
            assert check.label is not None
            assert len(check.label.strip()) > 0

def test_sided_pose_with_side_specific_label():
    bad_data = {
        "bad_pose": {
            "display_name": "Bad",
            "reference_image": "images/bad.png",
            "difficulty": "beginner",
            "required_landmarks": ["left_hip", "left_knee", "left_ankle"],
            "side_rule": "lower_ankle",
            "checks": [
                {
                    "name": "c1",
                    "label": "Left leg",
                    "check_type": "angle",
                    "points": ["left_hip", "left_knee", "left_ankle"]
                }
            ]
        }
    }
    path = create_temp_yaml(bad_data)
    try:
        with pytest.raises(ValueError, match="Check 'c1' in sided pose 'bad_pose' contains side-specific label: 'Left leg'"):
            load_pose_library(path)
    finally:
        os.remove(path)

def test_non_sided_pose_with_side_specific_label():
    data = {
        "ok_pose": {
            "display_name": "Ok",
            "reference_image": "images/ok.png",
            "difficulty": "beginner",
            "required_landmarks": ["left_hip", "left_knee", "left_ankle"],
            "checks": [
                {
                    "name": "c1",
                    "label": "Left leg",
                    "check_type": "angle",
                    "points": ["left_hip", "left_knee", "left_ankle"]
                }
            ]
        }
    }
    path = create_temp_yaml(data)
    try:
        poses = load_pose_library(path)
        assert poses["ok_pose"].checks[0].label == "Left leg"
    finally:
        os.remove(path)

def test_sided_pose_with_side_specific_feedback():
    bad_data = {
        "bad_pose": {
            "display_name": "Bad",
            "reference_image": "images/bad.png",
            "difficulty": "beginner",
            "required_landmarks": ["left_hip", "left_knee", "left_ankle"],
            "side_rule": "lower_ankle",
            "checks": [
                {
                    "name": "c1",
                    "check_type": "angle",
                    "points": ["left_hip", "left_knee", "left_ankle"],
                    "feedback_if_low": "Straighten your left leg."
                }
            ]
        }
    }
    path = create_temp_yaml(bad_data)
    try:
        with pytest.raises(ValueError, match="Check 'c1' in sided pose 'bad_pose' contains side-specific feedback: 'Straighten your left leg.'"):
            load_pose_library(path)
    finally:
        os.remove(path)

def test_sided_pose_allows_upright_in_feedback():
    """'upright' contains the substring 'right' but is not side-specific."""
    data = {
        "ok_pose": {
            "display_name": "Ok",
            "reference_image": "images/ok.png",
            "difficulty": "beginner",
            "required_landmarks": ["left_hip", "left_knee", "left_ankle"],
            "side_rule": "lower_ankle",
            "checks": [
                {
                    "name": "c1",
                    "check_type": "angle",
                    "points": ["left_hip", "left_knee", "left_ankle"],
                    "feedback_if_low": "Keep your torso upright."
                }
            ]
        }
    }
    path = create_temp_yaml(data)
    try:
        poses = load_pose_library(path)
        assert "ok_pose" in poses
        assert poses["ok_pose"].checks[0].feedback_if_low == "Keep your torso upright."
    finally:
        os.remove(path)

def test_check_point_must_be_in_required_landmarks():
    """A check reading an ungated landmark would KeyError mid-session the
    moment that body part left the frame. It must fail at load time."""
    bad_data = {
        "bad_pose": {
            "display_name": "Bad",
            "reference_image": "images/bad.png",
            "difficulty": "beginner",
            "required_landmarks": ["left_hip", "left_knee", "left_ankle"],
            "checks": [
                {
                    "name": "arms",
                    "check_type": "angle",
                    "points": ["left_hip", "left_shoulder", "left_wrist"],
                    "target_degrees": 170,
                    "tolerance_degrees": 10,
                }
            ],
        }
    }
    path = create_temp_yaml(bad_data)
    try:
        with pytest.raises(ValueError, match="not in required_landmarks"):
            load_pose_library(path)
    finally:
        os.remove(path)


def test_relative_height_requires_mid_points_gated():
    bad_data = {
        "bad_pose": {
            "display_name": "Bad",
            "reference_image": "images/bad.png",
            "difficulty": "beginner",
            "required_landmarks": ["left_knee", "right_ankle"],
            "checks": [
                {
                    "name": "foot_height",
                    "check_type": "relative_height",
                    "points": ["right_ankle", "left_knee"],
                    "comparison": "above_or_equal",
                    "tolerance_pct": 0.15,
                }
            ],
        }
    }
    path = create_temp_yaml(bad_data)
    try:
        with pytest.raises(ValueError, match="needed for torso length"):
            load_pose_library(path)
    finally:
        os.remove(path)


def test_shipped_library_gates_every_check_point():
    """Guards the whole shipped library, not just one synthetic pose."""
    poses = load_pose_library(REAL_YAML_PATH)
    for pose in poses.values():
        for check in pose.checks:
            for point in check.points:
                assert point in pose.required_landmarks, (
                    f"{pose.pose_id}/{check.name} reads ungated '{point}'"
                )


def test_invalid_hold_seconds():
    bad_data = {
        "bad_pose": {
            "display_name": "Bad",
            "reference_image": "images/bad.png",
            "difficulty": "beginner",
            "required_landmarks": ["left_hip", "left_knee", "left_ankle"],
            "hold_seconds": -5,
            "checks": [
                {
                    "name": "c1",
                    "check_type": "angle",
                    "points": ["left_hip", "left_knee", "left_ankle"]
                }
            ]
        }
    }
    path = create_temp_yaml(bad_data)
    try:
        with pytest.raises(ValueError, match="Pose 'bad_pose' has invalid 'hold_seconds': -5"):
            load_pose_library(path)
    finally:
        os.remove(path)

def test_malformed_yaml_missing_field():
    bad_data = {
        "bad_pose": {
            # missing display_name
            "reference_image": "images/bad.png",
            "difficulty": "beginner",
            "required_landmarks": ["a"],
            "checks": [
                {
                    "name": "c1",
                    "check_type": "angle",
                    "points": ["a", "b", "c"]
                }
            ]
        }
    }
    path = create_temp_yaml(bad_data)
    try:
        with pytest.raises(ValueError, match="Pose 'bad_pose' is missing required field: 'display_name'"):
            load_pose_library(path)
    finally:
        os.remove(path)

def test_malformed_yaml_wrong_point_count_angle():
    bad_data = {
        "bad_pose": {
            "display_name": "Bad",
            "reference_image": "images/bad.png",
            "difficulty": "beginner",
            "required_landmarks": ["a"],
            "checks": [
                {
                    "name": "c1",
                    "check_type": "angle",
                    "points": ["a", "b"] # Should be 3
                }
            ]
        }
    }
    path = create_temp_yaml(bad_data)
    try:
        with pytest.raises(ValueError, match="Check 'c1' in pose 'bad_pose' with type 'angle' must have exactly 3 points."):
            load_pose_library(path)
    finally:
        os.remove(path)

def test_malformed_yaml_unrecognized_check_type():
    bad_data = {
        "bad_pose": {
            "display_name": "Bad",
            "reference_image": "images/bad.png",
            "difficulty": "beginner",
            "required_landmarks": ["a"],
            "checks": [
                {
                    "name": "c1",
                    "check_type": "twist", # Unrecognized
                    "points": ["a", "b"]
                }
            ]
        }
    }
    path = create_temp_yaml(bad_data)
    try:
        with pytest.raises(ValueError, match="Unrecognized check_type 'twist' in check 'c1' for pose 'bad_pose'."):
            load_pose_library(path)
    finally:
        os.remove(path)

def test_camera_view_defaults():
    poses = load_pose_library(REAL_YAML_PATH)
    mountain = poses["mountain_pose"]
    assert mountain.camera_view == "front"
    assert mountain.setup_hint is None

def test_side_view_poses():
    poses = load_pose_library(REAL_YAML_PATH)
    side_poses = ["chair_pose", "warrior_one", "downward_dog", "plank_pose"]
    for p in side_poses:
        pose = poses[p]
        assert pose.camera_view == "side"
        assert pose.setup_hint is not None
        assert len(pose.setup_hint) > 0

def test_invalid_camera_view():
    bad_data = {
        "bad_pose": {
            "display_name": "Bad",
            "reference_image": "images/bad.png",
            "difficulty": "beginner",
            "required_landmarks": ["left_hip", "left_knee", "left_ankle"],
            "camera_view": "sideways",
            "checks": [
                {
                    "name": "c1",
                    "check_type": "angle",
                    "points": ["left_hip", "left_knee", "left_ankle"]
                }
            ]
        }
    }
    path = create_temp_yaml(bad_data)
    try:
        with pytest.raises(ValueError, match="Pose 'bad_pose' has invalid camera_view: 'sideways'"):
            load_pose_library(path)
    finally:
        os.remove(path)

def test_side_pose_missing_setup_hint():
    bad_data = {
        "bad_pose": {
            "display_name": "Bad",
            "reference_image": "images/bad.png",
            "difficulty": "beginner",
            "required_landmarks": ["left_hip", "left_knee", "left_ankle"],
            "camera_view": "side",
            "checks": [
                {
                    "name": "c1",
                    "check_type": "angle",
                    "points": ["left_hip", "left_knee", "left_ankle"]
                }
            ]
        }
    }
    path = create_temp_yaml(bad_data)
    try:
        with pytest.raises(ValueError, match="Pose 'bad_pose' with camera_view 'side' must provide a setup_hint."):
            load_pose_library(path)
    finally:
        os.remove(path)

def test_side_pose_with_mid_hip_fails():
    bad_data = {
        "bad_pose": {
            "display_name": "Bad",
            "reference_image": "images/bad.png",
            "difficulty": "beginner",
            "required_landmarks": ["left_hip", "mid_hip"],
            "camera_view": "side",
            "setup_hint": "Hint",
            "checks": [
                {
                    "name": "c1",
                    "check_type": "angle",
                    "points": ["left_hip", "left_knee", "left_ankle"]
                }
            ]
        }
    }
    path = create_temp_yaml(bad_data)
    try:
        with pytest.raises(ValueError, match="Pose 'bad_pose' with camera_view 'side' cannot require mid_hip or mid_shoulder."):
            load_pose_library(path)
    finally:
        os.remove(path)

def test_side_pose_with_relative_height_fails():
    bad_data = {
        "bad_pose": {
            "display_name": "Bad",
            "reference_image": "images/bad.png",
            "difficulty": "beginner",
            "required_landmarks": ["left_hip", "left_knee", "left_ankle"],
            "camera_view": "side",
            "setup_hint": "Hint",
            "checks": [
                {
                    "name": "c1",
                    "check_type": "relative_height",
                    "points": ["left_hip", "left_knee"]
                }
            ]
        }
    }
    path = create_temp_yaml(bad_data)
    try:
        with pytest.raises(ValueError, match="Check 'c1' in side-view pose 'bad_pose' cannot use relative_height."):
            load_pose_library(path)
    finally:
        os.remove(path)

def test_distinct_svgs():
    import hashlib
    from common.paths import resource_path
    
    poses = load_pose_library(REAL_YAML_PATH)
    hashes = set()
    
    for pose_id in poses:
        svg_path = resource_path("yoga", "poses", "images", f"{pose_id}.svg")
        assert svg_path.exists(), f"Missing SVG for {pose_id}"
        
        with open(svg_path, 'rb') as f:
            content = f.read()
            h = hashlib.md5(content).hexdigest()
            hashes.add(h)
            
    assert len(hashes) == len(poses), f"Expected {len(poses)} unique SVGs but found {len(hashes)}. Some poses have duplicated artwork."

