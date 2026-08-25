from enum import Enum
from dataclasses import dataclass, field
from typing import Optional

from yoga.models.pose_definition import PoseDefinition, CheckResult
from yoga.pose_extraction.full_body_extractor import check_required_landmarks
from yoga.scoring.evaluator import evaluate_pose
from yoga.scoring.side_rules import StickySideResolver, mirror_landmark_name

class FrameStatus(str, Enum):
    NO_POSE_SELECTED = "NO_POSE_SELECTED"
    NO_PERSON_DETECTED = "NO_PERSON_DETECTED"
    MISSING_LANDMARKS = "MISSING_LANDMARKS"
    OK = "OK"

@dataclass
class YogaFrameResult:
    status: FrameStatus
    landmarks: dict = field(default_factory=dict)
    missing_landmarks: list[str] = field(default_factory=list)
    check_results: list[CheckResult] = field(default_factory=list)
    detected_side: Optional[str] = None

class YogaSessionEngine:
    def __init__(self, pose_library: dict[str, PoseDefinition], extractor):
        self.pose_library = pose_library
        self._extractor = extractor
        self._active_pose_id: Optional[str] = None
        self._side_resolver: Optional[StickySideResolver] = None

    def select_pose(self, pose_name: str) -> None:
        if pose_name not in self.pose_library:
            raise ValueError(f"Unknown pose: {pose_name}")
        self._active_pose_id = pose_name
        
        pose_def = self.pose_library[self._active_pose_id]
        if pose_def.side_rule is not None:
            self._side_resolver = StickySideResolver(pose_def.side_rule)
        else:
            self._side_resolver = None

    def clear_pose(self) -> None:
        self._active_pose_id = None
        self._side_resolver = None

    @property
    def active_pose_id(self) -> Optional[str]:
        return self._active_pose_id

    def process_frame(self, frame) -> YogaFrameResult:
        if self._active_pose_id is None:
            return YogaFrameResult(status=FrameStatus.NO_POSE_SELECTED)
            
        landmarks = self._extractor.extract(frame)
        if not landmarks:
            return YogaFrameResult(status=FrameStatus.NO_PERSON_DETECTED)
            
        pose_def = self.pose_library[self._active_pose_id]
        
        side = None
        if self._side_resolver is not None:
            side = self._side_resolver.resolve(landmarks)
            
        req_landmarks = pose_def.required_landmarks
        if side == "right":
            req_landmarks = [mirror_landmark_name(lm) for lm in pose_def.required_landmarks]
        
        all_present, missing = check_required_landmarks(landmarks, req_landmarks)
        if not all_present:
            return YogaFrameResult(
                status=FrameStatus.MISSING_LANDMARKS,
                landmarks=landmarks,
                missing_landmarks=missing,
                detected_side=side
            )
            
        check_results = evaluate_pose(pose_def, landmarks, side=side)
        return YogaFrameResult(
            status=FrameStatus.OK,
            landmarks=landmarks,
            check_results=check_results,
            detected_side=side
        )

    def close(self) -> None:
        # The extractor is supplied lazily -- Align builds it only when
        # practice starts -- so closing a session that never ran must be a
        # no-op rather than an AttributeError on the way out.
        if self._extractor is not None:
            self._extractor.close()
