# Implementation status

28 December 2026. Care Up (called Keel until now) and Sunfold, whose name will also change. Version 0.2.0, pre-release.

## Approved designs
- Care Up: tilting horizon, body portrait, floating dial widget.
- Sunfold: seven-day landscape, sun as timer, large cues, hands-free start, movable preview, camera-free practice, mobile layouts.
- Instructor: "the steady one". `seated-v2` is the identity reference.

## Completed production features (macOS)
**Care Up:** explanation before the camera, permission, calibration and its failure, live monitoring, four measurements, timeline, reminders after 30 seconds, optional notifications, widget, menu bar item, pause, end, summary, history, recalibration, light and dark, shortcuts.

**Sunfold:** week landscape with real programmes, all 60 poses, programme choice, camera setup, automatic start or a 10 second countdown, guided hold with corrections, preview that moves, resizes and swaps, voice, pause, skip, camera-free practice, finish scene, saved progress, practice log, light and dark, shortcuts.

**Sunfold and Care Up for Windows (Compose Desktop):** the same screens and the same engine as the Mac apps. `CareUp-Setup.exe` (132 MB) and `Sunfold-Setup.exe` (137 MB) install per user without an administrator, add a Start menu entry and an uninstaller, and keep the history when removed.

**Sunfold for Android and iPhone, camera-free:** week landscape, choice of week, all poses, "Place your phone", countdown, holds with the sun as timer, later poses that count down by themselves, voice, pause, end, finish scene, rest days, restarting a finished week, saved progress and log, upright and sideways, light and dark, large text. Both say plainly that camera checks are not ready on phones. No camera or internet permission.

**All versions:** rest days can be marked as rested, a finished week can start again, and camera-free holds appear in the log as "with the timer".

**First meeting and profile (Sunfold, all four platforms):** welcome, goal, experience, age and gender (both optional), daily reminder, name and optional email, then the week that fits the goal. The wording is in `apps/design/onboarding.json`. First-timers get holds of 60 % length, "a few times" 80 %. The app greets by name, and the You page changes every answer or deletes the profile. There are no health or injury questions. People who choose "Under 18" are not asked for an email.

**Trial and activation (both apps, Mac and Windows only; not on Android or iPhone):** seven days in full, then a 25 character key that is checked on the device. Rules and limits: `docs/design/trial-and-activation.md`.

**Daily reminder:** by the system, also while the app is closed. Apple: scheduled notification. Android: two inexact alarms, so it can come some minutes late. Windows: a task in the Windows Task Scheduler that starts `Sunfold.exe --remind`; the uninstaller removes it. Permission is asked only after a time is chosen.

**Labels:** the visible concept-art labels are gone. On 21 December 2026 the client confirmed the drawings are cleared for release (teacher review and usage rights); the shipped set in `docs/design/instructor/web/` is now in the repository. Originals and studies stay local.

## Sign-up data
Name, email and answers stay on the device and are left out of phone and computer cloud backups. No code sends them and there is no account or password. Decided 21 December 2026: they stay on the device, so the apps count nobody. Counting later would need an online service, a privacy notice and consent. Apple does not allow a compulsory sign-in for an app that works without one (guideline 5.1.1(v)).

## Privacy finding
MediaPipe's builds send usage statistics to Google and offer no setting to stop it (google-ai-edge/mediapipe issue 6291). Google says no pictures are sent. `engine/offline.py` now closes the network for the helper process before MediaPipe starts. On the Mac, macOS confirms that the packaged helpers of both apps are denied network use while the pose model is loaded. The Windows version of the block has not run on Windows yet. Mac builds from before 20 December do not have it. A phone port must solve this too.

## Camera safety
An independent review before release found that Sunfold for Windows could keep the camera on after its switch was turned off while the camera was opening. Fixed on 22 December, with a test that fails on the old code. Also fixed: turning off no longer waits for the pose model, the camera goes off at once if the app dies, and sleep pauses both apps until the person resumes. `apps/engine/acceptance/check_camera.py` (14 checks) and `apps/compose/sunfold/test/CameraTest.kt` (5 tests) guard this and run on every pull request.

## Mocked features
None in the app code. During tests, drawn pictures replace the camera, and the window says so.

