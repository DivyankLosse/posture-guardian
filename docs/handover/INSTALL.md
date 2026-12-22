# Installing Keel and Sunfold

Version 0.1.0, a pre-release. Download only from the project's GitHub release page and compare the file with `SHA256SUMS.txt` there.

| | Keel (desk posture) | Sunfold (guided yoga) |
|---|---|---|
| Mac with Apple silicon, macOS 15 or later | `Keel.dmg` | `Sunfold.dmg` |
| Windows 10 or 11, 64-bit Intel or AMD | `Keel-Setup.exe` | `Sunfold-Setup.exe` |
| Android 8 or later | not available | `Sunfold.apk` |
| iPhone | not available | coming soon |

Macs with an Intel processor are not supported.

The apps are not signed with a paid Apple or Microsoft certificate. Each system therefore shows a warning the first time. Continue only if the checksum matches.

## Mac
1. Open the `.dmg` and drag the app to Applications.
2. Open the app. macOS says it cannot check it. Choose Done.
3. Open System Settings, then Privacy & Security. Scroll down and choose Open Anyway next to the app's name.
4. Confirm with your password or Touch ID.

To check the file first: `shasum -a 256 ~/Downloads/Keel.dmg`

## Windows
1. Run the setup file. No administrator is needed.
2. If "Windows protected your PC" appears, choose More info, then Run anyway.
3. Start the app from the Start menu.

To check the file first, in PowerShell: `Get-FileHash .\Keel-Setup.exe`

If the app says it cannot use the camera, open Settings, Privacy & security, Camera, and allow desktop apps to use it.

## Android
1. Open `Sunfold.apk` on the phone.
2. Allow your browser or file app to install apps when Android asks, then choose Install.

This file is signed with a test key. A later store version will not update it: uninstall this one first, which also deletes its saved practice.

## Removing
- Mac: quit the app and move it to the Bin.
- Windows: Settings, Apps, Installed apps. Your history stays on the computer.
- Android: uninstall as usual. This deletes everything the app saved.
