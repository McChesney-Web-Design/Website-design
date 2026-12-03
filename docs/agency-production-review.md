# Production integration checkpoint

Baseline: [Website-design PR #22](https://github.com/McChesney-Web-Design/Website-design/pull/22) at eb2179d17a9fec2f1e69249c7ad247fc3b76704d and private library main at e15af4c841148eb7b4996d9310c398fa8c8b93e1. Changes are on Website-design branch feature/agency-production-packages and library branch fix/catalog-fixture-validation.

| Capability | Evidence | Remaining |
|---|---|---|
| Starter production | One-page fictional build. Package routing, evidence-led copy, assets, motion, and safe inquiry exercised. | Live prospect and signed-out launch verification. |
| Professional production | Three pages within the five-page cap. Services, gallery and interactive matched comparison exercised. | Authorized video and advanced inquiry in a real scope. |
| Signature production | Five pages. Inherited package, case study and relevant service area page exercised. The fictional homepage scored 100 in Lighthouse performance and accessibility. | Bespoke exceptions and performance of the real site. |
| Research | Existing private package and source/claims schema. A tested import reuses explicitly reviewed claims with their source links. The builder rejects unverified evidence. | Fresh real prospect discovery and rights. |
| Asset intelligence | Existing asset planner and verified content hash checks. | Transformation showcase and letter flip remain candidates. |
| Site generation | Configuration produced three offline review sites using existing layouts and verified modules. | Project-specific components and existing-site preservation use the separate established workflow. |
| Motion | Assembled websites and the private social, component and transformation suites passed local Chromium scenarios. | Recheck each client site and actual profile. |
| QA | Existing Python, form and browser tests supplemented by 63 page/viewport checks on the package fixtures. | Exact deployed release. |
| Cloudflare | Existing protected preview planning and dry-run exercised with synthetic provider observations. | Provider access, live operation, account capacity and signed-out verification. |
| Banner | Actual fixture screenshots in the canonical private composer. Smaller PNG, alt text, capture provenance and output hashes added. | Stable customer-facing hosting and fetch verification. |
| Gmail | Canonical HTML and plain text rendered offline with simulated gates. | Authorized Gmail connector and saved draft visual verification. |
| Persistence/handoff | Private state, stage hashes, package and scoped revision used. | Verify access before any cross-tool handoff. |
| Maintenance | Versioned export and validation. Simulated subscription and actual local attachment bytes updated the Starter build without new research. | Maintenance repository was not visible to the connected identity. Confirm the consumer, real intake and authorized release. |

PR #22 is the consolidation base. Its six recorded checks passed at that head. The heads of #20 and #21 are ancestors. The changes in #7, #9, #12, #15, #16, #18 and #19 were reconciled into new commits. Confirm their acceptance criteria against the final reviewed branch before closing them. Keep PR #22 and follow-ups in review. Public sharing and live customer deployment remain separate decisions.

The changes reuse the existing planner, verification, catalog, outreach renderer and Cloudflare process. They add no paid API, new agency controller, registries or website runtime dependencies. The measured photo-revision plan checked one route and skipped business research. Actual model credits were unavailable.

Before live tests, verify hard zero spend controls, current free capacity, approved target repositories and Workers, and authority to connect native Cloudflare Builds. The GitHub app returned 404 on the proposed maintenance repository and 403 when checking organization membership and private Actions settings. These responses cannot establish whether the proposed repository exists or whether a different authorized owner can access it.

## Reproduce or continue

Run locally from Website-design. Choose fresh, isolated fixture paths.

    python3 -m unittest discover -s tests -p 'test_*.py'
    python3 -m unittest discover -s tests/operations
    node --test tests/operations/forms.test.mjs
    python3 examples/production/rehearse.py "$fixture_root" --library "$resource_library"
    python3 examples/production/rehearse_handoff.py "$fixture_root/starter" "$fixture_root/attachment-fixtures"
    python3 scripts/maintenance_handoff.py validate "$fixture_root/starter/.agency/maintenance-fixture.json"

Serve each fixture on loopback and run scripts/check_private_demo.py, scripts/browser_qa.mjs, and examples/production/verify-browser.mjs against it. Use the private renderer with actual local captures for the banner fixture. Simulated provider and email flags are confined to fixtures and do not represent real approvals.

Suggested handoff for Codex or an equivalent coding agent at standard speed and moderate reasoning:

> Start from the current Website-design feature/agency-production-packages and library fix/catalog-fixture-validation commits. Read this checkpoint and review open PRs. Reuse the fictional build and test evidence. Recover authorized first-prospect facts and existing research. Verify Cloudflare connectivity, hard spend controls, project scope and approvals before a harmless live rehearsal. Verify signed-out access and stable banner delivery before saving a prospect draft. Confirm the authorized maintenance consumer and exercise it against the versioned handoff before attempting live intake or launch. Record actual evidence and exact blockers in private state.
