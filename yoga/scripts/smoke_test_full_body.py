import cv2
import os
import sys

# Add project root to sys.path
current_dir = os.path.dirname(os.path.abspath(__file__))
project_root = os.path.abspath(os.path.join(current_dir, "..", ".."))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from yoga.pose_extraction.full_body_extractor import FullBodyExtractor

def main():
    model_path = os.path.join(project_root, "models", "pose_landmarker_lite.task")
    if not os.path.exists(model_path):
        print(f"Model not found at {model_path}. Please download it first.")
        return

    print("Initializing extractor...")
    extractor = FullBodyExtractor(model_path=model_path, min_visibility=0.3)

    print("Opening webcam...")
    cap = cv2.VideoCapture(0)
    
    if not cap.isOpened():
        print("Cannot open webcam")
        return
        
    print("Press 'q' to quit.")

    while True:
        ret, frame = cap.read()
        if not ret:
            print("Failed to grab frame")
            break
            
        landmarks = extractor.extract(frame)
        
        if not landmarks:
            print("No person detected")
        else:
            print(f"Detected {len(landmarks)} landmarks: {', '.join(landmarks.keys())}")
            
        # Draw some feedback on the frame
        if landmarks:
            for name, (x, y) in landmarks.items():
                h, w, _ = frame.shape
                px, py = int(x * w), int(y * h)
                cv2.circle(frame, (px, py), 5, (0, 255, 0), -1)
                
        cv2.imshow("Smoke Test - Full Body Extractor (Press Q to quit)", frame)
        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

    cap.release()
    cv2.destroyAllWindows()
    extractor.close()

if __name__ == "__main__":
    main()
