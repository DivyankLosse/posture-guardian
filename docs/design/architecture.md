# Frontend architecture

Decided 19 December 2026, after checking what this Mac can build.

## Choice

A native app on each platform, with one shared engine.

| Platform | Interface | Engine |
|---|---|---|
| macOS (Keel, Sunfold) | SwiftUI, real Liquid Glass | Python engine as a packaged helper process |
| iOS (Sunfold) | Same SwiftUI package | MediaPipe for iOS plus a port of the yoga scoring |
| Android (Sunfold) | Kotlin, Jetpack Compose | MediaPipe for Android plus the same port |
| Windows (Keel, Sunfold) | Compose Desktop; Mica and Acrylic from the Windows API later | Python engine as a packaged helper process |

## Why not one shared interface

Electron, Tauri and Flutter would give one codebase, but they draw their own glass. The brief asks for genuine Liquid Glass, Mica and Acrylic, and for native gestures. Electron also adds a full browser to a small widget that stays open all day. The cost of this choice is a second interface in Kotlin.

## How the parts talk

- The app owns the camera. Permission, the preview, unplugging and the camera light behave as the system intends.
- Frames go to the helper through its standard input, 640 pixels wide, 10 a second for Keel and 12 for Sunfold. Answers come back as one JSON object per line. There is no network port and no frame reaches the disk.
- The profile is a small JSON record beside the app's own settings. The engine never sees it; Sunfold only sends a hold length with each pose.
- One frame is in flight at a time, so a slow engine drops frames and never builds a queue.
- If the helper stops, the app turns the camera off, says so, and can start it again.
- Time comes from a clock that does not jump when the system clock is corrected.
- Forward head is filtered out in `host.py` until a method is validated, so no screen can show it.

## Glass

Liquid Glass is used only for navigation, the control bar and the widget. Text sits on solid surfaces. Before macOS 26 the same controls use the standard system material.

## Phones

The helper process cannot run on a phone. The yoga scoring, side rules, hold timer and speech pacing need a port. It is accepted only when it gives the same answers as Python on a fixed set of recorded inputs. That is engine work for Antigravity.

## Windows

Built with Compose Desktop. `apps/windows/build.sh` makes the installers on a Mac from pinned downloads. Testing needs a Windows computer. Mica and Acrylic come later; surfaces are solid until then.
