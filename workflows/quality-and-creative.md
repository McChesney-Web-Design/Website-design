# Creative direction and Website Excellence Scorecard

## Before implementation

Search the relevant resources before sourcing or writing new reusable features (`workflows/resource-reuse.md`). Preserve business identity; catalog approval never replaces integrated QA, rights checks or factual verification.

Evidence first. Document actual brand mark proportion/path and rights, palette, typography, layout/voice, customer positioning, imagery, differentiators, source accessibility and strong page/behavior elements. Preserve effective identity and features. Scope: refinement (incumbent), preservation redesign (default), full visual redesign (opt-in), rebrand (owner approval). Preserve/reconstruct/refine/replace/add/remove only with reason and acceptance test.

Choose one visual thesis: name, customer fit, typography and color, layout grammar/grid/spacing, imagery/captions, signature element, nav, service/project story, credibility, interaction/motion with reduced-motion, mobile and accessibility. Professional may compare 1–2 concise alternatives; Flagship additional rendered concepts if approved, one selected implementation. Use impeccable for craft or existing source tokens when preservation-first; business-website implementation, UI/UX Pro Max for actual gap. Borrow principles, not protected designs. Reuse only appropriate components.

Anti-generic review: examine repeated card grids/rounded boxes, predictable hero layouts, badges/icons without evidence, gradients, pill overload, stock/generic photography, repetitious modules, vague copy, decorative motion, weak type and no specific point of view. Patterns aren't banned; every repeated device should earn its role. Check intentional alignment, typography/line length, spacing rhythm, color contrast, authentic imagery, real facts, mobile hierarchy. Compare selected thesis, section grammar, tokens and signature to two or three relevant recent designs only when sameness is suspected; differentiate brand-specific facts and composition, not artificial randomization. Record creative.fingerprint with traits (hero, type, palette, service_layout, process_layout, imagery, signature) and named component variants; optionally run project_workflow.py compare-design against the small sanitized fingerprint index. Exact trait overlap is a review signal, never a visual similarity score or a ban on shared behavior. Use actual representative screenshots when the signal justifies review.


### Contractor composition and motion

Use the customer task and asset evidence from `workflows/discovery.md` to decide the first screen, the proof that follows it and the closing action.

- **Banners.** Put the service, location and one primary action in the first view. For a strong job photo, use a restrained overlay only where the crop leaves room for readable text. Switch to a split or stacked text-and-image layout if a phone crop hides the subject or makes text hard to read. Repeat the primary action after useful proof and in the final CTA. Give the final banner one clear line, action and brief supporting detail when needed.
- **Photos.** Give the best work image more space than supporting images. Use one strong crop, a smaller supporting view or a close-up, and a caption that explains the work, scale or finish. Use smaller responsive images for phone service cards. For galleries, reserve image space and preserve clear controls. Use sequential photos for unmatched angles, with accurate captions for each stage.
- **Copy.** Use real HTML for headings and actions, with labels customers recognize. Place text beside complex images or below them when it explains what to notice. Give the photo room when the caption tells the story. Remove decorative numbering, generic slogans and repeated copy that the photo or nearby heading already communicates. Keep ordinary headings, testimonials and urgent contact information stable.
- **Motion.** Choose one focal motion treatment where it adds value. Use direct, stable contact on urgent pages. In project-led builds, favor a deliberate gallery interaction. For a simple service page, a short final-CTA underline or whole-phrase reveal can be enough. Keep hover shimmer optional on fine pointers. Provide touch and keyboard equivalents for informative interactions, keep content visible with reduced motion, and preserve manual selection if a gallery rotates.
- **Review.** Compare first view, proof and final CTA at matched phone and desktop widths. Check crops, text contrast, contact, focus, overflow and reduced motion in the rendered build. If photo placement changes, compare cold mobile image requests, transfer and timing. Report browser behavior separately from lead impact.


For multipage sites, carry the same visual system into each buyer route and verify proof and action per page type. Use the [all-tier blueprint](evidence-led-website-blueprints.md) for route and component decisions.

**Button labels:** Use clear text without decorative arrows in calls to action, service links, and estimate buttons on mobile and desktop. Keep icons or chevrons only where they explain a real control, such as disclosure or carousel direction. Check reused components as well as new markup.

### Starter delivery checklist

