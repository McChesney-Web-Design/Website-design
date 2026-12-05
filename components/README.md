# Small original component starter

The authoritative catalog for these originals is `components/catalog.json`. Search and vendor selected versions using `scripts/resource_library.py`; see `workflows/resource-reuse.md`. Do not duplicate these canonical files in the private library.

Use only what serves the client's identity. All files here are original agency reference implementations, no third-party code/assets. This is **not** a uniform site template. Study or adapt the semantic HTML in site_parts.py to HTML/Astro/your existing stack; pass escaped, verified content. Shared base.css handles accessibility/layout defaults, and the two skins show radically different type, composition and palette. Replace illustrative visual assets with approved authentic company photography for a real client. Illustrations must be labeled.

| Piece | Variants / use | QA |
|---|---|---|
| Header/nav | Field ledger or centered editorial wordmark; responsive wrapping, current-page state, skip link | keyboard, mobile wrapping, every route |
| Hero | split survey-style or centered image-led editorial; one clear next step | 360/768/1440, image dimensions/alt, heading/CTA focus |
| Services | numbered rows with concise details or image/editorial feature list; no automatic cards | relevant verified copy, links, heading hierarchy |
| Project/process | case/detail sequence with labeled illustration or real image | approved actual case/rights, no fabricated proof |
| Estimate panel | preset project choice, local-only feedback; no names/emails in demo | keyboard, status, no network/collection; paid forms use operations/forms |
| CTA/footer | bold field panel or understated editorial closing | accessible contrast, navigation/disclosure |

Copy base.css and choose/modify or replace a skin. Reuse behavior, not brand or visual sameness. For a genuine before/after comparison show authorized matched images side by side with equivalent captions; avoid heavy sliders unless useful. Add trust detail only from verified fact ledger. No external resources/trackers or new dependencies. Use local static check, browser axe, responsive screenshots and relevant QA. Existing operations forms remain the approved paid production baseline. Example builds: examples/agency-v2/build.py.

Rendered review lesson: avoid fixed narrow heading measures at medium widths; let longer service labels wrap naturally and use specific link text. The same semantic list and process components can use distinct editorial vs numbered/grid composition; compare declared design traits and actual screenshots before reusing a visual skin.


### Evidence-led one-page Starter

In a one-page Starter configuration for `scripts/build_client_site.py`, set `starter_experience` with `journey` (`urgent-service` or `planned-project`), verified `coverage_fact` (field `service_area`) and short verified `proof_fact`. Set the actual company `logo` and a standard `pages[0].image` with authentic asset ledger entries. Optionally add a `proof_image` figure and a local `mobile_asset` referencing a verified mobile crop. Urgent mode also takes a verified `phone_fact` in international format. Review calls never dial; the approved live contact can dial in a paid candidate. Planned review retains the existing no-send example. New real Starter review builds must supply this configuration. Existing paid-candidate configurations and internal fixtures remain readable.

Use the [Starter research standard](../workflows/discovery.md#starter-is-a-complete-real-company-page) and [rendered acceptance checklist](../workflows/quality-and-creative.md#starter-delivery-checklist). An internal fixture demonstrates behavior, not client delivery.
