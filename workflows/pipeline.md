# Agency pipeline and deliverables
1. Discovery: verified shortlist (source, date, public facts and unknowns).
2. Audit: evidence-backed scores, same-viewport screenshots, current destination checks for each important CTA/service link, and actionable issues. Separate cached/indexed content from current rendered pages. Record both URL and label; verify moved routes via current navigation/sidebar or sitemap, mark stale titles and conflicts, and identify the highest-impact repair before redesign.
3. Demo: private, clearly unofficial responsive homepage source (quick concept) or full multi-page demo via redesign-website; no real submissions.
4. QA: run build, enumerate every built route, validate directory index links and cross-page fragments (`python3 scripts/check_static_demo.py <build-dir>` for static private concepts), then test each route in a browser at the required widths. Verify primary CTA navigation, keyboard/menu and demo-form behavior with fictional input, including the no-JS fail-closed path. Log real outcomes and limitations (the static gate is not browser, accessibility certification, access-control or performance testing). Confirm access before sharing.
5. Proposal: draft offer with scope, price, timeline, ownership, revisions and exclusions. If the business already has a mostly functioning, attractive site, offer a scoped repair alternative alongside a full redesign. Frame evidenced problems and expected benefits without guessing lost revenue. Approval required before sending.
6. Onboarding: signed scope, permissions, brief, verified content/asset rights, migration baseline.
7. Production: code in private client repo; testable build and genuine integrations, accessible UI.
8. Launch: explicit authorization, DNS backup and rollback, verified public URL, handover.
9. Maintenance: consented analytics, documented checks, recommended changes, approved updates.
Each stage can be requested independently. Work only to authorized stage. No public client artifacts in this repository.
