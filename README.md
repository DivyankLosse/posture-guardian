<div align="center">

# Poise &nbsp;·&nbsp; Align

**Two small desktop apps that watch how you sit and how you stretch — entirely on your own machine.**

[![Download](https://img.shields.io/badge/download-v1.0.0-C9A227?style=for-the-badge)](https://github.com/DivyankLosse/posture-guardian/releases/latest)
&nbsp;
[![Tests](https://img.shields.io/badge/tests-315%20passing-7CA179?style=for-the-badge)](#tests)
&nbsp;
[![Platform](https://img.shields.io/badge/windows-10%20%7C%2011-3A352F?style=for-the-badge)](#install)

No account. No cloud. No video ever leaves your computer.

</div>

---

## Two apps, one idea

|  | **Poise** | **Align** |
|---|---|---|
| | Sits with you while you work | Guides you through a practice |
| **What it does** | Watches your posture from the webcam and speaks up after a *sustained* slip — never on a twitch | 50 yoga poses with live skeleton overlay, plain-language corrections, and a timer that counts only correct form |
| **When it interrupts** | After 30 seconds of a real deviation | Only to coach you into the shape |
| **Keeps** | Session stats, widget position | Practice log, streak, programme progress |

They install, update and uninstall independently.

---

## Poise

<div align="center">
<img src="docs/screenshots/poise.png" alt="Poise landing window" width="420">
</div>

A floating widget watches you from the corner of the screen. It learns how you normally sit, then says something only when a deviation *lasts* — a head tilt you hold, a slouch you settle into. Minimise it to the system tray and forget it's there.

---

## Align

<div align="center">
<img src="docs/screenshots/align-poses.png" alt="Align pose browser" width="880">
</div>

**Fifty poses**, each with an original illustration drawn for this project. Filter by category, search by name, and the grid reflows to fit your window.

<div align="center">
<img src="docs/screenshots/align-home.png" alt="Align home with streak and today's practice" width="880">
</div>

Pick a goal — build strength, get flexible, move every day, wind down — and Align suggests a programme. Each day is a short sequence played back to back, with the next pose announced aloud so you can move without looking at the screen.

**Streaks that don't punish you.** Miss a day and your streak survives; miss two and it starts again. People skip practice because they're ill or injured, and an app that scolds them for it gets deleted.

<div align="center">
<img src="docs/screenshots/align-log.png" alt="Align practice log" width="880">
</div>

---

## Install

1. Download from the [**latest release**](https://github.com/DivyankLosse/posture-guardian/releases/latest) — `Poise-Setup-1.0.0.exe`, `Align-Setup-1.0.0.exe`, or both.
2. Run the installer. **No administrator rights needed.**

> [!IMPORTANT]
> **Windows SmartScreen will warn you.** The installers are not code-signed — a signing certificate costs money this project doesn't have. You'll see *"Windows protected your PC"*. Click **More info → Run anyway**. If you'd rather not, [build from source](#build-from-source) instead; it's the same code.

Each app is around 320 MB installed, mostly the MediaPipe pose model and its dependencies.

### Uninstalling

Uninstall from Settings → Apps as normal. Each app **asks whether to delete its own data** and names the exact folder — say No and your history waits for a reinstall. Removing one app never touches the other's data.

---

## Privacy

Everything runs on-device.

- Video is read from the webcam frame by frame and **never recorded, uploaded or written to disk**
- No account, no telemetry, no network calls
- The only things stored are your own numbers, in `%LOCALAPPDATA%\Poise\` and `%LOCALAPPDATA%\Align\`

---

## Build from source

```bash
git clone https://github.com/DivyankLosse/posture-guardian.git
cd posture-guardian
pip install -r requirements.txt
```

Run either app:

```bash
python -m poise.main
python -m align.main
```

Build the installers (needs [Inno Setup 6](https://jrsoftware.org/isdl.php)):

```bash
pip install pyinstaller
python packaging/build.py all
```

### Tests

```bash
pytest common/tests client/tests yoga/tests tests
```

---

## Honest limitations

This section is here on purpose. The app measures joint angles from a webcam, and it is worth being clear about what that does and does not give you.

- **Pose thresholds are estimates.** Every target angle is a considered guess, not a tuned value. Some poses may be stricter than they should be — there is a *Skip this pose* control for exactly that reason.
- **Six poses need the camera near floor height** (Cobra, Child's Pose, Bridge, Seated Forward Fold, Boat, Bow). Whether a laptop can be positioned for them is unverified.
- **Checks measure only what is visible in the image plane.** A front-facing camera cannot see a front-to-back bend, which is why most poses ask for a side view. Poses that could not be measured meaningfully — Cat-Cow, Pigeon and Dancer among them — were left out rather than given checks that always pass.
- **It cannot measure fat, weight or calories**, and does not pretend to. Goals are framed around practice, because practice is what a camera can actually observe.
- Not a medical device, and not a substitute for a teacher.

---

<div align="center">
<sub>Built with PySide6 and MediaPipe. Illustrations drawn for this project.</sub>
</div>
