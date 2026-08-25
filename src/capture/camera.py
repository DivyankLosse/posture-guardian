"""
Camera interaction module.
Handles initialization, reading frames, and releasing the webcam.
"""

import cv2
import numpy as np
from typing import Optional

class CameraCapture:
    def __init__(self, camera_index: int = 0, target_fps: int = 15):
        self.camera_index = camera_index
        self.target_fps = target_fps
        self._cap = None

    def open(self):
        """Opens the camera. Raises exception if failed."""
        if self._cap is not None:
            return
        
        self._cap = cv2.VideoCapture(self.camera_index)
        if not self._cap.isOpened():
            raise RuntimeError(f"Failed to open camera with index {self.camera_index}")
            
        # Note: Do NOT attempt to set cv2.CAP_PROP_FPS here.
        # On Windows (MSMF backend), setting CAP_PROP_FPS can break the capture
        # stream completely, causing all read() calls to return False/None.
        # FPS should be enforced by the caller's loop timing, not the backend.

    def read_frame(self) -> Optional[np.ndarray]:
        """Reads a single frame from the camera."""
        if self._cap is None or not self._cap.isOpened():
            return None
            
        ret, frame = self._cap.read()
        if not ret:
            return None
            
        return frame

    def release(self):
        """Releases the camera resource."""
        if self._cap is not None:
            self._cap.release()
            self._cap = None
