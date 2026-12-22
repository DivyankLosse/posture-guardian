# Discovery decisions

## Round 1: product identity (answered 18 December 2026)

| Topic | Decision |
|---|---|
| Poise character | Warm instrument, professional |
| Align character | Illustrated world, playful and therapeutic, for adults |
| Appearance | Light first, with a fully designed dark version |
| Relationship | Siblings: shared structure, own personality |
| Names | Explore new names. "Poise" and "Align" are working names until then |
| Audience | Desk workers new to yoga |
| Feeling after a week | Looked after, capable |

References set the minimum level of sophistication. They are not a kit of parts.

### What the client does not want, as rules we can check

1. Glass only on navigation, controls and the widget. Text people read sits on a solid or nearly solid surface.
2. Body text contrast at least 4.5:1, large text and meaningful icons at least 3:1, in both themes and with transparency reduced.
3. At most one atmospheric gradient per screen, and it must mean something (state, time of day).
4. One dominant element per screen. No grid of equal metric cards. At most one chart in view by default.
5. No calories, health scores, medical claims or numbers the engine does not calculate.
6. Desktop body text 13 px or larger, mobile 16 px or larger. Touch targets at least 44 pt on iOS and 48 dp on Android.
7. No stick figures, outline exercise icons, inconsistent characters or unreviewed poses.
8. Characters have adult proportions and faces. No cartoon exaggeration.
9. No generic stock photography.
10. No leaderboards, points or guilt about missed days.
11. Poise's background mode runs no continuous decorative animation. Its CPU and memory budget is set from a measured baseline before building.
12. Desktop uses real window behaviour: resizing, menus, keyboard shortcuts, tray or menu bar, system title bar rules.
13. No reference's layout, branding or character is reproduced.

Freedom granted: new ideas, expressive type, original illustration, custom animation, native materials, unconventional composition.

## Round 2: desktop direction (selected 18 December 2026, prototype awaiting approval)

| Topic | Decision |
|---|---|
| Keel home | Horizon combined with Figure with panels. Cards stay, used selectively |
| Sunfold home | Seven-day landscape as the signature, with Editorial spread for poses, programme details and practice |
| Body | Original editorial portrait. Contour and alignment lines only where they show something measured |
| Widget | Tilting level, driven by real data, with an expanding panel |
| Type | System font for reading; a precise display face for Keel, a warm editorial one for Sunfold |
| Palette | Ember and plum, balanced with cream, pearl, soft neutrals and natural greens |
| Materials | Native on each system, solid where people read, platform fallbacks |
| Names | Keel and Sunfold as working names |

Not to be simplified into an ordinary minimal dashboard. Expressive type, atmospheric colour, composed dashboards, original people, glass and meaningful motion must survive into the product.

### Prototype

`docs/design/prototypes/round-2/index.html`. Rebuild with `python3 src/build.py` in that folder. Throwaway design study, not production code. All data is sample data. Glass is simulated with CSS; it is not Apple Liquid Glass or Windows Mica.

Display fonts used for the study: Mona Sans and Ysabeau (both open licence), loaded from Google Fonts. Offline it falls back to system fonts. The product would bundle its fonts and make no such request.

### What the design needs from the engine

| Design element | Today | Needed |
|---|---|---|
| Horizon tilts left or right | Shoulder and head angles are unsigned | Signed angle, with a mirroring convention |
| Live values in panels | Calculated but not exposed as a stable interface | Versioned state message with timestamp and visibility per check |
| "Not visible" for trunk | Check is silently absent | Explicit reason per check |
| Session timeline | Only totals are stored | Time-stamped segments per check |
| Reminder count | Stored per session | None |
| Longest lean | Always about 30 s: recorded only at the moment the reminder fires | Measure until posture recovers |
| Time totals | Time away from the camera is added to whatever posture is measured on return (tested through the engine with a fake camera: 10 minutes away counted as about 10 minutes of shoulder tilt) | Exclude gaps |
| Degrees on screen | Angles use width and height fractions, so they are stretched. A true 4.5 degrees reads as 8 on a 16:9 camera (6 on 4:3) | Corrected angle for display. Scoring unchanged until agreed |
| "Height" | Percentage below baseline, from nose to shoulder distance | None, but word it as a comparison with your usual position |
| Head "forward" | Measures sideways drift | Not shown until corrected. The prototype shows head tilt only |
| Pause and resume | Broken (audit finding 1) | Fix before any real interface is connected |

On screen the horizon moves 0.3 degrees for each measured degree, so steep leans never cover the chart. The number shown is always the measured one.

## Name availability (18 December 2026)

Checked: US App Store search, general web search, domain registration records. **Not a legal trademark clearance.**

| Name | Finding | Risk |
|---|---|---|
| Keel | Many apps use it, including "Keel: Your Focus Anchor", "Keel: Your work habits", "Keel: Weight Tracker" and "Keel: Daily AI Planner" (the last two in Health & Fitness). keel.app, getkeel.com and keelposture.com are registered | High |
| Sunfold | "Sunfold: Intermittent Fasting" (Health & Fitness) and a weather app named "Sunfold". A US trademark registration for SUNFOLD is reported; owner and goods not confirmed. No registration record found for sunfold.app or sunfold.yoga | Medium to high |
| Poise, Align | Kimberly-Clark brand; existing posture app | Dropped |
| Plumbline, Unfurl | Close to "Plumb: Posture Reminder" and "Furl Stretch" | Dropped |

This replaces the first quick search, which wrongly suggested that neither name was in use.

## Round 3: illustration style (first study)

Comparison board: `prototypes/round-3/index.html`. Same pose and same draft character.

