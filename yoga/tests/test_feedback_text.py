import pytest
from common.theme import SAGE, CLAY
from yoga.ui.yoga_mode_window import (
    humanize,
    join_humanized,
    format_reading,
    lerp_hex,
    build_primary_line,
    compute_bar_color,
    build_check_rows,
    NEUTRAL_BAR,
    SAGE_RGB,
    CLAY_RGB,
    friendly_missing_parts
)
from yoga.orchestrator.yoga_engine import YogaFrameResult, FrameStatus
from yoga.models.pose_definition import PoseDefinition, CheckResult

def test_resolve_reference_image_real_poses():
    """Every pose in the shipped library must resolve to a file that exists."""
    import os
    from yoga.ui.yoga_mode_window import resolve_reference_image_path
    from yoga.poses.loader import load_pose_library

    here = os.path.dirname(os.path.abspath(__file__))
    library = load_pose_library(os.path.join(here, "..", "poses", "pose_library.yaml"))
    assert library
    for pose in library.values():
        resolved = resolve_reference_image_path(pose.reference_image)
        assert resolved is not None, f"{pose.pose_id} reference image did not resolve"
        assert os.path.exists(resolved)


def test_resolve_reference_image_missing_and_empty():
    from yoga.ui.yoga_mode_window import resolve_reference_image_path

    assert resolve_reference_image_path("images/does_not_exist.svg") is None
    assert resolve_reference_image_path("") is None
    assert resolve_reference_image_path(None) is None


def test_join_humanized_one():
    assert join_humanized(["left_ankle"]) == "left ankle"

def test_join_humanized_two():
    assert join_humanized(["left_ankle", "right_ankle"]) == "left ankle and right ankle"

def test_join_humanized_three():
    assert join_humanized(["left_ankle", "right_ankle", "left_knee"]) == "left ankle, right ankle and left knee"

def test_format_reading_angle():
    assert format_reading("angle", 177.4) == "177°"

def test_format_reading_relative_height():
    assert format_reading("relative_height", 0.12) == ""

def test_build_primary_line_no_person():
    result = YogaFrameResult(status=FrameStatus.NO_PERSON_DETECTED)
    assert build_primary_line(result, None) == "Step into frame to begin."

def test_build_primary_line_missing_landmarks():
    result = YogaFrameResult(status=FrameStatus.MISSING_LANDMARKS, missing_landmarks=["left_ankle", "right_ankle"])
    assert build_primary_line(result, None) == "Move back a little — I can't see your feet."

def test_friendly_missing_parts():
    assert friendly_missing_parts(["left_ankle", "right_ankle"]) == "feet"
    assert friendly_missing_parts(["left_ankle", "left_knee"]) == "feet and knees"
    assert friendly_missing_parts(["left_ankle", "right_ankle", "left_knee", "left_wrist"]) == "feet, knees and hands"
    assert friendly_missing_parts(["unrecognized_bone"]) == "unrecognized bone"

def test_build_check_rows_uses_label():
    from yoga.models.pose_definition import PoseCheck
    pose_def = PoseDefinition(
        pose_id="test",
        display_name="Test",
        reference_image="img.jpg",
        difficulty="beginner",
        required_landmarks=[],
        checks=[
            PoseCheck(name="c1", check_type="angle", points=["a","b","c"], label="Custom Label"),
            PoseCheck(name="c2", check_type="angle", points=["a","b","c"], label=None),
        ]
    )
    result = YogaFrameResult(
        status=FrameStatus.OK,
        check_results=[
            CheckResult(check_name="c1", is_within_tolerance=True, measured_value=1.0, feedback_message=None),
            CheckResult(check_name="c2", is_within_tolerance=True, measured_value=2.0, feedback_message=None),
        ]
    )
    rows = build_check_rows(result, pose_def)
    assert rows[0]["label"] == "Custom Label"
    assert rows[1]["label"] == "c2"

