# Assets

Every picture on the site, where it came from, and how it was made. Paths under `assets-src/` are originals kept on the owner's computer, not in this repository.

## Generated pictures (atmosphere only, never product demos)

All three came from **ChatGPT image generation**, run in the owner's signed-in
Chrome, in **one chat** ("Create lake illustration"), on **22 Dec 2026**.
The originals in `assets-src/generated/` are untouched: their C2PA
provenance data is still in the PNGs (checked by searching the file bytes for
the `c2pa` marker). The production copies in `public/media/atmos/` are WebP
re-encodes made with ImageMagick (`-quality 90 -define webp:method=6`). That
re-encode may drop the embedded provenance metadata, so the PNG originals are
the record. No watermark or SynthID was removed or altered.

| Production file | Original | Used in |
|---|---|---|
| `public/media/atmos/keel-horizon.webp` | `assets-src/generated/pg-keel-horizon.png` (1914×822) | Opening, first frame |
| `public/media/atmos/keel-sunrise.webp` | `assets-src/generated/pg-keel-sunrise.png` (1914×822) | Opening, cross-fade |
| `public/media/atmos/keel-night.webp` | `assets-src/generated/pg-keel-night.png` (1914×822) | Not used at present |

Review at full size: horizon 5/5, sunrise 5/5 (horizon lines up with image 1),
night 4/5 (stars are very faint, which suits the section).

### Prompts, verbatim

**Image 1, keel-horizon**

> Create an image. Style for this whole chat: painterly matte illustration, flat soft shapes, very fine film grain, calm and precise, cinematic wide framing, no text, no logo, no people. Image 1, aspect ratio 21:9: a still lake at blue hour seen straight on. One perfectly level horizon line crosses the full width at 58% from the top, where distant low hills meet the water; the hills are soft flat shapes in deep slate blue. The water is mirror calm with a faint soft reflection. The sky is a smooth gradient from deep ink #0F1418 at the top through cool steel blue #5B7F95, with a thin band of warm ember light #DE8730 just above the horizon, the moment before sunrise. No sun disc, no boats, no birds, no buildings, no trees in the foreground. Leave the upper half as a large quiet empty sky for headline text. Mood: still, attentive, cool.

**Image 2, keel-sunrise**

> Image 2, same style, same aspect ratio 21:9 and exactly the same composition, camera and horizon height as image 1: the same lake a few minutes later. The top of a pale warm sun disc #FFF3D0 has just risen on the horizon at 70% from the left, with a soft glow #F7D58F spreading along the horizon line and a narrow glittering path of light on the water below it. The upper sky is lighter, moving from steel blue #5B7F95 to a pale warm cream #F1EEE8 near the horizon. Still no people, boats, birds, buildings, text or logo. Keep the upper half quiet and empty.

**Image 3, keel-night**

> Image 3, same style, same aspect ratio 21:9 and exactly the same composition, camera and horizon height as image 1: the same lake late at night. Deep ink sky #0E0E10 to #17171A with a very faint scatter of small stars in the upper sky, the distant hills almost black #0F1418, a barely visible cool line of light along the horizon, and the water dark and still with a faint reflection of the horizon line. No moon, no people, boats, buildings, text or logo. Quiet, private, safe.

Google Flow was not used: it spends credits, and no credit spend was approved.

## Real product assets (copied from the repository, resized only)

| Site path | Source |
|---|---|
| `public/media/screens/*.webp` | `docs/design/app-screens/*.jpg` and `docs/design/screens/*.png`: real app captures, resized to at most 1600 px, WebP q80. Not cropped or painted over. |
| `public/media/landscape/*.webp` | `apps/apple/Resources/Sunfold/day*-*.webp` and `night-*`: the app's own landscape layers, 1920 px |
| `public/media/instructor/*.webp` | `docs/design/instructor/web/*.webp`: instructor drawings, cleared by the client for public use on 21 Dec 2026, resized to at most 1100×900 |
| `src/sky.json` | `apps/apple/Resources/Sunfold/sky.json` |
| `public/fonts/keel-*.ttf`, `sunfold-title.ttf` + OFL texts | `apps/design/fonts/` (Mona Sans and Ysabeau, SIL Open Font License) |

Several real Sunfold screens carry in-app labels such as "AI concept art"
and "Draft pose, awaiting a yoga teacher". The screenshots are shown as they
are, so the site must not claim the poses are teacher-reviewed.

## Captured for this site from the running apps (22 December 2026)

The Mac apps from `apps/apple/dist/*.app` were started directly with `DATA_FOLDER` set to an empty scratch folder and `TEST_FEED` set to a folder of still test pictures, so neither the webcam nor the user's data was used and no notification permission was requested. Windows were captured with `screencapture -l <window id>`. Originals are in `assets-src/captures/`.

| File | What it shows | Processing |
|---|---|---|
| `public/media/screens/keel-dial.webp` | Care Up's real floating dial window (184 × 184 px capture). | Lossless WebP, not resized or retouched. |
| `public/media/screens/sunfold-first-meeting.webp` | Sunfold's real first screen at dusk, with the app's own "Test pictures, not your camera" tag. | Resized to 1600 px wide, WebP q82. |
| `assets-src/captures/keel-camera-off-dark.png` → `public/media/screens/keel-camera-off-dark.webp` | Care Up's Now screen in dark mode before the camera starts, captured from the running 0.2.0 app on 28 December 2026. | 1240 px wide, WebP q86. Shown on the screens line on the home page. |

`sunfold-week.webp`, `sunfold-week-dark.webp`, `sunfold-pose.webp`, `sunfold-hold.webp` and `sunfold-finish.webp` were taken the same way on the same day, with a made-up name. `sunfold-iphone.webp` joins four screens from the iPhone simulator.

`keel-leaning-dark.webp`, `keel-leaning-light.webp` and `keel-report.webp` were captured the same way on 28 December 2026 (1240 px wide, WebP q86). The leaning windows read a still test picture; the report shows made-up sample sessions, and its caption says so.

## Made for the site

| File | How |
|---|---|
| `public/favicon.svg` | Hand-written SVG: ink square, ember horizon line, sun dot |
| `public/og.png` | An HTML page rendered at 1200 × 630 from the real `keel-leaning-light` and `sunfold-week-dark` screenshots |

The fonts ship as TTF: converting them to WOFF2 with `ttf2woff2` was blocked
in this session, so that is still to do before launch.
