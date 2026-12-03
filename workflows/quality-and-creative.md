# Creative direction and Website Excellence Scorecard

## Before implementation

Search the relevant resources before sourcing or writing new reusable features (`workflows/resource-reuse.md`). Preserve business identity; catalog approval never replaces integrated QA, rights checks or factual verification.

Evidence first. Document actual brand mark proportion/path and rights, palette, typography, layout/voice, customer positioning, imagery, differentiators, source accessibility and strong page/behavior elements. Preserve effective identity and features. Scope: refinement (incumbent), preservation redesign (default), full visual redesign (opt-in), rebrand (owner approval). Preserve/reconstruct/refine/replace/add/remove only with reason and acceptance test.

Choose one visual thesis: name, customer fit, typography and color, layout grammar/grid/spacing, imagery/captions, signature element, nav, service/project story, credibility, interaction/motion with reduced-motion, mobile and accessibility. Professional may compare 1–2 concise alternatives; Flagship additional rendered concepts if approved, one selected implementation. Use impeccable for craft or existing source tokens when preservation-first; business-website implementation, UI/UX Pro Max for actual gap. Borrow principles, not protected designs. Reuse only appropriate components.

Anti-generic review: examine repeated card grids/rounded boxes, predictable hero layouts, badges/icons without evidence, gradients, pill overload, stock/generic photography, repetitious modules, vague copy, decorative motion, weak type and no specific point of view. Patterns aren't banned; every repeated device should earn its role. Check intentional alignment, typography/line length, spacing rhythm, color contrast, authentic imagery, real facts, mobile hierarchy. Compare selected thesis, section grammar, tokens and signature to two or three relevant recent designs only when sameness is suspected; differentiate brand-specific facts and composition, not artificial randomization. Record creative.fingerprint with traits (hero, type, palette, service_layout, process_layout, imagery, signature) and named component variants; optionally run project_workflow.py compare-design against the small sanitized fingerprint index. Exact trait overlap is a review signal, never a visual similarity score or a ban on shared behavior. Use actual representative screenshots when the signal justifies review.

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

- Scroll entrances should start when meaningful content is inside the viewport (not at the bottom edge). Start with a 20% intersection threshold and a 15% bottom inset, adapting to actual viewport/target size. Observe an intermediate state during scrolling; tune duration and stagger to remain perceptible without delaying reading. Mobile and desktop should communicate the same design intent.
- Verify load-triggered heading motion on every intended route. A branded loading entrance is optional only where it serves the brand; use local cleared assets, a brief nonblocking CSS animation, no forced waits, no focus capture, and a static reduced-motion/no-JS fallback.
- Where a project carousel adds value, reuse photo-slideshow 1.1.0 where available, support automatic advancement at both device classes, manual navigation and explicit pause, and suspend autoplay when offscreen, hidden, focused or hovered. Never require motion to access content. Test actual slide advancement and pause, not just the presence of controls. Keep the fallback gallery readable.

### Project transformation acceptance

When the asset-led plan qualifies a project, use the transformation skill. In the responsive_motion evidence record: before photograph visible before the delayed viewport-triggered featured scan; intermediate wipe; fully visible after photograph; cancellation/re-entry; desktop hover repeat; mobile scroll/tap reveal; keyboard and replay; matched project labels and source/rights, alternate-angle crossfade, and no-JS/reduced-motion fallback. Test actual client media and all existing mandatory widths. Never count a static screenshot or candidate component as live verification.
