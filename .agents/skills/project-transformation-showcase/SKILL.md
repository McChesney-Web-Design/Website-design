---
name: project-transformation-showcase
description: Add a "See the Difference" before/after project showcase with an automatic featured transformation, desktop hover reveals, and mobile scroll reveals, using authentic client photography. Use whenever a prospective or existing client has authentic before/after project photography — landscaping, hardscaping, construction, concrete, grading, remodeling, restoration, painting, cleaning. If the client has only finished photos, build finished-project cards instead and record which before photos to request from the owner.
---

# Project Transformation Showcase

Build the showcase from the client's own project photos. Never from stock,
never from generated images, never by pairing photos from different
properties. If no verified before/after pair exists, build finished-project
cards instead and record `before: null` in the config — do not fake a
comparison.

The canonical component is
`components/project-transformation-showcase/1.0.0/` in the
agency-resource-library (status: candidate — see its TESTING.md; nothing
is verified until the browser scenarios pass in real Chromium). It is a
scoped extension of the media-motion 1.0.0 comparison technique
(`.mwd-compare` clip-path position): one controller per card,
`.mwd-transform`, with `data-role="featured|secondary"` and
`data-mode="scan|crossfade|finished"`. Scan moves `--mwd-position`
(clip-path wipe); crossfade moves `--mwd-opacity`; finished cards pan a
single photo. Demo assets are agency-original SVG illustrations, never
client work.

1. Identify authentic project transformation photographs. Start from the
   business's own public posts (Facebook, Instagram) and its photo library.
   Record for each candidate: post URL, date, town, caption verbatim,
   slide count, and which slide is which state. A caption that says
   "Swipe for the before!" is evidence a before exists; it is not the
   before photo itself. First slides only are not a pair — carousels hide
   later slides.
2. Research original captions. Copy them verbatim into the research file
   first, then condense them into project stories in the business's own
   voice. Keep the customer problem, the work done, and the result. Drop
   hashtags as evidence: a hashtag (e.g. `#weedcontrol`) is not a performed
   service. Drop engagement counts as facts; they are rough signals only.
3. Verify photograph pairing. Same property, same project, owner-labelled
   before vs. after. Compare the two images yourself: same house, same
   framing, same viewpoint. Different house numbers, towns, or dates mean
   different properties — do not pair across posts. If the "after" is an
   intermediate state (cleared dirt, pre-seed, year-1 lawn), caption it as
   exactly that, never as a finished result.
4. Select an appropriate comparison mode. Matched framing and angle →
   `data-mode="scan"` (clip-path wipe with the divider). Different angles
   or framing → `data-mode="crossfade"` (opacity) or clearly labelled
   side-by-side. Never force a scan across incompatible photographs. No
   verified before → `data-mode="finished"`: a single photo with a
   cinematic pan, labelled "Finished project".
5. Create an automatic featured transformation. One large featured project
   only (`data-role="featured"`, `data-mode="scan"` or `"crossfade"`).
   The engine waits until both photos decode (`data-ready`), then observes
   the media itself with an IntersectionObserver (threshold list
   0–1; visible means the intersection is at least 50% of the image
   height, capped at 45% of the viewport) → ~1200 ms delay on the before
   photo → ~2800 ms reveal with easing → after stays visible. Once per
   visit (`complete` flag). Do not start any timer on page load. Scrolling
   away cancels a pending or mid-animation run and resets to before;
   returning re-triggers cleanly. State is visible on the card as
   `data-progress` (0–100) and `data-endpoint` at either end. Manual input
   (Before/After/Replay/range) interrupts automatic movement permanently
   for that visit.
6. Implement desktop hover-triggered secondary transformations. Compact
   cards, before photo first, subtle "reveals a transformation" cue. Fine
   pointer only (`(hover: hover) and (pointer: fine)` — never screen width
   alone): 200 ms delay, ~1300 ms reveal, stays revealed while hovered,
   graceful 450 ms return on leave, repeatable. Keyboard: native
   Before/After buttons jump to either end, the range slider moves the
   comparison (arrow keys; End jumps to after), Replay re-runs the reveal.
   All controls are native `<button>`/`<input type="range">` elements.
