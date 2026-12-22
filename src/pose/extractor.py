"""
Pose extraction module.
Wraps Google MediaPipe to extract body landmarks from an image frame.

NOTE: This is the ONLY module in the codebase allowed to import mediapipe directly.
This enforces Clean Architecture by isolating external CV/ML dependencies to this 
single adapter layer, making it easy to swap pose backends later if needed.
"""

import logging
from dataclasses import dataclass
import cv2
import mediapipe as mp
from mediapipe.tasks import python
from mediapipe.tasks.python import vision
from typing import Optional, Tuple, Dict


@dataclass
class ExtractionResult:
    """Result of pose extraction including tracking status and per-landmark visibilities."""
    pts: Optional[dict[str, Tuple[float, float]]]
    status: str  # "ok" | "no_person" | "low_visibility" | "camera_error"
    visibilities: Dict[str, float]

# Map our required keys to MediaPipe pose landmark indices
# Standard MediaPipe holistic/pose indices:
REQUIRED_LANDMARKS = {
    "nose": 0,
    "left_ear": 7,
    "right_ear": 8,
    "left_shoulder": 11,
    "right_shoulder": 12,
}
OPTIONAL_LANDMARKS = {
    "left_hip": 23,
    "right_hip": 24,
}

def _process_landmarks_detailed(
    raw_landmarks_list, min_visibility: float
) -> Tuple[Optional[dict[str, Tuple[float, float]]], str, Dict[str, float]]:
    """
    Takes a single detected pose landmark list from MediaPipe Tasks API, does the visibility check,
    and computes the necessary midpoints along with per-landmark visibilities.
    """
    pts = {}
    visibilities: Dict[str, float] = {}

    for name, idx in REQUIRED_LANDMARKS.items():
        lm = raw_landmarks_list[idx]
        visibilities[name] = float(lm.visibility)
        if lm.visibility < min_visibility:
            return None, "low_visibility", visibilities
        pts[name] = (lm.x, lm.y)

    for name, idx in OPTIONAL_LANDMARKS.items():
        lm = raw_landmarks_list[idx]
        visibilities[name] = float(lm.visibility)
        if lm.visibility >= min_visibility:
            pts[name] = (lm.x, lm.y)

    pts["mid_shoulder"] = (
        (pts["left_shoulder"][0] + pts["right_shoulder"][0]) / 2.0,
        (pts["left_shoulder"][1] + pts["right_shoulder"][1]) / 2.0,
    )
    pts["mid_ear"] = (
        (pts["left_ear"][0] + pts["right_ear"][0]) / 2.0,
        (pts["left_ear"][1] + pts["right_ear"][1]) / 2.0,
    )

    if "left_hip" in pts and "right_hip" in pts:
        pts["mid_hip"] = (
            (pts["left_hip"][0] + pts["right_hip"][0]) / 2.0,
            (pts["left_hip"][1] + pts["right_hip"][1]) / 2.0,
        )

    return pts, "ok", visibilities


def _process_landmarks(raw_landmarks_list, min_visibility: float) -> Optional[dict[str, Tuple[float, float]]]:
    """
    Takes a single detected pose landmark list from MediaPipe Tasks API, does the visibility check,
    and computes the necessary midpoints.
    
    Visibility check: if visibility >= min_visibility, it passes.
    """
    pts, _, _ = _process_landmarks_detailed(raw_landmarks_list, min_visibility)
    return pts


class PoseExtractor:
    def __init__(self, model_path: str, min_visibility: float = 0.5):
        self.min_visibility = min_visibility
        try:
            # We use the newer mediapipe.tasks interface because the legacy mp.solutions 
            # API is not available in the currently installed version of mediapipe (0.10.35).
            base_options = python.BaseOptions(model_asset_path=model_path)
            options = vision.PoseLandmarkerOptions(
                base_options=base_options,
                output_segmentation_masks=False,
                num_poses=1
            )
            self.detector = vision.PoseLandmarker.create_from_options(options)
        except Exception as e:
            logging.error(f"Failed to initialize MediaPipe Pose Landmarker: {e}")
            self.detector = None

    def extract_with_status(self, frame) -> ExtractionResult:
        """
        Extracts landmarks from an unmirrored BGR frame and returns an ExtractionResult
        containing pts (or None), tracking status ('ok' | 'no_person' | 'low_visibility' | 'camera_error'),
        and per-landmark visibilities.
        """
        if self.detector is None:
            return ExtractionResult(pts=None, status="camera_error", visibilities={})

        try:
            rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb_frame)
            results = self.detector.detect(mp_image)

            if not results.pose_landmarks:
                return ExtractionResult(pts=None, status="no_person", visibilities={})

            pts, status, visibilities = _process_landmarks_detailed(
                results.pose_landmarks[0], self.min_visibility
            )
            return ExtractionResult(pts=pts, status=status, visibilities=visibilities)
        except Exception as e:
            logging.error(f"Error during pose extraction: {e}")
            return ExtractionResult(pts=None, status="camera_error", visibilities={})

    def extract(self, frame) -> Optional[dict[str, Tuple[float, float]]]:
        """
        Takes an image frame (BGR numpy array) and returns a dictionary of extracted landmarks.
        Returns None if no person is detected or visibility of REQUIRED landmarks is too low.
        Note: Hips (left_hip, right_hip, mid_hip) are OPTIONAL and may be absent from the 
        returned dictionary if not clearly visible in the frame (e.g. typical laptop webcam).
        """
        return self.extract_with_status(frame).pts

    def close(self) -> None:
        """Releases MediaPipe resources."""
        if self.detector:
            self.detector.close()