- Build one substantive page using the real logo, authentic company work imagery, sourced trade/location, and the [discovery brief](discovery.md#starter-is-a-complete-real-company-page). Reserve space for a strong work photo and place one useful proof item immediately after the opening. Add a short service section and a clear closing action. A text-led opening may be right for the evidence, but it is not an exemption from providing authentic project imagery on the page.
- Urgent builds prioritize a stable call action. Real `tel:` links in paid candidates require the approved production contact; demos show the verified contact path without placing calls. Planned builds prioritize the short estimate path: the existing example flow sends nothing, and the contact section is reachable without JavaScript. Avoid competing sticky buttons, generic slogans, or hiding content when effects do not load.
- Review the rendered opening at phone, tablet and desktop widths: trade, coverage, proof and CTA must be legible; verify local image loads, alternate crops, 44px touch targets, navigation and keyboard, overflow and contact behavior, no-JS/reduced motion and exact preview content before handoff. Keep comparison controls, carousels and substantial motion out unless they serve a verified task within scope. Record failures and actual evidence, never a fixture pass as a client pass.

**Social profiles.** When verified profile facts exist, render the shared header-corner and footer groups with a small “Follow us” label. Reuse the approved icon renderer and reveal engine. Check header entry, footer re-entry, native links and reduced motion. Omit unverified destinations; never use a generic Maps search as a Business Profile.

## Two layers

1. Deterministic: build; offline page/link/image/metadata/schema/SEO consistency; browser all in-scope routes and navigation/forms/overflow/console; automated axe, keyboard, manual accessibility; lab performance for representative page types; privacy/config review for actual authorized environments; visual regression screenshots with same viewport/state and known source/build hashes. Reuse existing operations QA, local preview gate, Playwright, Lighthouse and axe, not a new system per project. Build and test in client workspace; no intrusive probing. Record scope, commands, versions, evidence and actual results. No known critical gates may be waived by score.
2. Judgment: view actual rendered home plus representative page archetypes at 360/768/1440px and menu/contact states, unique/risky pages as needed. Inspect hero/proof/midsection/footer, brand, photo crops, visual thesis, original composition, hierarchy/CTA and credibility. Functional checks still cover every in-scope page. Professional: substantive critique, correct consequential issues in one batch, focused verification; stop when only low-value taste remains. Critical defects always fix or report blocked.

## Scorecard (100)

| Dimension | Points | Evidence |
|---|---:|---|
| Visual design/craft | 20 | 5 visual thesis/identity, 5 hierarchy/type, 5 composition/rhythm, 5 imagery/detail; actual screenshots |
| Brand authenticity | 15 | 5 mark/color/type fidelity or approved new identity, 5 authentic proof/imagery, 5 voice & preservation; rights and baseline ledger |
| SEO/local readiness | 20 | 5 intent/architecture, 5 titles/descriptions/canonical, 5 URL/redirect/sitemap, 5 useful credible local content/schema as applicable |
| Mobile/accessibility | 15 | 5 responsive/layout, 5 axe/contrast/labels, 5 keyboard/focus/manual tasks |
| Conversion | 10 | 5 clarity/trust/call to action, 5 functional inquiry/navigation path and error/feedback |
| Performance | 10 | 5 measured representative lab performance, 5 optimized images/fonts/scripts and stability; real-user metrics if actually available |
| Content/credibility | 10 | 5 consequence claims traced, 5 specificity/helpfulness/voice |

Score each dimension only with evidence and mark judgment, measurement or mixed. Unknown gets null, not points; aggregate total only when all assessed. 90 target Professional; 95 aspirational, not guaranteed. Mandatory gates independently pass: build, internal links, critical function, company claims, required images, horizontal overflow, navigation, form behavior/no collection, verified actual private preview, metadata, accessibility testing, defensive security-sensitive configuration review. Only truly absent form can be N/A with rationale. Failed/untested gate is not ready. Do not award automatic 100/100 merely because a smoke test succeeded. Use project_workflow.py score and validate --launch. Scorecard evaluates evidence, not public ranking or conversion success. Actual security and accessibility are never certified by tool alone.


## Mandatory responsive motion gate

For applicable businesses, verify header and footer social links using `.agents/skills/animated-social-links/SKILL.md`: same verified profile destinations, header load pop-in and footer scroll fade-up on mobile and desktop, keyboard/touch access and static fallback. Record absence of each unavailable profile; never use guessed links. Pending resource approval is a motion blocker, not a passing test.

Before build, inventory intended hero, rotating keywords, scroll reveals, counters, image transitions, carousels and interaction feedback. Select approved compatible resources first; record which elements should move at each device class and what replaces hover on touch. Use purposeful motion rather than adding gratuitous effects. Small viewport alone is not a reason to disable motion. Respect reduced motion, preserve essential text without JavaScript, keep overlays nonblocking, reserve space for longest rotating text, wrap safely, and use transform/opacity; pause repeating effects offscreen, when hidden and on explicit pause. Keep form and navigation fully accessible.

Before preview, run real-browser temporal tests of representative motion at **320, 375, 390, 430, 768, 1024 and 1440px**. Observe intermediate and settled states, not just screenshots. Verify no horizontal overflow or consequential layout shifts and that touch, keyboard, reduced-motion and no-JS modes remain usable. Test the actual build; capture matched screenshots and where supported recordings or time-sampled DOM/animation evidence. Verify autoplay pause and restoration where applicable, and record browser/viewport, build hash, commands, expected and observed state, failures and any intentionally static effects. Measure representative performance; do not infer smoothness on real phones from desktop emulation.

Record qa.gates.responsive_motion with status pass/fail/untested and evidence references to the private QA artifacts. Pass requires all seven widths, motion temporal observations, applicable interaction/keyboard checks, reduced-motion and no-JS fallbacks; otherwise fail or untested. A design with little motion still requires intentional documented decisions and verification; N/A is not permitted. Existing planner validation blocks sales-ready and launch until this gate passes. No browser available means untested, not pass.

### Motion pacing and interaction acceptance

**Purposeful motion and conversion hierarchy (required design review).** Use the motion library as a toolbox, not a checklist. For every planned effect, identify what it communicates or which action it supports. Remove competing decorative effects, especially on narrow/touch screens, and keep the first viewport legible immediately. Default to the following unless the brand or customer explicitly warrants a different treatment:

- Hero: one signature text effect at a time; keep neighboring text stationary. If using a one-shot typewriter, reserve the full phrase's space, avoid deletion loops, and hold the completed phrase. Replay on return to the hero only when intentionally requested; honor reduced motion and prevent offscreen replay.
- Touch: ordinary photography, including service-card photos and portraits, should normally remain stationary; do not replace desktop hover with obligatory scroll zooms or pans. Preserve meaningful user-controlled showcases such as carousels and before/after comparisons. Desktop hover and approved desktop entrances may remain when they serve the design.
- Section headings: favor static text or a short, restrained entrance on mobile (roughly 4–8px travel, 300–500ms, minimal stagger and no overshoot). Keep credibility and owner introductions gently expressive when appropriate; do not animate every heading. Review cards may retain a purposeful entrance distinct from their heading.
- Final call to action: reserve emphasis for the primary conversion goal. Move a wrapping heading as a single visual unit rather than independently staggering its words; avoid collisions, clipping, bounce or scale that makes text hard to read. A separate underline/accent reveal is acceptable. Keep contact controls visible and usable.
- Homepage length: keep proof, services and necessary objections; compress long process narratives into a short summary with a descriptive link to a full process page when one exists. Do not remove important content or change a client's agreed information architecture without a reason.

Acceptance: compare desktop and touch versions independently at the existing required widths; check actual intermediate frames for competing motion, overlap, photo movement, and heading wrap. Verify any intentionally static content is visible without animation, carousel controls still work, CTA is reachable sooner when shortened, and reduced-motion/no-JS behavior is preserved. Record intentional differences rather than treating them as missing mobile parity.


- Scroll entrances should start when meaningful content is inside the viewport (not at the bottom edge). Start with a 20% intersection threshold and a 15% bottom inset, adapting to actual viewport/target size. Observe an intermediate state during scrolling; tune duration and stagger to remain perceptible without delaying reading. Mobile and desktop should communicate the same design intent.
- Verify load-triggered heading motion on every intended route. A branded loading entrance is optional only where it serves the brand; use local cleared assets, a brief nonblocking CSS animation, no forced waits, no focus capture, and a static reduced-motion/no-JS fallback.
- Where a project carousel adds value, reuse photo-slideshow 1.1.0 where available, support automatic advancement at both device classes, manual navigation and explicit pause, and suspend autoplay when offscreen, hidden, focused or hovered. Never require motion to access content. Test actual slide advancement and pause, not just the presence of controls. Keep the fallback gallery readable.

### Project transformation acceptance

When the asset-led plan qualifies a project, use the transformation skill. In the responsive_motion evidence record: before photograph visible before the delayed viewport-triggered featured scan; intermediate wipe; fully visible after photograph; cancellation/re-entry; desktop hover repeat; mobile scroll/tap reveal; keyboard and replay; matched project labels and source/rights, alternate-angle crossfade, and no-JS/reduced-motion fallback. Test actual client media and all existing mandatory widths. Never count a static screenshot or candidate component as live verification.
