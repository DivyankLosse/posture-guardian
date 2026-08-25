import logging
import cv2
import mediapipe as mp
from mediapipe.tasks import python
from mediapipe.tasks.python import vision
from typing import Optional, Tuple, Dict, List

logger = logging.getLogger(__name__)

FULL_BODY_LANDMARKS = {
    "nose": 0,
    "left_shoulder": 11, "right_shoulder": 12,
    "left_elbow": 13, "right_elbow": 14,
    "left_wrist": 15, "right_wrist": 16,
    "left_hip": 23, "right_hip": 24,
    "left_knee": 25, "right_knee": 26,
    "left_ankle": 27, "right_ankle": 28,
    "left_heel": 29, "right_heel": 30,
    "left_foot_index": 31, "right_foot_index": 32,
}

def _process_landmarks(raw_landmarks_list, min_visibility: float) -> dict:
    """
    Pure function to filter landmarks by visibility and compute midpoints.
    Returns a dictionary of visible landmarks.
    """
    pts = {}
    
    for name, idx in FULL_BODY_LANDMARKS.items():
        lm = raw_landmarks_list[idx]
        if lm.visibility >= min_visibility:
            pts[name] = (lm.x, lm.y)
            
    if "left_shoulder" in pts and "right_shoulder" in pts:
        pts["mid_shoulder"] = (
            (pts["left_shoulder"][0] + pts["right_shoulder"][0]) / 2.0,
            (pts["left_shoulder"][1] + pts["right_shoulder"][1]) / 2.0
        )
        
    if "left_hip" in pts and "right_hip" in pts:
        pts["mid_hip"] = (
            (pts["left_hip"][0] + pts["right_hip"][0]) / 2.0,
            (pts["left_hip"][1] + pts["right_hip"][1]) / 2.0
        )
        
    return pts

def check_required_landmarks(landmarks: dict, required_landmarks: list[str]) -> tuple[bool, list[str]]:
    """
    Checks if all required_landmarks are present in landmarks.
    Returns (all_present: bool, missing: list[str]).
    """
    missing = [req for req in required_landmarks if req not in landmarks]
    return len(missing) == 0, missing

class FullBodyExtractor:
    def __init__(self, model_path: str, min_visibility: float = 0.5):
        self.min_visibility = min_visibility
        try:
            base_options = python.BaseOptions(model_asset_path=model_path)
            options = vision.PoseLandmarkerOptions(
                base_options=base_options,
                output_segmentation_masks=False,
                num_poses=1
            )
            self.detector = vision.PoseLandmarker.create_from_options(options)
        except Exception as e:
            logger.error(f"Failed to initialize MediaPipe Pose Landmarker: {e}")
            self.detector = None

    def extract(self, frame) -> dict:
        """
        Runs MediaPipe on frame, converts BGR->RGB, calls detector.detect(), 
        and passes results to _process_landmarks(). 
        Returns an empty dict if no pose is detected or if initialization failed.
        """
        if self.detector is None:
            return {}
            
        try:
            rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb_frame)
            results = self.detector.detect(mp_image)
            
            if not results.pose_landmarks:
                return {}
                
            return _process_landmarks(results.pose_landmarks[0], self.min_visibility)
        except Exception as e:
            logger.error(f"Error during pose extraction: {e}")
            return {}

    def close(self) -> None:
        """Releases MediaPipe resources."""
        if self.detector:
            self.detector.close()
