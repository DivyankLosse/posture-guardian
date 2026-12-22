# Sunfold on the phone: interactive prototype

Open `index.html`, or `index-standalone.html` (images embedded, kept out of git). Built by `python3 build.py` from `index.src.html`, `app.css`, `app.js` and `../round-4/landscape.js`. On a phone-sized screen the frame disappears and the app fills the display; "Test controls" opens the panel.

Sample data. The camera is a drawn silhouette, voice control is a row of buttons, and nothing is recorded. Liquid Glass is simulated with CSS. Not tested on a phone, in an emulator or at practice distance.

## Decisions shown

- The sun is one element through every screen. In practice it becomes the hold timer. The ring turns dashed when the timer is waiting, so the state does not depend on colour.
- One large thing at a time: seconds left, or a two to four word cue. The full sentence is spoken and shown small. On a 390 pt wide iPhone the numerals are about 20 mm tall, the cue capitals about 7 mm (8 mm sideways), the sentence about 2 mm. These are calculated and have not been checked from a mat.
- The session picks one phone position for all its poses. A sideways phone on the floor is proposed for today's three. This has not been tried with a real phone, so "It can stay there for all of today's poses" is unproven.
- Automatic start needs 1.2 s with the whole body in view, then counts down from five. Leaving the frame cancels it. One tap starts a ten second countdown instead.
- Practice works without the camera, timed only.
- Camera view: three sizes, four corners, drag or arrow keys, or swap it with the instructor.
- Pose changes are cuts and fades. No movement between poses is shown, because none has been verified.
- iOS uses glass on floating controls only. Android uses solid tonal surfaces and its own navigation bar, sheet and segmented control.

## Platform limits

- iOS does not allow the camera in the background (Apple, `videoDeviceNotAvailableInBackground`). A locked phone therefore shows "Practice paused". Only camera-free sessions, such as breathing, can run a live lock-screen timer. The breathing session is a proposal: no backend has it, and its wording needs a teacher.
- Voice control appears only where the phone can recognise speech itself. Running microphone, camera and spoken guidance together still needs testing on devices.
- Haptics are for when the phone is in the hand. They cannot guide someone on a mat.

## Data for the app

- Holds, check labels and full sentences come from `yoga/poses/pose_library.yaml`. Short cues, placement advice and the front-view hints are new wording. Stand height is an estimate.
- Tree's raised-foot cue is left out until a teacher settles the wording.
- Body points on the silhouettes were measured on the drawings for display. They are not scoring data.
