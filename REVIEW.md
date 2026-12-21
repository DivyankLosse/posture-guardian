# Review notes

The worst thing a bug can do here: turn the camera on, or keep frames, without
the user knowing and agreeing. No video is ever uploaded, recorded or saved.
Anything that could cause that is always important. So is anything that sends
profile, history or camera data off the device.

- Back every claim with a file and a line.
- If the same mistake is in more than one place, list them all.
- Hardcoded colours, fonts, sizes or spacing outside `common/theme.py` count.
- Files written outside `user_data_path()` count (install dir is read-only).
- Skip lockfiles, generated files, `models/` and anything CI already checks.
- Style and naming are small stuff. Report five at most.
