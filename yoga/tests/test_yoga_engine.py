import pytest
from yoga.orchestrator.yoga_engine import YogaSessionEngine, FrameStatus, YogaFrameResult
from yoga.models.pose_definition import PoseDefinition, PoseCheck, CheckResult

class FakeExtractor:
    def __init__(self):
        self.extracted_landmarks = {}
        self.extract_called = False
        self.close_called = False

    def extract(self, frame):
        self.extract_called = True
        return self.extracted_landmarks

    def close(self):
        self.close_called = True

@pytest.fixture
def fake_extractor():
    return FakeExtractor()

@pytest.fixture
def dummy_pose():
    return PoseDefinition(
        pose_id="dummy_pose",
        display_name="Dummy Pose",
        reference_image="dummy.jpg",
        difficulty="beginner",
        required_landmarks=["left_shoulder", "right_shoulder", "left_elbow"],
        checks=[
            PoseCheck(
                name="Elbow Angle",
                check_type="angle",
                points=["left_shoulder", "left_elbow", "right_shoulder"],
                target_degrees=90.0,
                tolerance_degrees=10.0
            )
        ]
    )

@pytest.fixture
def pose_library(dummy_pose):
    return {"dummy_pose": dummy_pose}

def test_no_pose_selected(pose_library, fake_extractor):
    engine = YogaSessionEngine(pose_library, fake_extractor)
    result = engine.process_frame("dummy_frame")
    
    assert result.status == FrameStatus.NO_POSE_SELECTED
    assert not fake_extractor.extract_called

def test_no_person_detected(pose_library, fake_extractor):
    engine = YogaSessionEngine(pose_library, fake_extractor)
    engine.select_pose("dummy_pose")
    fake_extractor.extracted_landmarks = {}
    
    result = engine.process_frame("dummy_frame")
    assert result.status == FrameStatus.NO_PERSON_DETECTED

def test_missing_landmarks(pose_library, fake_extractor):
    engine = YogaSessionEngine(pose_library, fake_extractor)
    engine.select_pose("dummy_pose")
    # missing left_elbow
    fake_extractor.extracted_landmarks = {
        "left_shoulder": (0.0, 0.0),
        "right_shoulder": (1.0, 0.0)
    }
    
    result = engine.process_frame("dummy_frame")
    assert result.status == FrameStatus.MISSING_LANDMARKS
    assert "left_elbow" in result.missing_landmarks
    assert result.landmarks == fake_extractor.extracted_landmarks

def test_ok_path(pose_library, fake_extractor):
    engine = YogaSessionEngine(pose_library, fake_extractor)
    engine.select_pose("dummy_pose")
    fake_extractor.extracted_landmarks = {
        "left_shoulder": (0.0, 1.0),
        "left_elbow": (0.0, 0.0), # vertex at origin
        "right_shoulder": (1.0, 0.0)
    } # Angle is 90 degrees
    
    result = engine.process_frame("dummy_frame")
    assert result.status == FrameStatus.OK
    assert len(result.check_results) == 1
    assert result.check_results[0].check_name == "Elbow Angle"
    assert result.check_results[0].is_within_tolerance is True
    assert result.check_results[0].measured_value == 90.0
    assert result.landmarks == fake_extractor.extracted_landmarks

def test_select_pose_unknown(pose_library, fake_extractor):
    engine = YogaSessionEngine(pose_library, fake_extractor)
    with pytest.raises(ValueError, match="Unknown pose: bad_pose"):
        engine.select_pose("bad_pose")

def test_select_pose_switching(pose_library, fake_extractor, dummy_pose):
    # Add another pose
    pose_2 = PoseDefinition(
        pose_id="pose_2",
        display_name="Pose 2",
        reference_image="p2.jpg",
        difficulty="beginner",
        required_landmarks=["nose"],
        checks=[]
    )
    pose_library["pose_2"] = pose_2
    
    engine = YogaSessionEngine(pose_library, fake_extractor)
    engine.select_pose("dummy_pose")
    assert engine.active_pose_id == "dummy_pose"
    
    engine.select_pose("pose_2")
    assert engine.active_pose_id == "pose_2"
    
    # Send landmarks that satisfy pose_2 but not dummy_pose
    fake_extractor.extracted_landmarks = {"nose": (0.5, 0.5)}
    result = engine.process_frame("dummy_frame")
    
    # Should be OK because it uses pose_2's required landmarks
    assert result.status == FrameStatus.OK

def test_close_calls_extractor_close(pose_library, fake_extractor):
    engine = YogaSessionEngine(pose_library, fake_extractor)
    engine.close()
    assert fake_extractor.close_called is True

def test_yoga_engine_with_side_rule(fake_extractor):
    # Setup pose library with a sided pose
    sided_pose = PoseDefinition(
        pose_id="sided_pose",
        display_name="Sided Pose",
        reference_image="img.jpg",
        difficulty="beginner",
        required_landmarks=["left_hip", "left_knee", "left_ankle"],
        side_rule="lower_ankle",
        checks=[]
    )
    pose_library = {"sided_pose": sided_pose}
    engine = YogaSessionEngine(pose_library, fake_extractor)
    engine.select_pose("sided_pose")
    
    # 1. Provide landmarks where RIGHT ankle is lower (larger y).
    # This resolves side="right".
    # Since side="right", required_landmarks are mirrored to right_hip, right_knee, right_ankle.
    # So we must provide right_hip, right_knee, right_ankle, and we must provide left_ankle, right_ankle, mid_shoulder, mid_hip for the side rule itself to work!
    fake_extractor.extracted_landmarks = {
        "left_ankle": (0, 0.5),
        "right_ankle": (0, 0.9), # lower -> side=right
        "mid_shoulder": (0, 0.2),
        "mid_hip": (0, 0.4), # torso=0.2 -> margin = 0.4/0.2 = 2.0 > 0.1
        # Now provide the required mirrored landmarks
        "right_hip": (0, 0),
        "right_knee": (0, 0),
        # right_ankle already provided
    }
    
    # First frame establishes side
    result = engine.process_frame("dummy")
    assert result.status == FrameStatus.OK
    assert result.detected_side == "right"
    
    # 2. What if we provide left_hip instead of right_hip? It should report missing right_hip because side is still right.
    fake_extractor.extracted_landmarks = {
        "left_ankle": (0, 0.5),
        "right_ankle": (0, 0.9), # lower -> side=right
        "mid_shoulder": (0, 0.2),
        "mid_hip": (0, 0.4),
        "left_hip": (0, 0), # missing right_hip and right_knee
    }
    
    result = engine.process_frame("dummy")
    assert result.status == FrameStatus.MISSING_LANDMARKS
    assert result.detected_side == "right"
    assert "right_hip" in result.missing_landmarks
    assert "right_knee" in result.missing_landmarks
