---
name: animated-social-links
description: Add verified Facebook, Instagram and Google Business Profile links with staggered animated header and footer icons. Use for every McChesney Web Design new website, redesign, shared header/footer revision, social link request or website release QA.
---

# Animated Social Links

1. Research official business profiles and confirm identity, location and destination; record evidence privately. Omit missing or unverified URLs. Google must lead to the actual business profile or reviews rather than generic search. Do not invent handles.
2. Read the agency toolkit `workflows/resource-reuse.md`. Search the private agency-resource-library catalog for `animated-social-links` (1.0.0) and its required `headline-drop-bounce` (1.0.0) dependency. Use approved or verified versions only. If the social resource remains a candidate, report the review/QA blocker; do not promote silently. Use accessible static links pending approval rather than omit verified profiles.
3. Vendor the approved assets locally via existing resource reuse, verify hashes, and follow `components/social-links/1.0.0/README.md`. Keep one private profile JSON mapping with keys facebook, instagram, google. Generate header and footer HTML with `python render_social.py profiles.json header` and `python render_social.py profiles.json footer`. Use shared layouts on all pages. Include CSS after reveal.css and defer reveal.js once. Do not reimplement the animation, add CDN libraries, or hotlink private assets.
4. Style to the client's brand; show header icons popping in on page load and footer icons fading upward once as they enter view. Keep mobile icons visible, reachable, 44px tap targets, legible contrast, no overlap with navigation/CTA. Use authorized platform marks or clear accessible identifiers. Static anchors must work without JavaScript; honor reduced motion and keyboard focus.
5. Check each actual href and manually confirm each profile destination for both groups. Perform the agency responsive_motion gate (320, 375, 390, 430, 768, 1024, 1440px), with intermediate/settled motion, keyboard, touch, reduced motion, no-JS and overflow checks. Record actual evidence and status. Unavailable browser means untested, never pass. Do not deploy or merge without existing approval gates.
6. Record the social feature decision in the normal reuse review; if no verified profiles exist, omit both groups and record the reason. Keep one canonical component and update only the mapping for each new company.
