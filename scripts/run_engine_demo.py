import time
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from src.orchestrator.engine import PostureGuardianEngine
from src.events.emitter import PostureAlertEvent

def handle_alert(event: PostureAlertEvent):
    """Simple callback to print alerts."""
    print(f"\n{'='*50}")
    print(f"ALERT: {event.deviation_type.upper()}")
    print(f"Message: {event.message}")
    print(f"Sustained for: {event.duration_seconds:.1f}s | Severity: {event.severity:.2f}")
    print(f"{'='*50}\n")

def main():
    config_path = os.path.join("config", "config.yaml")
    model_path = os.path.join("models", "pose_landmarker_lite.task")
    session_output = "session_stats.json"

    print("Initializing Posture Guardian Engine...")
    engine = PostureGuardianEngine(
        config_path=config_path,
        model_path=model_path,
        session_output_path=session_output
    )
    
    engine.register_alert_callback(handle_alert)
    
    # Target FPS controls our loop sleep time
    target_fps = engine._config.get("target_fps", 15)
    sleep_time = 1.0 / target_fps
    
    print("Starting calibration...")
    try:
        engine.start_calibration()
    except Exception as e:
        print(f"Failed to start calibration: {e}")
        return

    print("Stand straight for the camera! Calibrating...")

    try:
        while True:
            current_time = time.time()
            result = engine.process_frame(current_time)
            
            if result.get("error") == "camera_unresponsive":
                print("Camera appears unresponsive - check that no other application is using the webcam, then restart")
                break
                
            state = result.get("state")
            if state == "IDLE":
                if result.get("calibration_failed"):
                    print("Calibration failed. Trying again...")
                    engine.start_calibration()
            elif state == "CALIBRATING":
                print("Calibrating... please hold still.")
            elif state == "RUNNING":
                if result.get("calibration_complete"):
                    print(f"Calibration complete! Baseline: {result.get('baseline')}")
                    
                if result.get("tracking_lost"):
                    print("Tracking lost. No person detected or camera failed.")
                elif "scores" in result:
                    scores = result["scores"]
                    # Print a condensed overview of what's happening
                    status_strs = []
                    for k, v in scores.items():
                        if v.is_flagged:
                            status_strs.append(f"{k}: FLAGGED({v.measured_value:.1f})")
                        else:
                            status_strs.append(f"{k}: OK")
                    print(" | ".join(status_strs))
            
            # Simple sleep to roughly match target_fps
            elapsed = time.time() - current_time
            if elapsed < sleep_time:
                time.sleep(sleep_time - elapsed)

    except KeyboardInterrupt:
        print("\nCtrl+C detected. Shutting down engine...")
    finally:
        engine.stop()
        print(f"Engine stopped cleanly. Session saved to {session_output}")

if __name__ == "__main__":
    main()
