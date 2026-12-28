# Testing report

Version 0.2.0, 28 December 2026.

## Automatic checks
| Check | Result |
|---|---|
| Python tests: posture engine, yoga scoring, history, older Python apps | 370 passed |
| Desk engine, simulated sessions | 18 of 18 |
| Camera goes off whenever it should | 14 of 14 |
| Sunfold's camera switch, Back, pause, end and sleep | 9 of 9 |
| Trial, key, sensitivity and sessions in Care Up for Windows, with a made-up engine | 6 of 6 |
| Trial and key, Sunfold for Windows | 7 of 7 |
| Trial, key and closing the helper, Mac | 6 of 6, run on the Mac only |

All of these except the last run on GitHub for every pull request.

## By hand
| Platform | Tested | Not tested |
|---|---|---|
| Mac, Apple silicon | Install from the disk image, start, close with nothing left running. Full sessions with drawn pictures on earlier builds. An earlier build with a real camera | Refusing the camera permission, sleep and wake, VoiceOver, voice by ear, battery, long sessions, a second Mac |
| Windows | Every program file is in the installer. The same screens and engine run on a Mac | **Everything on a real Windows computer:** installing, camera, reminders, the network block |
| Android | This release file starts on a virtual phone with Android 15 and opens the first questions. Whole practice, reminder and profile on an earlier build | A real phone |
| iPhone | Builds. Practice, log and large text in the simulator on an earlier build | A real iPhone |

## New in 0.2.0
Clicked through in Mac builds from earlier the same day, with drawn pictures and made-up sessions. After the last fixes, the release files were installed from the disk images, started and closed, and Care Up was clicked through again: session, end, History, Report, start again. Sunfold was not clicked through again. No 0.2.0 build has been used with a real camera.
- Trial: new, last day, ended, clock set back. Key: a wrong one refused, a right one accepted and kept after a restart.
- Care Up: sessions at the default 30% sensitivity (100% was tried on the engine alone), History, Report for this week and the week before, saving a report.
- Sunfold: week, poses, a 20 second hold counted in good form, finish screen.
- Care Up widget on the Mac: hidden while the window is open, shown when it is minimized, hidden or closed, put away, turned off, switched on again. Dragging was tested with simulated mouse events, not by hand. The same rules ran in the Windows version on a Mac, without dragging.
- Final session code of Care Up for Mac, run without its window: three sessions in a row, history after the end, a changed sensitivity, ending and starting again at once.
- The Windows versions of Report and Settings were drawn and looked at on a Mac. Nothing was run on Windows.

## Problems found and fixed before release
- Sunfold for Windows could keep the camera on after it was switched off while still opening.
- Time asleep could count as sitting or practice.
- A slow start of the pose model could be taken for sleep.
- One lost camera frame restarted Care Up's 30 seconds.
- A Tree Pose correction could lead the foot against the knee.

## Known defects
- Windows: a camera that keeps freezing can bring Care Up's reminder a few seconds early.
- Windows: starting a new Care Up session right after ending one can freeze the window for about 4 seconds.
- Two measurements past their limit at once count as two reminders.

## First tests to do on Windows
1. Install both apps, start them, allow the camera.
2. In Sunfold, press start with the camera and switch the camera off before it opens. The camera light must go off.
3. Let the computer sleep during a session. After waking, the app must be paused and the camera light off.
4. Time the first pose. It should start well within a minute.
5. Set a daily reminder two minutes ahead and close the app.
