"""
Debug script for PoseExtractor.
Opens the webcam, captures a single frame, saves it to disk, and prints full raw MediaPipe results.
"""

import sys
import os
import cv2
import mediapipe as mp
from mediapipe.tasks import python
from mediapipe.tasks.python import vision

# Map our required keys to MediaPipe pose landmark indices
MP_LANDMARK_MAP = {
    "nose": 0,
    "left_ear": 7,
    "right_ear": 8,
    "left_shoulder": 11,
    "right_shoulder": 12,
    "left_hip": 23,
    "right_hip": 24
}

def main():
    print("Initializing webcam...")
    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        print("Error: Could not open webcam (index 0).")
        return

    # A valid .task model path is required for the new Tasks API.
    model_path = os.path.join("models", "pose_landmarker_lite.task")
    if not os.path.exists(model_path):
        print(f"Error: {model_path} not found.")
        return

    print("Initializing raw MediaPipe Landmarker...")
    base_options = python.BaseOptions(model_asset_path=model_path)
    options = vision.PoseLandmarkerOptions(
        base_options=base_options,
        output_segmentation_masks=False,
        num_poses=1
    )
    detector = vision.PoseLandmarker.create_from_options(options)
    
    print("\nCapturing 1 frame for debugging...\n")
    # Sometimes first frame is blank/dark, read a few frames to warm up camera
    for _ in range(5):
        cap.read()
        
    ret, frame = cap.read()
    if not ret:
        print("Failed to grab frame from camera.")
        return
        
    debug_image_path = "debug_frame.jpg"
    cv2.imwrite(debug_image_path, frame)
    print(f"Saved raw frame to {debug_image_path}")

    rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb_frame)
    results = detector.detect(mp_image)
    
    if not results.pose_landmarks:
        print("DEBUG: results.pose_landmarks is empty. No person detected by MediaPipe.")
    else:
        print("DEBUG: Person detected! Raw landmarks count:", len(results.pose_landmarks[0]))
        print("--- Visibility & Coordinates for Required Landmarks ---")
        landmarks = results.pose_landmarks[0]
        for name, idx in MP_LANDMARK_MAP.items():
            if idx < len(landmarks):
                lm = landmarks[idx]
                print(f"{name:15s} (idx {idx:2d}): vis={lm.visibility:.4f}, x={lm.x:.4f}, y={lm.y:.4f}, z={lm.z:.4f}")
            else:
                print(f"{name:15s} (idx {idx:2d}): OUT OF BOUNDS")
                
    cap.release()
    detector.close()

if __name__ == "__main__":
    main()
