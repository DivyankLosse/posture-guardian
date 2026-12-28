# Care Up and Sunfold

Care Up was called Keel. The source, folders, bundle ids and saved data keep the first name; the name people see comes from `design/names.json`.

Native apps that replace the Python screens in `poise/` and `align/`. The Python engine in `src/` and `yoga/` is unchanged and still does all measuring.

| Folder | What it is |
|---|---|
| `apple/` | Swift package: `Core` (engine link, camera, glass), `Keel`, `Sunfold` |
| `apple/Phone/` | Sunfold for iPhone; shares the Mac model and landscape |
| `compose/` | Kotlin: Care Up and Sunfold for Windows, Sunfold for Android |
| `windows/` | Builds the Windows installers on a Mac |
| `engine/` | `offline.py` closes the network for the helper; `host.py` runs the Python engine as a helper process; `acceptance/` holds repeatable checks |
| `design/` | Colours (`tokens.json`), the wording of the first questions (`onboarding.json`), the app names (`names.json`), the trial length and key fingerprints (`license.json`), landscape layers, icons, and the scripts that generate them |

## Build on macOS

Needs Xcode, and a Python 3.12 environment with the repo's requirements plus `pyinstaller`. Install `mediapipe==1.4.0` in it, the version the Windows installers use, so that both measure alike.

    cd apps/engine && pyinstaller --noconfirm engine.spec && cd ../apple
    ./build-mac.sh Keel dmg      # makes Care Up.app and CareUp.dmg
    ./build-mac.sh Sunfold dmg

The results are in `apps/apple/dist/`. They are signed for this Mac only.

`CONCEPT_ART=0 ./build-mac.sh Sunfold` leaves the instructor drawings out.

## Build the others on macOS

Windows needs `makensis`, a JDK 17 and a Python with `pefile` and `lief`. Installers appear in `apps/windows/dist/`.

    PYTHON=python3 CACHE=~/.cache/keel-sunfold JAVA_HOME=<jdk17> apps/windows/build.sh Keel

Android needs the Android SDK. Put `sdk.dir=<path>` in `apps/compose/local.properties`.

    cd apps/compose && gradle :android:assembleRelease

iPhone needs `xcodegen`. Then open the project, choose your team under Signing and press Run.

    cd apps/apple/Phone && xcodegen generate && open Sunfold.xcodeproj

## Run without a camera

`TEST_FEED=<folder>` shows `<folder>/current.png` in place of the camera, and the window says so. `DATA_FOLDER=<folder>` keeps test sessions out of your own history.

    open -n "dist/Care Up.app" --env TEST_FEED=/path/feed --env DATA_FOLDER=/path/data

## Colours

`apps/design/tokens.json` is the source for these apps; run `apps/design/generate.py` after a change. `common/theme.py` still belongs to the old Python screens.