7. Implement mobile scroll-triggered secondary transformations. Touch
   devices get the same experience with different triggers: each card
   reveals when it becomes sufficiently visible (per-card
   IntersectionObserver, 750 ms delay plus 180 ms per card index, capped
   at 3, so the before photo is noticed first), tap Replay re-runs it, and
   Before/After buttons show the original again. Never trigger all cards
   at once. Preserve normal vertical scrolling; the range input uses
   `touch-action` so comparison drags do not fight scrolling.
8. Adapt timing and visibility triggers. Defaults live in the component's
   `sample-config.json` (featured delay 1200, duration 2800; secondary
   hover 200/1300; mobile 750 + 180 stagger; visibility ~50%). Adjust
   from actual browser testing, not from taste: too fast reads as a
   glitch, too slow reads as broken. Cancel pending timers on scroll-away,
   tab-hide, and manual input (the engine's `stop()` bumps a generation
   counter so a stale animation frame cannot resume); prevent duplicate
   triggers with per-card state (`data-progress`, `data-ready`,
   `data-revealed` for finished cards).
9. Write accurate, compelling project stories. Title, short problem,
   accurate summary of completed work, verified service tags, date/town,
   link to the original post. Retain the company's voice; improve clarity
   only. Do not invent locations, testimonials, materials, results, or
   services. If a photo shows a house number, flag it for owner
   confirmation before publishing. If a source photo is low-resolution,
   say so in the visible UI (badge + note), not only in a comment, with a
   swap-in path for the owner's originals.
10. Create clean and compact multi-project layouts. One featured project,
    then a grid of compact cards, then one clear CTA (estimate/contact).
    Avoid stacked oversized sections, generic blue arrows, unnecessary
    buttons, and heavy borders. Full-width featured on mobile; no
    horizontal overflow at 375/390/430 px.
11. Validate accessibility, desktop, and mobile functionality. Run the
    gate in the component's TESTING.md — the automated scenarios are
    `tests/transformation-showcase-browser.mjs` (Playwright, 320/375/390/
    430/768/1024/1440 px: featured auto scan, delay, after visible,
    hover repeat, keyboard, manual compare, replay; mobile scroll
    reveals, stagger, tap replay, no overflow, no console errors;
    reduced motion; no-JS static pair). Then run the manual checklist in
    the same file: rapid scroll past and return, leaving mid-animation,
    image loading, no layout shift, no regressions. Distinguish live
    browser testing from automated/static checks. Never claim mobile
    verification that did not happen.
12. Reuse existing components efficiently. Vendor
    `project-transformation-showcase/1.0.0` via the normal resource-reuse
    workflow; verify file hashes against `catalog.json`. Extend the
    media-motion comparison technique — do not rewrite it and do not load
    a second comparison controller for the same images. Keep one canonical
    component; per-client changes are configuration and photos, not forks.
    Record the reuse review, the photo-permission status, and any
    `before: null` cards. For a larger portfolio that needs a carousel,
    reuse the approved photo-slideshow 1.1.0 separately; do not attach
    carousel swipe handlers to comparison controls.

## Workflow decision rule

Whenever a prospective or existing client has authentic before/after
project photography, evaluate whether the transformation showcase would
strengthen the website and help prospective customers understand the
company's capabilities. Relevant industries: landscaping, hardscaping,
construction, concrete, grading, remodeling, restoration, painting, and
cleaning. If the client has only finished photos, build finished-project
cards (`data-mode="finished"`, `before: null`) and note which before
photos to request from the owner — the cards upgrade to comparisons
without code changes when the photos arrive.

## Mobile animation standard (mandatory, agency-wide)

