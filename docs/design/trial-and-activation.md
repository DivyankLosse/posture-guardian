# Trial and activation

Both apps, on Mac and Windows only. The Android and iPhone apps have no trial and no key. Seven days with everything working, then an activation key is needed.

## What we took from other apps

| Seen in | Taken |
|---|---|
| [Windows](https://support.microsoft.com/en-us/windows/activation/find-your-windows-product-key) | 25 characters in five groups; the state is shown in settings |
| [CleanMyMac X](https://macpaw.com/support/cleanmymac-x/knowledgebase/trial) | Seven days, nothing held back during the trial |
| [Movavi](https://img.movavi.com/online-help/mac-video-editor/3/activating_software.htm) | One activation window with one field, opened from the app itself |
| [Sublime Text](https://www.sublimetext.com/docs/portable_license_keys.html) | The key is a plain local file; nothing is checked online |
| [DaisyDisk](https://daisydiskapp.com/guide/4/en/Trial) | Avoided: asking for an email address before the first use |

## Rules

- **Key.** 25 characters from `0123456789ABCDEFGHJKMNPQRSTVWXYZ`, shown as `XXXXX-XXXXX-XXXXX-XXXXX-XXXXX`. Cleaning what was typed: uppercase, `O` becomes `0`, `I` and `L` become `1`, everything outside A-Z and 0-9 is dropped.
- **Check.** SHA-256 of `<app id>:<25 characters>` in lower-case hex must be in `AppInfo.keys[app id]`. App ids are `keel` and `sunfold` and never change. No network.
- **Record.** `{"first": seconds, "last": seconds, "key": text or null}` in `license.json` in the app's own data folder, and the same text in the system's settings store (UserDefaults, Windows registry through Preferences). Reading joins both: earliest `first`, latest `last`, any key that is valid. Unreadable copies are ignored. With `DATA_FOLDER` set only the file there is used.
- **Clock.** Time is `max(now, last)`, so setting the clock back gains nothing. `last` is saved on start whenever the state is asked for and an hour has passed, and at once when the trial ends.
- **State.** Valid key: active. Otherwise left = first + 7 days - time. More than 0: trial, days left rounded up (7 to 1). 0 or less: ended.
- **Ended.** No new session or practice can start, from any button, menu, tray, widget or shortcut. A running one is never cut off, and pausing and resuming it works. History, profile, settings and the pose library stay readable.

## Cases both languages must pass

`first = 1000000`, day = 86400, key `V` valid for the app.

| now | last | key | state |
|---|---|---|---|
| 1000000 | 1000000 | - | trial 7 |
| 1000000 + 1 | 1000000 | - | trial 7 |
| 1000000 + day | 1000000 | - | trial 6 |
| 1000000 + 7 day - 1 | 1000000 | - | trial 1 |
| 1000000 + 7 day | 1000000 | - | ended |
| 1000000 - 5 day | 1000000 + 8 day | - | ended |
| 1000000 - 5 day | 1000000 | - | trial 7 |
| 1000000 + 90 day | 1000000 | V | active |
| 1000000 + 90 day | 1000000 | V for the other app | ended |

## Limits

This keeps honest people honest. A key works on more than one computer, a key cannot be cancelled without a new build, deleting both records starts a new trial, starting the app with `DATA_FOLDER` set to an empty folder does the same, and the source is public. The computer's clock is trusted: a clock that ran far ahead ends the trial early, and one that was ahead on the first start lengthens it. One key per computer would need a server.