## Backend dependencies (Antigravity)
1. Done: the 30 seconds start again after a pause and after the person was away.
2. Done: forward head left reminders, statistics and history, and reports "unavailable".
3. A public way to read the running session, in place of the private recorder `host.py` uses now.
4. Plain sentences for checks that have none.
5. Done: a record type for camera-free practice.
6. The phone port of scoring, timer and speech pacing, with fixed test inputs. Its timer must accept a hold length per pose, as `host.py` now does with `seconds`.

## Verified integrations
Run in the real `.app` files with the packaged engine and the real pose model, using drawn pictures:
- Care Up: calibrate, level, lean both ways, two reminders at 30 seconds, pause and resume, recalibrate, empty chair, lost camera signal, failed calibration and retry, end, start again, history, widget open and close, engine killed and shown as stopped.
- Sunfold: find the person, countdown, hold, person leaves, pause and resume with time kept, correction, skip, finish, day saved and shown after relaunch, pose without a drawing, engine killed and restarted, camera-free hold.
- Python suite: 370 passed. Desk engine checks: 18 of 18. Camera checks: 14 of 14. Camera switch tests: 9 of 9.
- Rebuilt Mac apps of 20 December: Sunfold hold with pose checks; camera-free hold, rest day, finished week, log; Care Up calibration and live monitoring. The full Mac list above was run on the earlier build.
- Windows screens run on this Mac with the real engine. The installers were built here; every program file they need is present.
- Android screens run on this Mac in phone sizes. The APK builds and contains all pictures. 
- Android, the release APK on a virtual phone (Android 15): the whole first meeting, notification refused and then allowed, the 8:45 pm reminder arriving at 8:47 with the app closed and set again for the next day, double-size text on the first meeting and profile, deleting the profile and its reminder, shorter holds, finish scene, profile. On the build before the first meeting: countdown, leaving and returning, rotation, dark, double-size text, log after relaunch.
- First meeting on the iPhone simulator and the Mac app: all steps, changing an answer, holds follow the change. Deleting the profile: Mac. Very large text on the first two steps: iPhone.
- Windows screens of the first meeting, week and profile drawn on this Mac, also at the smallest window size. With the pose model, a first-timer's 30 second hold ends at 20 seconds.
- iPhone app run in the iOS 27.3 simulator (iPhone 17): practice, pause, end, leave and return, rest day, finished week, restart, log after relaunch, sideways, dark, very large text.
- The client tested both Mac apps with a real camera (the build before 20 December).

| Measured on an M5 Mac | Care Up | Sunfold |
|---|---|---|
| App size / disk image | 212 MB / 95 MB | 219 MB / 101 MB |
| App CPU, one core = 100 % | about 14 %, including decoding test pictures; not measured with a real camera | 11 to 14 %, same note |
| Engine CPU | about 20 % | not measured |
| Memory, app / engine | 126 MB / 77 to 109 MB | 94 to 140 MB / not measured |
| Engine start | 1.1 s | 0.2 s |
| First start after a build | not measured | 21 s, probably the macOS check of new files |

## Known defects
- On Windows, a camera that stalls again and again can bring Care Up's reminder a few seconds early, because the first 2 seconds of each stall still count towards the 30. Saved session times are not affected.
- Ending a Care Up session and starting a new one at once can freeze the Windows app for up to about 4 seconds.
- Two checks past their limit together count as two reminders.
- Height is shown as "Usual" or "Low". The engine's figure is in points of shoulder width, not a share of your height.
- 44 of the 60 drawings are new and have no teacher review yet.
- A long correction takes four lines at the smallest window size.

## Not tested
Anything on a real Windows computer, a real Android phone or a real iPhone. On the Mac: full screen, the permission prompt and its refusal, a real unplugged camera, voice by ear, VoiceOver, reduced motion, reduced transparency, notifications and the daily reminder, sleep and wake, battery, long sessions, reading distance, another Mac, the old Python widget. The daily reminder on Windows has never run (its task file is valid XML, no more is known), and was not waited for on the iPhone.

## Platform-specific blockers
- iPhone: the pose-check port does not exist. A real iPhone needs an Apple ID for signing.
- Android: the pose-check port does not exist. The APK is signed with a test key; a store needs a real one.
- Windows: installers are not signed, so Windows warns before they run.
- Giving the Mac apps to others: needs a paid Apple Developer ID and notarisation.

## Deferred features
Home and lock-screen widgets, voice commands, Live Activities, Windows Mica and Acrylic (surfaces are solid until then), launch at login, final names.