Every website must provide an intentional, optimized, professional mobile
experience that retains the key visual and interactive features of its
desktop experience. Desktop animations must not simply disappear on mobile.
Adapt interaction triggers instead: desktop hover reveals become mobile
scroll or tap reveals; desktop pointer comparisons become mobile touch
comparisons; desktop headline animations retain mobile equivalents;
desktop carousels support touch interaction; desktop automatic
transformations remain automatic on mobile. Mobile behaviour may differ
technically, but the intended professional experience must remain
equivalent. Accessibility, reduced-motion preferences, performance, and
device limitations take precedence.

This standard is already documented in the agency workflow
(`workflows/quality-and-creative.md`, "Mandatory responsive motion gate",
and `standards/agency-standards.md`); this skill applies it — no
workflow edit is needed for it. The gate already requires, before build,
an inventory of which elements move at each device class and what
replaces hover on touch, and it records `qa.gates.responsive_motion` as
pass/fail/untested with "no browser available means untested, not pass".
So a component that loses its signature animation on mobile fails the
gate even if the layout is clean, and no mobile animation is claimed
verified without a live check at 375/390/430 px.

## Lessons learned (Mountain Ridge Landscapes, Dec 3, 2026)

- **The before slide is the bottleneck.** All 12 local gallery images were
  first slides only; 9 of 12 posts were carousels whose later slides were
  never downloaded. There was no verified before/after pair on disk at all
  ("zero before photos in the pack"). Plan the retrieval request first —
  original files, labelled before vs. after — before promising a featured
  scan.
- **Facebook embeds expose almost nothing.** The connector returns one
  thumbnail per post, no carousel slide list. A later embed pass yielded
  two low-res (526 px) photos per post, one of which was a 22-byte invalid
  file. Treat embed copies as placeholders pending the owner's originals.
- **A pair claim can be wrong on re-check.** Post 2 (mulch/sod) was first
  recorded as a verified pair from a slide summary; viewing both embed
  photos showed finished work in both. The showcase was corrected to a
  finished-project card. Always view both images yourself before labelling.
- **Crossfade for different angles.** The one real pair (wooded area,
  Matthews) had different viewpoints, so the featured slot uses crossfade,
  not scan. The before is a 526 px embed copy; the page says so in the UI.
- **Captions over-promise.** Filenames like `07_wooded_area_before_after`
  and `12_full_reset_before_after` contain only one state each; the "after"
  in 12 is bare dirt with a skid-steer still on site. Judge the image, not
  the filename. One "after" (landscape design, 03) may be a rendering, not
  a finished-planting photo — confirm before using it as proof of work.
- **House numbers are a flag, not a detail.** Numbers (5055, 967, 10269,
  2017) are legible in several photos. Flag them for owner confirmation;
  do not silently publish private-residence identifiers.
- **BBB accreditation trap (again).** Mountain Ridge is BBB A+ rated but
  NOT accredited (live profile, Dec 2, 2026); its own May 2025 post
  claimed accreditation. Never write "BBB Accredited" from a stale snippet
  or the business's own post — verify the live profile every time.
- **Permission is separate from publicity.** Public Facebook/Instagram
  posts are not permission for commercial website use. Daniel confirmed
  Dec 3, 2026 that Jared (the owner, a friend) is okay with the photos
  being used; for a church property (Myers Park Presbyterian, Post 3)
  get the property's OK too. Post 3 was left out of the showcase because
  its caption names no service and no before/after.
- **Finished cards are a legitimate fallback.** With zero verified pairs,
  the honest build is one crossfade feature (the single real pair) plus
  finished-project cards with `before: null` — each upgradeable later
  without code changes.
- **A candidate already existed.** The library already held a candidate
  `project-transformation-showcase` (PR #6) when this build landed; the
  client work extended it (finished mode, docs, honesty rules) instead of
  duplicating it. Always check the catalog first.