def test_build_primary_line_ok_failing_check():
    result = YogaFrameResult(
        status=FrameStatus.OK,
        check_results=[
            CheckResult(
                check_name="some_check",
                is_within_tolerance=False,
                measured_value=0.0,
                feedback_message="Keep your back straight."
            )
        ]
    )
    assert build_primary_line(result, None) == "Keep your back straight."

def test_build_primary_line_ok_passing_all():
    result = YogaFrameResult(
        status=FrameStatus.OK,
        check_results=[
            CheckResult(
                check_name="some_check",
                is_within_tolerance=True,
                measured_value=0.0,
                feedback_message=None
            )
        ]
    )
    pose_def = PoseDefinition(
        pose_id="test",
        display_name="Mountain Pose (Tadasana)",
        reference_image="img.jpg",
        difficulty="beginner",
        required_landmarks=[],
        checks=[]
    )
    assert build_primary_line(result, pose_def) == "Mountain Pose. Hold steady."

def test_compute_bar_color_empty():
    result = YogaFrameResult(status=FrameStatus.OK)
    assert compute_bar_color(result) == NEUTRAL_BAR

def test_compute_bar_color_all_passing():
    result = YogaFrameResult(
        status=FrameStatus.OK,
        check_results=[
            CheckResult(
                check_name="some_check",
                is_within_tolerance=True,
                measured_value=0.0,
                feedback_message=None
            )
        ]
    )
    assert compute_bar_color(result) == SAGE

def test_compute_bar_color_all_failing():
    result = YogaFrameResult(
        status=FrameStatus.OK,
        check_results=[
            CheckResult(
                check_name="some_check",
                is_within_tolerance=False,
                measured_value=0.0,
                feedback_message=None
            )
        ]
    )
    assert compute_bar_color(result) == CLAY

def test_lerp_hex():
    r = round(CLAY_RGB[0] + (SAGE_RGB[0] - CLAY_RGB[0]) * 0.5)
    g = round(CLAY_RGB[1] + (SAGE_RGB[1] - CLAY_RGB[1]) * 0.5)
    b = round(CLAY_RGB[2] + (SAGE_RGB[2] - CLAY_RGB[2]) * 0.5)
    expected = f"#{r:02X}{g:02X}{b:02X}"
    assert lerp_hex(CLAY_RGB, SAGE_RGB, 0.5) == expected

def test_format_duration():
    from yoga.ui.yoga_mode_window import format_duration
    assert format_duration(0) == "0:00"
    assert format_duration(9.4) == "0:09"
    assert format_duration(65) == "1:05"
    assert format_duration(-3) == "0:00"

def test_build_timer_line():
    from yoga.ui.yoga_mode_window import build_timer_line
    assert build_timer_line(12, 30, paused=False, complete=False) == "Hold 0:12 / 0:30"
    assert build_timer_line(12, 30, paused=True, complete=False) == "Hold 0:12 / 0:30 — paused"
    assert build_timer_line(30, 30, paused=False, complete=True) == "Held 0:30. Well done."

def test_build_primary_line_no_person_with_setup_hint():
    result = YogaFrameResult(status=FrameStatus.NO_PERSON_DETECTED)
    pose_def = PoseDefinition(
        pose_id="test",
        display_name="Test",
        reference_image="img.jpg",
        difficulty="beginner",
        required_landmarks=[],
        checks=[],
        setup_hint="Turn sideways."
    )
    assert build_primary_line(result, pose_def) == "Turn sideways."

def test_build_primary_line_no_person_without_setup_hint():
    result = YogaFrameResult(status=FrameStatus.NO_PERSON_DETECTED)
    pose_def = PoseDefinition(
        pose_id="test",
        display_name="Test",
        reference_image="img.jpg",
        difficulty="beginner",
        required_landmarks=[],
        checks=[],
        setup_hint=None
    )
    assert build_primary_line(result, pose_def) == "Step into frame to begin."
