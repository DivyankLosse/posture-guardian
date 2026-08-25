# Posture Guardian Client

This is the desktop client for the Posture Guardian Engine. 

## Architecture
The client will eventually import and drive the core engine (`src/`), providing a visual interface for posture monitoring. However, it does not reimplement any detection logic—it merely consumes events and manages the UI.

## Client Status
**All Milestones Complete (1-4):**
- **Frameless UI**: Implements a floating, draggable, always-on-top widget with position persistence across sessions.
- **Webcam Preview**: Shows a live, cropped circular webcam feed inside the widget.
- **Engine Integration**: Fully drives the `src/` core engine via a `SharedCameraAdapter` to share a single camera handle safely.
- **Mood Ring**: Dynamic border color reflecting real posture state (Calibrating, Good, Warning, Bad, Tracking Lost, Error).
- **Notifications**: Sarcastic OS-level toast notifications on sustained bad posture, triggered by the engine's `PostureAlertEvent`.
## Running the Client
Install dependencies:
```bash
pip install -r requirements.txt
```
Run the application:
```bash
python main.py
```
