# Posture Guardian

A privacy-first Windows desktop app. Everything runs on-device; no video is
ever uploaded, recorded, or persisted.

Two camera modes plus a history view, all launched from one shell:
- **Desk guardian** — a small floating widget that watches sitting posture
  and speaks up only after a sustained deviation (30s).
- **Yoga practice** — pick a pose, get live skeleton overlay, plain-language
  corrections, spoken guidance, and a timer that counts only correct form.
- **Your practice** — history of logged sessions.

## Layout

    poise/          standalone shell for desk guardian (PostureWidget)
    align/          standalone shell for yoga practice and history, plus onboarding
    client/         desk guardian widget (PostureWidget)
    src/            desk posture engine (scoring, decision, session) -- STABLE
    yoga/           yoga mode: scoring, poses, ui, voice, timing, history
    common/         theme, paths, preferences, version -- shared by everything
    packaging/      PyInstaller spec + Inno Setup installer
    models/         pose_landmarker_lite.task (MediaPipe)

## Standing rules

**Make targeted edits. Never rewrite a file wholesale.** Files here contain
hand-written fixes that have been silently lost to full-file rewrites more
than once. If a file genuinely needs restructuring, say so and stop.

**Run the whole suite, as one command:**

    pytest common/tests client/tests yoga/tests tests

Running a subset and reporting it as the total has caused false confidence.
The top-level `tests/` directory holds 59 tests for the desk posture engine
in `src/`. They were left out of this command for a long time and nobody ran
them; they are part of the suite.

**Never hardcode a colour, font, size, or spacing value.** Import from
`common/theme.py`. It is the single source of truth and a test enforces that
no token is defined anywhere else.

**GUI and camera work must be run, not just reviewed.** Every defect that
reached the user in this project was invisible to code review: a missing
`window.show()`, a signal declared but never assigned, an enum on the wrong
class swallowed by a broad `except`. Construct widgets headlessly with
`QT_QPA_PLATFORM=offscreen` before claiming something works.

**Report what actually ran.** Real console output, real test counts.

## Architecture notes

- `common/paths.py` — use `resource_path()` for bundled assets and
  `user_data_path()` for anything written. Never write inside the install
  directory; under Program Files that fails for non-admin users.
- Deterministic modules take `now` as a parameter and never read the clock:
  `HoldTimer`, `SpeechThrottle`, `summarize()`. Keep it that way; it is what
  makes them testable.
- `yoga/scoring/evaluator.py` dispatches solely through
  `CHECK_TYPE_HANDLERS`. The loader validates against the same dict. Do not
  add an if/elif chain beside it — that creates a second list of check types
  that can drift from the first.
- The desk widget must not import from `yoga/`; it only needs theme tokens.

## Authoring poses

`yoga/poses/pose_library.yaml`. The loader fails loudly at load time on:
- a check reading a landmark not listed in `required_landmarks` (the
  evaluator indexes directly, so this would KeyError mid-session);
- a `relative_height` check whose pose does not gate `mid_shoulder`/`mid_hip`;
- a side-view pose with no `setup_hint`, or using `relative_height`/mid points;
- a sided pose whose feedback or label contains the whole word "left"/"right"
  (the mirrored variant reuses those strings verbatim);
- an unknown `category`, `camera_view`, or `side_rule`.

Checks measure only what is visible **in the image plane**. A front-facing
camera cannot see a sagittal (front-to-back) bend, which is why most poses
are `camera_view: side`.

## Known limitations

- **No pose threshold has been tuned.** Every `target_degrees` is an
  estimate. Use the "Show measurements" toggle to read real values.
- Six poses need the camera near floor height; that setup is unvalidated.
- Cat-Cow is deliberately unauthored: spine curvature is not measurable from
  shoulders and hips alone, so any check would pass regardless of the pose.
- `trunk_lean` rarely fires — hips are usually out of frame at desk distance.
- The packaged installer builds but has not been installed and run.

## Build

    pip install pyinstaller          # plus Inno Setup 6
    python packaging/build.py        # -> build/dist_installer/
