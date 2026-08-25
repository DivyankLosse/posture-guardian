"""
Smoke test for PoseExtractor.
Opens the webcam, captures a few frames, and extracts landmarks to verify integration.
Intended for manual verification, not automated CI testing.
"""

import sys
import os
import cv2
import time

# Add the project root to sys.path so we can import src modules
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from src.pose.extractor import PoseExtractor

def main():
    print("Initializing webcam...")
    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        print("Error: Could not open webcam (index 0).")
        return

    # A valid .task model path is required for the new Tasks API.
    # In production this will be supplied via the main config.
    model_path = os.path.join("models", "pose_landmarker_lite.task")
    if not os.path.exists(model_path):
        print(f"Error: {model_path} not found. Please download it via:")
        print("wget -qO models/pose_landmarker_lite.task https://storage.googleapis.com/mediapipe-models/pose_landmarker/pose_landmarker_lite/float16/1/pose_landmarker_lite.task")
        return

    print("Initializing PoseExtractor...")
    extractor = PoseExtractor(model_path=model_path, min_visibility=0.5)
    
    print("\nCapturing frames (press Ctrl+C to stop)...\n")
    try:
        # Capture a fixed number of frames
        for i in range(5):
            ret, frame = cap.read()
            if not ret:
                print("Failed to grab frame from camera.")
                break
                
            pts = extractor.extract(frame)
            if pts:
                print(f"Frame {i+1}: Detected {len(pts)} landmarks. mid_shoulder: (x={pts['mid_shoulder'][0]:.2f}, y={pts['mid_shoulder'][1]:.2f})")
            else:
                print(f"Frame {i+1}: None - no person/low confidence detected")
                
            time.sleep(1)
            
    except KeyboardInterrupt:
        print("\nInterrupted by user.")
    finally:
        cap.release()
        extractor.close()
        print("\nCleaned up resources.")

if __name__ == "__main__":
    main()
