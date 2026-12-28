# Care Up and Sunfold: handover

28 December 2026. Version 0.2.0, a pre-release for review. Care Up was called Keel until this version. Sunfold is a working name and will change.

## What was delivered
| Product | What it does | Runs on |
|---|---|---|
| **Care Up** | Watches how you sit at a desk and reminds you once after 30 seconds past a limit | Mac, Windows |
| **Sunfold** | Guides a week of yoga. On computers the camera can check the pose; on phones it guides by time and voice | Mac, Windows, Android. An iPhone version exists but cannot be given out yet |

Neither app needs an account or the internet. Camera pictures are used in memory on the computer and are not saved or sent.

## Where to find it
- Installers and checksums: https://github.com/DivyankLosse/posture-guardian/releases/tag/native-v0.2.0
- Source: https://github.com/DivyankLosse/posture-guardian (folder `apps/`)
- [Installing](INSTALL.md) and [user guide](USER-GUIDE.md)
- [What was tested, and what was not](TESTING.md)
- [Releases and maintenance](MAINTENANCE.md)
- [Screens of both apps](../design/app-screens)
- Website: https://divyanklosse.github.io/posture-guardian/. Source in `site/`; how to publish it is in `site/README.md`.

## Features
**Care Up:** learns your position, live view with four measurements, one quiet reminder after 30 seconds, small floating dial, pause, session summary, history, light and dark.

**Sunfold:** short first questions, a week chosen for your goal, 60 poses, spoken guidance, a sun that acts as the timer, practice with or without the camera, rest days, practice log, daily reminder, profile that can be deleted, light and dark.

**Both, on Mac and Windows:** 7 days in full, then an activation key. History stays readable after the trial. The Android and iPhone apps have no trial and no key.

## Limits to know before sharing it
1. **The files are not signed.** Mac and Windows warn on first start. The guide shows how to continue.
2. **The Windows apps have not run on a real Windows computer yet,** and the phone app has not run on a real phone.
3. Pose limits are estimates. They have not been tuned with many people or approved by a yoga teacher.
4. All 60 poses have a drawing. 44 are new, and a yoga teacher has not reviewed those yet.
5. Phones do not check poses.
6. These are habit and practice apps, not medical devices.
7. Activation keys are checked on the device, without a server. One key therefore works on more than one computer, and adding or cancelling keys needs a new version. See [trial and activation](../design/trial-and-activation.md).

## Decisions still open
| Decision | Why it matters |
|---|---|
| Apple Developer membership (paid yearly) | Removes the Mac warning and is needed for any iPhone release |
| Windows signing certificate (paid) | Removes most of the Windows warning |
| Permanent Android signing key | Without it, later versions cannot update this one |
| Sunfold's new name | One line in `apps/design/names.json`, then a new build |
| One key per computer | Would need a server that every app talks to |
| Licence for the source code | The repository is public but has no licence |
