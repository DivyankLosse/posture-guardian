# Releases and maintenance

## Check
`bash scripts/check.sh` runs all Python tests, the desk engine checks and the camera checks. GitHub runs the same script on every pull request. The camera switch of the Windows app has its own test: `cd apps/compose && gradle :sunfold:test`.

## Build
`apps/README.md` has the commands. Everything is built on a Mac, the Windows installers included. The version number is in `apps/apple/build-mac.sh`, `apps/apple/Phone/project.yml`, `apps/windows/build.sh`, `apps/compose/android/build.gradle.kts` and `scripts/release_manifest.py`.

## Publish
1. Merge to `master` with green checks.
2. Put the installers in one empty folder and add `apps/THIRD-PARTY-NOTICES.txt`.
3. `python scripts/release_manifest.py native-v0.2.1 <folder>` writes `SHA256SUMS.txt` and `downloads.json`.
4. `gh release create native-v0.2.1 <folder>/*.dmg <folder>/*.exe <folder>/*.apk <folder>/*.txt --prerelease --title "..." --notes-file <notes>`
5. Copy `downloads.json` to `site/downloads.json`. The website reads its download links only from there. The table in the main `README.md` has its own links and sizes: update them too.
6. `python scripts/release_manifest.py --verify site/downloads.json` downloads every file and compares it.

Never replace a file in a published release: its checksum changes. Publish a new version instead.

## Before a stable release
- Apple: a paid Developer ID, then sign and notarise both disk images. An iPhone release needs the same account.
- Windows: a code-signing certificate. Until then SmartScreen warns.
- Android: create a release key, keep a backup, and never lose it. Builds signed with the test key cannot be updated by it.
- Run both installers on a real Windows 10 and 11 computer, and the APK on a real phone.
- Choose Sunfold's final name.
- Choose a licence for the repository.

## Change an app's name
Edit `apps/design/names.json`, run `python apps/design/generate.py`, and build. The iPhone name is also in `apps/apple/Phone/project.yml`, at `CFBundleDisplayName`. The internal names `keel` and `sunfold` stay as they are: bundle ids, install folders and saved data use them, and changing them would lose people's history. File names are in `apps/apple/build-mac.sh`, `apps/windows/build.sh` and `scripts/release_manifest.py`.

## Activation keys
- `python scripts/make_keys.py <folder outside the repository> [count]` makes new keys. It writes the readable keys to `keys.csv` in that folder and only their fingerprints to `apps/design/license.json`. Build again afterwards.
- New keys are added to the existing ones. Keys already given out keep working.
- Keep `keys.csv` private and backed up. It cannot be recovered. Write down who got each key in it.
- To cancel a key, remove its fingerprint and publish a new version. Copies that are already activated are asked again after the update.

## Where the apps keep data
| | Care Up | Sunfold |
|---|---|---|
| Mac, in `~/Library/Application Support/` | `Poise/` | `Align/`, `Sunfold/profile.json` |
| Windows, in `%LOCALAPPDATA%` | `Poise\`, `Keel\` | `Align\`, `Sunfold\`; profile and settings in the registry under `HKCU\Software\JavaSoft\Prefs` |
| Android, iPhone | not available | in the app's own storage |
