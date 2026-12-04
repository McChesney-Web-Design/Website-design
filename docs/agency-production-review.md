# Production integration checkpoint

Verified main baselines are Website-design at 959695aabc426f55e7993709d2822eb65d015caa and the private library at fe0e74135a6bc358a59c46250dea2b6fa9b8bbae. The merged [Website-design PR #23](https://github.com/McChesney-Web-Design/Website-design/pull/23) includes [PR #22](https://github.com/McChesney-Web-Design/Website-design/pull/22). The private [library PR #7](https://github.com/McChesney-Web-Design/agency-resource-library/pull/7) merged after catalog, reusable fixture and browser checks ran locally.

| Capability | Evidence | Remaining |
|---|---|---|
| Starter production | One-page fictional build. Package routing, evidence-led copy, assets, motion, and safe inquiry exercised. | Live prospect and signed-out launch verification. |
| Professional production | Three pages within the five-page cap. Services, gallery and interactive matched comparison exercised. | Authorized video and advanced inquiry in a real scope. |
| Signature production | Five pages. Inherited package, case study and relevant service area page exercised. The fictional homepage scored 100 in Lighthouse performance and accessibility. | Bespoke exceptions and performance of the real site. |
| Research | Existing private package and source/claims schema. A tested import reuses explicitly reviewed claims with their source links. The builder rejects unverified evidence. | Fresh real prospect discovery and rights. |
| Asset intelligence | Existing asset planner and verified content hash checks. | Transformation showcase and letter flip remain candidates. |
| Site generation | Configuration produced three offline review sites. The paid candidate path uses an exact approved contact and retains noindex. A separate fictional redesign preserved the brand asset, service URL, deep link and browser interaction. | Project-specific components still require verified fit and site QA. |
| Motion | Assembled websites and the private social, component and transformation suites passed local Chromium scenarios. | Recheck each client site and actual profile. |
| QA | Existing Python, form and browser tests supplemented by 63 page/viewport checks on the package fixtures. Professional and Signature ran the guided inquiry entirely offline. | Exact deployed release. |
| Cloudflare | Existing protected preview planning and dry-run. Read-only customer-share verification binds the exact approval, homepage bytes, provider observation and clean desktop/mobile captures. A separate indexing copy requires exact approval and was tested with a canonical sitemap and a 301 on loopback. | Authorized provider access and an actual signed-out verification run when a project is selected. |
| Banner | Actual fixture screenshots in the canonical private composer. Smaller PNG, alt text, capture provenance and output hashes added. | Stable customer-facing hosting and fetch verification. |
| Gmail | Canonical HTML and plain text rendered offline. Outreach validation checks the verified recipient, exact preview, actual conversation for follow-up, hosted image evidence, and plain-link fallback. | Authorized Gmail connector and saved draft visual verification. |
| Persistence/handoff | Private state and stage hashes, explicit consolidated revision tracking, and a machine-readable handoff with exact Git source, reusable artifacts, next stage and scoped runtime matching. | Supply private access and spend observations for each receiving tool. |
| Maintenance | Versioned handoff and exact-approval intake into a local registry. Simulated subscription and actual attachment bytes updated one Starter page without new research. New care terms coexist with unchanged legacy contracts. | Independent maintenance repository access, authorized intake and live release. |

GitHub marked #22 merged through the combined change. The heads of #20 and #21 are ancestors. The changes in Website-design #7, #9, #12, #15, #16, #18 and #19 were reconciled into new commits. Confirm their individual acceptance criteria before closing any that remain open. Public sharing and live customer deployment remain separate decisions.

The changes reuse the existing planner, verification, catalog, outreach renderer and Cloudflare process. They add no paid API, new agency controller, registries or website runtime dependencies. The measured photo-revision plan checked one route and skipped business research. Actual model credits were unavailable.

Before live tests, verify hard zero spend controls, current free capacity, approved target repositories and Workers, and authority to connect native Cloudflare Builds. The GitHub app returned 404 on the proposed maintenance repository and 403 when checking organization membership and private Actions settings. These responses cannot establish whether the proposed repository exists or whether a different authorized owner can access it.

## Reproduce or continue

Run locally from Website-design. Choose fresh, isolated fixture paths.

    python3 -m unittest discover -s tests -p 'test_*.py'
    python3 -m unittest discover -s tests/operations
    node --test tests/operations/forms.test.mjs
    CHROMIUM_PATH="$(command -v chromium)" python3 examples/production/check.py "$fixture_root" --library "$resource_library"
    python3 scripts/maintenance_handoff.py validate "$fixture_root/starter/.agency/maintenance-fixture.json"

The fixture runner builds each package, serves it on an ephemeral loopback port, runs the structural, browser, motion and anonymous rendering checks, then rehearses the maintenance photo update. It saves local report and capture files. Use the private renderer separately with the exact local captures for the banner fixture. Simulated provider and email flags are confined to fixtures and do not represent real approvals.

Suggested handoff for Codex or an equivalent coding agent at standard speed and moderate reasoning:

> Start from the approved main commits above and the existing private project ledger. Generate the continuation with scripts/project_handoff.py. Reuse current artifacts and test evidence. Verify receiving-tool project access and zero additional spending before moving work. Verify Cloudflare connectivity, exact scope and approvals before any live rehearsal, and signed-out access plus stable banner delivery before saving a prospect draft. Confirm the authorized maintenance consumer before live intake. Keep exact evidence and blockers in private state.
