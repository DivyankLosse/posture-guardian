# Keel and Sunfold: handover

22 December 2026. Version 0.1.0, a pre-release for review. Keel and Sunfold are working names.

## What was delivered
| Product | What it does | Runs on |
|---|---|---|
| **Keel** | Watches how you sit at a desk and reminds you once after 30 seconds away from your own position | Mac, Windows |
| **Sunfold** | Guides a week of yoga. On computers the camera can check the pose; on phones it guides by time and voice | Mac, Windows, Android. An iPhone version exists but cannot be given out yet |

Neither app needs an account or the internet. Camera pictures are used in memory on the computer and are not saved or sent.

## Where to find it
- Installers and checksums: https://github.com/DivyankLosse/posture-guardian/releases/tag/native-v0.1.0
- Source: https://github.com/DivyankLosse/posture-guardian (folder `apps/`)
- [Installing](INSTALL.md) and [user guide](USER-GUIDE.md)
- [What was tested, and what was not](TESTING.md)
- [Releases and maintenance](MAINTENANCE.md)
- [Screens of both apps](../design/app-screens)
- Website: a local preview. It goes online only after approval.

## Features
**Keel:** learns your position, live view with four measurements, one quiet reminder after 30 seconds, small floating dial, pause, session summary, history, light and dark.

**Sunfold:** short first questions, a week chosen for your goal, 50 poses, spoken guidance, a sun that acts as the timer, practice with or without the camera, rest days, practice log, daily reminder, profile that can be deleted, light and dark.

## Limits to know before sharing it
1. **The files are not signed.** Mac and Windows warn on first start. The guide shows how to continue.
2. **The Windows apps have not run on a real Windows computer yet,** and the phone app has not run on a real phone.
3. Pose limits are estimates. They have not been tuned with many people or approved by a yoga teacher.
4. 34 of the 50 poses have no drawing yet.
5. Phones do not check poses.
6. These are habit and practice apps, not medical devices.

## Decisions still open
| Decision | Why it matters |
|---|---|
| Apple Developer membership (paid yearly) | Removes the Mac warning and is needed for any iPhone release |
| Windows signing certificate (paid) | Removes most of the Windows warning |
| Permanent Android signing key | Without it, later versions cannot update this one |
| Final names | They are built into the apps, so changing them later is harder |
| Licence for the source code | The repository is public but has no licence |
| Putting the website online | Needs approval and a web address |