| Style | Status |
|---|---|
| A editorial vector | Made. Also the figure used in the Round 2 prototype, as a placeholder and not a decision |
| B soft digital | Made by script from the same shapes. Final art needs a painter or image generator |
| C sculpted 3D | Rough Blender proxy. Face, hair and feet are placeholders |
| D editorial photography | No sample. Needs a shoot or licensed images |
| E hybrid | No sample. Depends on D or a finished C |

The cream cuff is on the instructor's own left wrist, so it appears on the viewer's right when they face us. Contour lines on the Keel portrait appear only with shoulder tilt. Pose accuracy has not been reviewed by a yoga teacher. No character sheet until a style is chosen.

Fonts were confirmed loading in Chrome. The in-app browser pane blocks web requests and may show system fallbacks, so use `prototypes/screens/` to judge type.

## Round 3 decisions (18 December 2026)

- Combine A and B: clean, scalable shapes with gentle shading, warmth and grain. Must look commissioned, not assembled by code.
- Hybrid system: photographic mood for onboarding and some covers; illustrated landscapes for the week and meditation; one consistent instructor on plain backgrounds for poses; expressive character art at completion.
- One signature instructor first. The asset structure allows more later. No character sheet until one is approved.
- Keel gets its own neutral figure and shows only what the engine measures.
- Animation is optional, gentle, and never presented as a correct demonstration unless the movement is verified.
- Review board: `art-studies/index.html`. **Open: which instructor, which finish.**

### Watermark

Flow states that visible watermarking is required in this region on the current plan. It is not to be cropped or removed. Final art therefore needs another source: a paid Gemini API key (a Google forum moderator says this removes the visible mark; untested), an open-licence model, a higher Google plan, or an illustrator redrawing the approved concept. SynthID stays in any Google output.

### Animation

| Option | Fits | Limit |
|---|---|---|
| Layered art moved in code | Breathing, sun, leaves, shawl, landscape depth | No body movement |
| Rive rig from redrawn vector | Blink, breath, wave, small weight shifts on all platforms | Free plan adds a splash screen; needs a clean vector redraw and rigging time |
| Image to video in Flow | Cover loops, completion | 24 credits for 8 s at 720p; watermarked; can distort bodies |
| Rigged Blender figure | Verified movement between two approved poses | Most work; must be matched to the drawn style |

Plan: layered movement first, Rive for the approved instructor, video only for mood. Pose-to-pose movement waits for teacher review.

### Name pairs (first screen, not legal clearance)

US App Store search, domain registries and a light web search only. No India, EU or UK trademark search was done.

| Posture + yoga | Found |
|---|---|
| Evenline + Longsun | No App Store title match. US application LONGSUN, class 17 rubber goods. longsun.app had no registration record; evenline.com, evenline.app and longsun.com are registered |
| Evenstead + Solstead | No App Store or web match. All four .com and .app domains registered |
| Evenna + Solenna | No App Store match. Close to EVENA, a US supplement application. evenna.app had no record; the others are registered |

## Round 3 approval (19 December 2026)

- **Approved:** character 2, the steady one, and the combined editorial vector and soft digital finish.
- No rectangular generated images in the apps. Character, background, light, plants, shadow and texture are separate assets.
- No visible star mark in the final product. This updates the Round 3 rule: local study cutouts are allowed at the client's request, released art may not depend on them; see `instructor/README.md`.
- Landscape is drawn by us in code, with no generated pixels: `prototypes/round-4/landscape.js`, eight layers in `prototypes/round-4/layers/`.
- Motion is layered and lightweight: parallax, sun path, leaf sway, water, dawn to dusk, walking the week, breathing on the welcome and seated figures only. Pose illustrations stay still. No Flow credits used.
- Phone frames in the prototype only show the art at phone size. They are not the mobile design.

### Release art: routes

| Route | Cost | State |
|---|---|---|
| Open-licence model on the Mac (FLUX.2 klein 4B, 4-bit, through mflux) | Free, about 4.3 GB download | Needs approval to install. Whether it can hold this character from reference images is untested |
| Paid Gemini API key | Pay per image | Removal of the visible mark is a forum moderator's claim, untested |
| Illustrator redraws the approved set | Quote needed | Cleanest ownership, and gives true vector parts for Rive |

### Follow-up for the engine owner

Tree's cue reads "Lift your raised foot higher, at least to knee level", and the check passes at knee height. That can steer a beginner to press the foot on the knee. Ask the yoga teacher for the wording and the limit.

## Round 4 decisions: mobile (19 December 2026)

- Phone on a stand or safely supported on the floor, with guidance for which way to turn it.
- Opens on the seven-day landscape with "Start today's practice".
- One tap then a countdown, optional voice control, automatic start where reliable.
- Large instructor, small adjustable camera view, option to make the camera large.
- Same identity on iOS and Android, native navigation, gestures, materials and haptics.
- Explore widgets, lock-screen timers and configurable reminders. Keel stays on the desktop.
- Prototype: `prototypes/round-5-mobile/`.
- The visible mark does not hold up design work. Where it must remain, the art is recreated by a permitted route. No subscription, model download or credits without approval.

## Production decisions (19 December 2026)

- Creative discovery is closed. Work moves to installable apps: `apps/`, `architecture.md`, `../implementation-status.md`.
- ChatGPT artwork is adopted for the instructor. `seated-v2` passed the check and is the identity reference. Prompts: `instructor/generation-prompts.md`. Google Flow stays for exploration.
- Forward head stays hidden and may not affect scores or statistics until a method is validated.
- Sunfold's programme comes from the engine: "Seven days of moving" is the default week. The prototype's day names were samples.
