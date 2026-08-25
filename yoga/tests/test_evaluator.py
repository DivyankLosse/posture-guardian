import pytest
from yoga.models.pose_definition import PoseDefinition, PoseCheck, CheckResult
from yoga.scoring.evaluator import evaluate_pose

def test_evaluate_angle_check_passing():
    pose_def = PoseDefinition(
        pose_id="test_pose",
        display_name="Test Pose",
        reference_image="",
        difficulty="beginner",
        required_landmarks=["a", "b", "c"],
        checks=[
            PoseCheck(
                name="right_angle",
                check_type="angle",
                points=["a", "b", "c"],
                target_degrees=90.0,
                tolerance_degrees=5.0,
                feedback_if_low="Too small",
                feedback_if_high="Too big",
                feedback_if_fail="Failed"
            )
        ]
    )
    # Right angle
    landmarks = {
        "a": (0, 1),
        "b": (0, 0),
        "c": (1, 0)
    }
    
    results = evaluate_pose(pose_def, landmarks)
    assert len(results) == 1
    assert results[0].is_within_tolerance is True
    assert results[0].feedback_message is None

def test_evaluate_angle_check_failing_low():
    pose_def = PoseDefinition(
        pose_id="test_pose",
        display_name="Test Pose",
        reference_image="",
        difficulty="beginner",
        required_landmarks=["a", "b", "c"],
        checks=[
            PoseCheck(
                name="large_angle",
                check_type="angle",
                points=["a", "b", "c"],
                target_degrees=150.0,
                tolerance_degrees=10.0,
                feedback_if_low="Too small",
                feedback_if_high="Too big"
            )
        ]
    )
    # Right angle (90 degrees), target is 150. So it's low.
    landmarks = {
        "a": (0, 1),
        "b": (0, 0),
        "c": (1, 0)
    }
    
    results = evaluate_pose(pose_def, landmarks)
    assert results[0].is_within_tolerance is False
    assert results[0].feedback_message == "Too small"

def test_evaluate_angle_check_failing_high():
    pose_def = PoseDefinition(
        pose_id="test_pose",
        display_name="Test Pose",
        reference_image="",
        difficulty="beginner",
        required_landmarks=["a", "b", "c"],
        checks=[
            PoseCheck(
                name="small_angle",
                check_type="angle",
                points=["a", "b", "c"],
                target_degrees=45.0,
                tolerance_degrees=10.0,
                feedback_if_low="Too small",
                feedback_if_high="Too big"
            )
        ]
    )
    # Right angle (90 degrees), target is 45. So it's high.
    landmarks = {
        "a": (0, 1),
        "b": (0, 0),
        "c": (1, 0)
    }
    
    results = evaluate_pose(pose_def, landmarks)
    assert results[0].is_within_tolerance is False
    assert results[0].feedback_message == "Too big"

def test_evaluate_angle_check_fallback_feedback():
    pose_def = PoseDefinition(
        pose_id="test_pose",
        display_name="Test",
        reference_image="",
        difficulty="beginner",
        required_landmarks=["a", "b", "c"],
        checks=[
            PoseCheck(
                name="test_angle",
                check_type="angle",
                points=["a", "b", "c"],
                target_degrees=180.0,
                tolerance_degrees=10.0,
                feedback_if_low=None, # Missing low feedback
                feedback_if_fail="Fallback failure message"
            )
        ]
    )
    # 90 degrees, target is 180, it is low. But feedback_if_low is None.
    landmarks = {
        "a": (0, 1),
        "b": (0, 0),
        "c": (1, 0)
    }
    results = evaluate_pose(pose_def, landmarks)
    assert results[0].is_within_tolerance is False
    assert results[0].feedback_message == "Fallback failure message"

def test_evaluate_angle_horizontal_check():
    pose_def = PoseDefinition(
        pose_id="test",
        display_name="Test",
        reference_image="",
        difficulty="beginner",
        required_landmarks=["p1", "p2"],
        checks=[
            PoseCheck(
                name="shoulders_level",
                check_type="angle_horizontal",
                points=["p1", "p2"],
                target_degrees=0.0,
                tolerance_degrees=10.0,
                feedback_if_high="Not level enough"
            )
        ]
    )
    # p1 and p2 form a 45 degree angle
    landmarks = {
        "p1": (0, 0),
        "p2": (10, 10)
    }
    results = evaluate_pose(pose_def, landmarks)
    assert results[0].is_within_tolerance is False
    assert results[0].feedback_message == "Not level enough"

