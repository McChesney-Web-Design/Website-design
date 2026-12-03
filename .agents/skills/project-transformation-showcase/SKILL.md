---
name: project-transformation-showcase
description: Assess company website and social media assets during research and planning, detect authentic before-and-after project pairs, and automatically plan and implement a premium responsive transformation showcase when suitable; also select appropriate hero, gallery and proof assets. Use for new sites, redesigns, demos, portfolios and relevant visual revisions.
---
# Asset-led design and project transformations

## Research and plan automatically
Use authorized company website, social posts, owner-supplied media and verified review sources. Inventory the best original assets first. For each asset record existing ledger id, kind, reference, rights and rights_evidence; add source URL/date, caption evidence, dimensions, quality and intended role. Store all client data privately. Use these optional fields on photo ledger records:
- `project_id`: stable ID shared only by images confirmed to be the same project.
- `phase`: before, after, progress, or finished.
- `pair_verified`: true only after evidence confirms same property/project and temporal order.
- `viewpoint`: same, different, or unknown; set same on both only after visual crop alignment review.
- `quality`: usable or poor; require usable for auto-selection.
- `role`: project, hero, team, equipment, process, detail, logo, or other.
- `caption_reference`: post URL or owner-supplied evidence; paraphrase original captions into accurate short stories.

Do not infer pair identity just from a similar house or filename. Deduplicate and reject unrelated, low-quality, synthetic-as-real, or unlicensed photos. A public post does not imply reuse permission. Record access/rights gaps, including blocked social posts; never bypass access controls. Do not require owner input for known facts.

Run the existing planner after updating assets. Its asset_feature_plan is derived from evidence fields, not image recognition. If a usable, verified, rights-cleared pair exists, automatically plan the featured transformation within agreed design/build scope; with multiple pairs, plan compact secondary cards. If only one pair exists, omit redundant cards. If no eligible pair, use finished-project gallery, detail photography, process/team proof or another supported asset-led feature; never invent before/after work. A rights-blocked pair is an opportunity pending approval, not usable media. Record implementation or justified exclusion in creative.asset_feature_decisions and reuse-review. Audit/discovery-only scope produces recommendations, not code.

## Build behavior
Search the catalog for project-transformation-showcase first; candidate versions are not approved for vendoring. Otherwise reuse media-motion 1.0.0 comparison and photo-slideshow 1.1.0, with a scoped independently tested extension. Match the site branding and use one prominent comparison plus compact cards/thumbnails. If many projects, reuse the approved carousel for selection/navigation without competing swipe gestures; do not auto-advance while visitors read or interact. Include concise factual case stories and source links where appropriate, then route to the site's primary CTA.

Featured: observe the actual image (roughly 50% visible, adapted for tall images). Show before first; wait about 1200ms after meaningful visibility and decoding, then scan over 2800ms, finish on full after. Cancel pending/in-progress motion when offscreen or hidden; retry incomplete reveal on return; run once per page visit after completion. Provide replay and optional accessible manual comparison; interaction cancels automation. Secondary cards: fine pointer hover after 150–250ms, reveal over 1000–1600ms, return on exit; repeat. Keyboard/tap controls work independently. On coarse pointers, trigger each card once upon meaningful viewport visibility, after 600–900ms, stagger visible cards; preserve vertical scrolling and offer replay. Detect capabilities rather than assuming by screen width. Matched angles use wipe; confirmed different/unknown viewpoint uses labeled crossfade or side-by-side, never false alignment. No constant loops. Reduced-motion users get static finished results and explicit before/after access. No JS leaves both labeled photos readable. Optimize local responsive images; do not hotlink temporary social URLs.

## Other asset opportunities
Use high-quality cleared video for optional hero with poster and pause; multiple authentic finished photos for a project slideshow/gallery; real team/process/equipment imagery for credibility and service explanation; verified customer language for testimonials; verified social profiles for the existing animated-social-links skill. No automatic choice overrides scope, brand, conversion clarity, rights, or accessibility.

## QA and learning
Follow mandatory responsive_motion gate at all seven widths and test actual time-sampled states, delayed visibility, offscreen cancellation, hover/re-entry, mobile reveal/replay, keyboard, manual interruption, alternate angles, captions, no-JS/reduced motion and performance. Record actual results or untested. Reuse approved versions only; sanitize new reusable code and propose candidate PRs with tests and no client data. Capture useful timings and fixes through existing continuous-improvement skill. Never auto-merge, publish, or spend.

## Candidate component contract and evidence traps

The private agency-resource-library transformation candidate uses `.mwd-transform`, `data-role="featured|secondary"`, and `data-mode="scan|crossfade|finished"`. Treat this interface as provisional until library PR #6 passes real-browser verification and is approved. Do not vendor a candidate. Use a vetted comparison fallback where appropriate. Finished-only cards use a static photo on touch and a restrained optional desktop hover treatment; record a missing before image rather than inventing one. Keep captions honest about intermediate work versus completed results.

For approved compatible versions, verify decoded images, meaningful viewport visibility (adapt to tall media), cancellation on leaving or hiding, native Before/After/Replay buttons and range controls, no duplicate controllers or competing gestures, and state readback at intermediate and final positions. Test rapid scrolling, manual interruption, keyboard, touch, reduced motion and no-JS fallback. Timing defaults are starting points, not a requirement to animate ordinary photos. Follow the agency's purposeful motion standard and use the existing resource approval workflow.

General research lessons: a social carousel thumbnail or a caption mentioning a before is not the before photograph. Inspect every actual file, reject truncated or invalid downloads, confirm genuine same-project temporal order, and distinguish low-resolution evidence from approved publication assets. Flag visible private addresses, property identifiers and third-party properties for rights/privacy review. Verify current accreditation independently from stale posts. Store prospect-specific evidence only in private project workspaces.
