# Posture Guardian website

The product site for Care Up (desk posture, called Keel before) and Sunfold (guided yoga). It is live at https://divyanklosse.github.io/posture-guardian/ since 22 December 2026.

    npm install
    npm run dev       # http://127.0.0.1:5173
    npm run build     # static site in dist/
    npm run preview   # serve dist/ on http://127.0.0.1:4173

## Pages

| Page | What it is |
|---|---|
| `index.html` | The story: opening horizon, the everyday problem, Care Up and Sunfold (each with its real window alongside), every pose, how it works (pinned, one station per stretch of scroll), the screens line (a slow continuous loop: Care Up's board and screens, then Sunfold's; it runs without stopping, and idles only while off screen), devices, FAQ, and the download chooser as the closing invitation. Privacy details live on `privacy.html`. Install steps live only on the download page. |
| `download.html` | The download center on its own: chooser, system requirements, checksums, install steps per system and how to remove the apps. Supports `?app=keel|sunfold&os=macos|windows|android|iphone`. |
| `release-notes.html` | Notes for each published version. |
| `support.html`, `privacy.html`, `terms.html` | Simple pages linked from every footer. |
| `404.html` | Shown by GitHub Pages for a wrong address. |

## Code

- `src/main.js`: two pins in page order (opening, how it works) with GSAP ScrollTrigger, the looping screens line, the how-it-works tabs and the quiet entrances. Reduced motion gets a hand-swiped screens line and no pins. With `prefers-reduced-motion: reduce` there are no pins or scroll animation.
- `src/downloads.js`: the download center. It reads `downloads.json`, suggests the visitor's system from the browser and always lets them pick another. Each app/system pair has one of four states: ready (a real https link), coming soon, link missing, or not available. A link that is not https is treated as missing. Optional fields that are absent are simply not shown.
- `src/styles.css`: all styles; colours and fonts come from the apps' design tokens (`apps/design/tokens.json`).
- `index.html` sets the motion layout in a small inline script before first paint; if the main script has not started after four seconds, it falls back to the still layout.

## Dependencies

- **GSAP + ScrollTrigger**: the pinned, scrubbed opening scene, with reliable pin spacing across browsers.
- **Vite**: dev server and a multi-page static build, with no framework.

## Updating a release (maintenance)

1. Build and publish the installers on GitHub as usual.
2. Regenerate the manifest with the repository script. Never edit `downloads.json` by hand:

       python scripts/release_manifest.py <tag> <folder-with-installers> --channel pre-release
       python scripts/release_manifest.py --verify site/downloads.json

   The second command downloads every published file and compares size and checksum.
3. **Rebuild the site** (`npm run build`). The manifest is bundled into the JavaScript at build time, so replacing `downloads.json` changes nothing until the site is rebuilt and redeployed.
4. Update `release-notes.html` with the new version's notes, and the version wording in the pages if needed (the download pages read the version from the manifest).
5. Check the download center: every system for both apps, and one real download per file with its checksum.

To add a platform, add it to the manifest through the script and to `SYSTEMS` in `src/downloads.js`, then add its install steps to `download.html`.

## Deploying

The live site is GitHub Pages, served from the root of the `gh-pages` branch. That branch holds only built files, never the source.

1. `npm ci && npm run build:live`. This writes `dist-live/` with addresses for the `/posture-guardian/` subfolder, canonical links and social-card addresses. The address is `LIVE_URL` in `vite.config.js`; change it there if the site moves.
2. Copy the contents of `dist-live/` over a checkout of `gh-pages`, keep the empty `.nojekyll` file, commit and push. GitHub publishes it within a few minutes.
3. Open every page, start one download per file and compare a checksum.

To take the site offline: repository Settings, Pages, Unpublish site.

Still to do: convert the fonts in `public/fonts/` to WOFF2 (they are TTF now, which slows the first paint on phones).

## Assets

`ASSETS.md` lists the source of every picture: real app captures, the instructor drawings from the apps, and three painted atmosphere plates made with ChatGPT image generation (labelled as concept art, never shown as the product). The picture originals, the design notes and the study of other sites are not in this repository; they stay on the owner's computer.