def test_evaluate_relative_height_check():
    pose_def = PoseDefinition(
        pose_id="test",
        display_name="Test",
        reference_image="",
        difficulty="beginner",
        required_landmarks=["a", "b", "mid_shoulder", "mid_hip"],
        checks=[
            PoseCheck(
                name="height_check",
                check_type="relative_height",
                points=["a", "b"],
                comparison="above_or_equal",
                tolerance_pct=0.05,
                feedback_if_fail="A is not above B"
            )
        ]
    )
    # Torso len is 100.
    # a is at y=50, b is at y=10. a is BELOW b.
    landmarks = {
        "mid_shoulder": (0, 0),
        "mid_hip": (0, 100),
        "a": (0, 50),
        "b": (0, 10)
    }
    results = evaluate_pose(pose_def, landmarks)
    assert results[0].is_within_tolerance is False
    assert results[0].feedback_message == "A is not above B"
    
    # Update to passing
    landmarks["a"] = (0, 5) # Above 10
    results = evaluate_pose(pose_def, landmarks)
    assert results[0].is_within_tolerance is True
    assert results[0].feedback_message is None

def test_unrecognized_check_type():
    pose_def = PoseDefinition(
        pose_id="bad_pose",
        display_name="Bad Pose",
        reference_image="",
        difficulty="beginner",
        required_landmarks=[],
        checks=[
            PoseCheck(
                name="bad_check",
                check_type="twist",
                points=["a", "b"]
            )
        ]
    )
    with pytest.raises(ValueError, match="Unrecognized check_type 'twist' in check 'bad_check' for pose 'bad_pose'."):
        evaluate_pose(pose_def, {})

def test_evaluate_multiple_checks():
    pose_def = PoseDefinition(
        pose_id="multi",
        display_name="Multi",
        reference_image="",
        difficulty="beginner",
        required_landmarks=["a", "b", "c"],
        checks=[
            PoseCheck(
                name="c1",
                check_type="angle",
                points=["a", "b", "c"],
                target_degrees=90.0,
                tolerance_degrees=5.0
            ),
            PoseCheck(
                name="c2",
                check_type="angle",
                points=["a", "b", "c"],
                target_degrees=180.0,
                tolerance_degrees=5.0,
                feedback_if_fail="Should be straight"
            )
        ]
    )
    landmarks = {
        "a": (0, 1),
        "b": (0, 0),
        "c": (1, 0)
    }
    results = evaluate_pose(pose_def, landmarks)
    assert len(results) == 2
    assert results[0].check_name == "c1"
    assert results[0].is_within_tolerance is True
    assert results[1].check_name == "c2"
    assert results[1].is_within_tolerance is False
    assert results[1].feedback_message == "Should be straight"

def test_missing_torso_landmarks_for_relative_height():
    pose_def = PoseDefinition(
        pose_id="missing_torso",
        display_name="Missing Torso",
        reference_image="",
        difficulty="beginner",
        required_landmarks=["a", "b"],
        checks=[
            PoseCheck(
                name="height_check",
                check_type="relative_height",
                points=["a", "b"],
                comparison="above_or_equal",
                tolerance_pct=0.05
            )
        ]
    )
    landmarks = {
        "a": (0, 5),
        "b": (0, 10)
    }
    with pytest.raises(KeyError, match="Missing 'mid_shoulder' or 'mid_hip' in landmarks"):
        evaluate_pose(pose_def, landmarks)

def test_evaluate_pose_with_side():
    pose_def = PoseDefinition(
        pose_id="sided_pose",
        display_name="Sided",
        reference_image="",
        difficulty="beginner",
        side_rule="lower_ankle",
        required_landmarks=["left_knee", "right_knee", "left_ankle", "right_ankle"],
        checks=[
            PoseCheck(
                name="left_leg_check",
                check_type="angle",
                points=["left_hip", "left_knee", "left_ankle"],
                target_degrees=180.0,
                tolerance_degrees=10.0
            )
        ]
    )
    
    # Let's say side is right.
    # The check asks for left_hip, left_knee, left_ankle. 
    # But because side="right", the points should be mirrored to right_hip, right_knee, right_ankle.
    # Let's make right leg straight (180) and left leg bent (90).
    landmarks = {
        "right_hip": (0, 0),
        "right_knee": (0, 10),
        "right_ankle": (0, 20), # straight
        "left_hip": (10, 0),
        "left_knee": (10, 10),
        "left_ankle": (20, 10) # bent
    }
    
    # If we evaluate with side="right", it should mirror "left_..." to "right_...", 
    # and therefore check the right leg (which is straight), passing.
    results = evaluate_pose(pose_def, landmarks, side="right")
    assert len(results) == 1
    assert results[0].check_name == "left_leg_check" # Name stays same
    assert results[0].is_within_tolerance is True
    
    # If we evaluate with side="left", it shouldn't mirror, checking left leg, failing.
    results = evaluate_pose(pose_def, landmarks, side="left")
    assert len(results) == 1
    assert results[0].is_within_tolerance is False
