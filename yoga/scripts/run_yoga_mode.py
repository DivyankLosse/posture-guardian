import os
import sys

current_dir = os.path.dirname(os.path.abspath(__file__))
project_root = os.path.abspath(os.path.join(current_dir, "..", ".."))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from PySide6.QtWidgets import QApplication
from yoga.ui.yoga_mode_window import YogaModeWindow
from yoga.poses.loader import load_pose_library
from yoga.pose_extraction.full_body_extractor import FullBodyExtractor

def main():
    yaml_path = os.path.join(project_root, "yoga", "poses", "pose_library.yaml")
    if not os.path.exists(yaml_path):
        print(f"Pose library not found at {yaml_path}")
        return
        
    pose_library = load_pose_library(yaml_path)
    
    model_path = os.path.join(project_root, "models", "pose_landmarker_lite.task")
    if not os.path.exists(model_path):
        print(f"Model not found at {model_path}. Please download it first.")
        return
        
    print("Initializing extractor...")
    extractor = FullBodyExtractor(model_path=model_path, min_visibility=0.3)
    
    print("Starting Yoga Mode UI...")
    app = QApplication(sys.argv)
    
    window = YogaModeWindow(pose_library=pose_library, extractor=extractor)
    window.returned_to_menu.connect(window.close)
    window.show()

    sys.exit(app.exec())

if __name__ == "__main__":
    main()
