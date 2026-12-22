# Testing report

Version 0.1.0, 22 December 2026.

## Automatic checks
| Check | Result |
|---|---|
| Python tests: posture engine, yoga scoring, history, older Python apps | 337 passed |
| Desk engine, simulated sessions | 18 of 18 |
| Camera goes off whenever it should | 14 of 14 |
| Sunfold's camera switch, Back, pause, end and sleep | 5 of 5 |

All four run on GitHub for every pull request.

## By hand
| Platform | Tested | Not tested |
|---|---|---|
| Mac, Apple silicon | Install from the disk image, start, close with nothing left running. Full sessions with drawn pictures on earlier builds. An earlier build with a real camera | Refusing the camera permission, sleep and wake, VoiceOver, voice by ear, battery, long sessions, a second Mac |
| Windows | Every program file is in the installer. The same screens and engine run on a Mac | **Everything on a real Windows computer:** installing, camera, reminders, the network block |
| Android | This release file starts on a virtual phone with Android 15 and opens the first questions. Whole practice, reminder and profile on an earlier build | A real phone |
| iPhone | Builds. Practice, log and large text in the simulator on an earlier build | A real iPhone |

## Problems found and fixed before release
- Sunfold for Windows could keep the camera on after it was switched off while still opening.
- Time asleep could count as sitting or practice.
- A slow start of the pose model could be taken for sleep.
- One lost camera frame restarted Keel's 30 seconds.
- A Tree Pose correction could lead the foot against the knee.

## Known defects
- Windows: a camera that keeps freezing can bring Keel's reminder a few seconds early.
- Windows: starting a new Keel session right after ending one can freeze the window for about 4 seconds.
- Two measurements past their limit at once count as two reminders.

## First tests to do on Windows
1. Install both apps, start them, allow the camera.
2. In Sunfold, press start with the camera and switch the camera off before it opens. The camera light must go off.
3. Let the computer sleep during a session. After waking, the app must be paused and the camera light off.
4. Time the first pose. It should start well within a minute.
5. Set a daily reminder two minutes ahead and close the app.
