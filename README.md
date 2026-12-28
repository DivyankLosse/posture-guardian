<div align="center">

<a href="https://divyanklosse.github.io/posture-guardian/"><img src="docs/readme/banner.webp" alt="Care Up and Sunfold. Sit level, move gently: two quiet apps that work on your own device. The Care Up and Sunfold windows in front of a lake at dawn." width="100%"></a>

<br>

**Care Up** tells you when you have been leaning too long. **Sunfold** guides a short yoga practice when the work stops.<br>
On Mac and Windows, try each app for 7 days. No account. Camera pictures are never saved or sent.

<br>

[![Website](https://img.shields.io/badge/Visit_the_website-DE8730?style=for-the-badge)](https://divyanklosse.github.io/posture-guardian/)
&nbsp;
[![Download](https://img.shields.io/badge/Download-32173F?style=for-the-badge)](#download)
&nbsp;
[![User guide](https://img.shields.io/badge/User_guide-4A6475?style=for-the-badge)](docs/handover/USER-GUIDE.md)

[![checks](https://github.com/DivyankLosse/posture-guardian/actions/workflows/checks.yml/badge.svg?event=pull_request)](https://github.com/DivyankLosse/posture-guardian/actions/workflows/checks.yml)

</div>

<br>

## Care Up: a level for your sitting

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/design/app-screens/keel-leaning-dark.jpg">
  <img src="docs/design/app-screens/keel-leaning-light.jpg" alt="Care Up's main window. One shoulder has dropped, and the horizon across the window tilts with it." width="100%">
</picture>

Care Up learns how you like to sit, then leaves you alone. The horizon tilts as you lean. Stay past a limit for **30 seconds** and it says so once, quietly, in plain words: *"One shoulder has dropped. Let them both settle."*

- **Four measurements:** shoulders, head tilt, sitting height and trunk. When the camera cannot see one, Care Up says so instead of guessing.
- **A small floating dial** that sits over your other windows and tilts when you do.
- **Sensitivity you choose.** It starts at 30%, which ignores small moves. Turn it up to 100% to notice slight ones.
- **A weekly report** with time measured, time inside your limits, reminders and the hour you leaned most. Save it, print it or send it.
- **Pause or end at any time.** Ending switches the camera off.

<br>

## Sunfold: yoga, one steady day at a time

<table>
  <tr>
    <td width="50%"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/design/app-screens/sunfold-week-dark.jpg"><img src="docs/design/app-screens/sunfold-week.jpg" alt="Sunfold's week: a path through a landscape, with one stop for each day."></picture></td>
    <td width="50%"><img src="docs/design/app-screens/sunfold-pose.jpg" alt="The page for Downward Dog: how long to hold it, and what Sunfold watches."></td>
  </tr>
  <tr>
    <td align="center"><b>Your week</b><br>Seven days along one path</td>
    <td align="center"><b>A pose</b><br>How long to hold, and what gets checked</td>
  </tr>
  <tr>
    <td><img src="docs/design/app-screens/sunfold-hold.jpg" alt="Holding Mountain Pose. A ring around the sun shows the time held."></td>
    <td><img src="docs/design/app-screens/sunfold-finish.jpg" alt="Day 1, finished, with the instructor seated at sunset."></td>
  </tr>
  <tr>
    <td align="center"><b>Holding</b><br>The sun is the timer</td>
    <td align="center"><b>Finished</b><br>A missed day waits. Nothing resets</td>
  </tr>
</table>

A few short questions, then a week chosen for your goal, from a library of **60 poses** with one instructor and spoken guidance. On a computer the camera can check your pose, and then **only good form counts**. You can also practise without it.

<div align="center">
<img src="docs/design/screens/android-week-and-profile.png" alt="Sunfold on Android: the week is ready, today's practice, and the profile." width="640">
<br><sub>On Android, Sunfold guides you by time and voice. The phone app does not use the camera.</sub>
</div>

<br>

## Download

Version 0.2.0 is a **pre-release**. On Mac and Windows, each app works in full for **7 days**. After that it asks for an activation key, one for each app. The key is checked on your device, without the internet, and your history stays readable either way. The Android app has no trial and needs no key.

| | Care Up | Sunfold |
|---|---|---|
| **Mac**<br><sub>Apple silicon, macOS 15 or later</sub> | [**CareUp.dmg**](https://github.com/DivyankLosse/posture-guardian/releases/download/native-v0.2.0/CareUp.dmg) · 95 MB | [**Sunfold.dmg**](https://github.com/DivyankLosse/posture-guardian/releases/download/native-v0.2.0/Sunfold.dmg) · 101 MB |
| **Windows**<br><sub>Windows 10 or 11, 64-bit</sub> | [**CareUp-Setup.exe**](https://github.com/DivyankLosse/posture-guardian/releases/download/native-v0.2.0/CareUp-Setup.exe) · 132 MB | [**Sunfold-Setup.exe**](https://github.com/DivyankLosse/posture-guardian/releases/download/native-v0.2.0/Sunfold-Setup.exe) · 137 MB |
| **Android**<br><sub>Android 8 or later</sub> | Not available | [**Sunfold.apk**](https://github.com/DivyankLosse/posture-guardian/releases/download/native-v0.2.0/Sunfold.apk) · 8 MB |
| **iPhone** | Not available | Coming soon |

> [!NOTE]
> The files are not signed with a paid Apple or Microsoft certificate, so your system warns you the first time. The [install guide](docs/handover/INSTALL.md) shows how to continue. Compare your file with the [checksums](https://github.com/DivyankLosse/posture-guardian/releases/download/native-v0.2.0/SHA256SUMS.txt) before you open it.

<br>

## How it works

| 1. Camera | 2. Points | 3. Compare | 4. One sentence |
|---|---|---|---|
| A picture is read into memory | Shoulders, head and hips are found, then the picture is dropped | Angles are compared with your own position, or with the pose | Said only when it helps |

All four steps happen on your computer.

- **Camera pictures are not saved or sent.** Each one is measured in memory, then dropped.
- **Your history, name and answers stay on the device.** There is no account and no server.
- **On a Mac, the measuring engine has no network access at all.** Windows has a similar block, but it has not been confirmed on a real Windows computer yet.

<br>

## What to know first

These apps guide habits and practice. They are **not medical devices** and do not replace a doctor or a teacher.

| | |
|---|---|
| **Tested** | Both Mac apps, installed and run on Apple silicon. The Android app on a virtual phone. |
| **Not tested yet** | The Windows apps on a real Windows computer. The Android app on a real phone. |
| **Pose limits** | Estimates. They have not been tuned with many people or approved by a yoga teacher. |
| **Drawings** | All 60 poses have one. 44 are new, and a yoga teacher has not reviewed those yet. |
| **Not measured** | A forward head, or your spine. |

The [testing report](docs/handover/TESTING.md) has every check and every known defect.

<br>

## For developers

One Python engine does all the measuring. The apps around it are native.

| Folder | What is in it |
|---|---|
| [`apps/apple`](apps/apple) | Care Up and Sunfold for Mac, Sunfold for iPhone (Swift) |
| [`apps/compose`](apps/compose) | Care Up and Sunfold for Windows, Sunfold for Android (Kotlin) |
| [`apps/engine`](apps/engine) | Runs the engine as an offline helper beside each desktop app |
| [`src`](src), [`yoga`](yoga) | Posture and pose measuring (Python, MediaPipe) |
| [`site`](site) | The website |

```bash
git clone https://github.com/DivyankLosse/posture-guardian.git
cd posture-guardian
pip install -r requirements.txt
bash scripts/check.sh
```

`check.sh` runs the whole test suite. To build the apps, follow [`apps/README.md`](apps/README.md); to publish a version, follow [`MAINTENANCE.md`](docs/handover/MAINTENANCE.md).

<details>
<summary><b>The earlier Python apps, Poise and Align</b></summary>
<br>

Care Up and Sunfold replace two older apps that still run from source:

```bash
python -m poise.main
python -m align.main
```

They were run on macOS with Python 3.12. Their camera, notifications and speech have not been tested on Windows, and no installer was published for them.

</details>

<br>

## Licence

No licence has been chosen for this repository yet, and there is no `LICENSE` file. The earlier Python apps use [PyQt-Fluent-Widgets](https://github.com/zhiyiyo/PyQt-Fluent-Widgets), which is GPL-3.0, so sharing those apps means following GPL-3.0. Libraries inside Care Up and Sunfold are listed in [`THIRD-PARTY-NOTICES.txt`](apps/THIRD-PARTY-NOTICES.txt).

Questions or problems? [Open an issue](https://github.com/DivyankLosse/posture-guardian/issues).
