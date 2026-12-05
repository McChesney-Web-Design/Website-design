# Production integration checkpoint

Verified main baselines are Website-design at 959695aabc426f55e7993709d2822eb65d015caa and the private library at fe0e74135a6bc358a59c46250dea2b6fa9b8bbae. The merged [Website-design PR #23](https://github.com/McChesney-Web-Design/Website-design/pull/23) includes [PR #22](https://github.com/McChesney-Web-Design/Website-design/pull/22). The private [library PR #7](https://github.com/McChesney-Web-Design/agency-resource-library/pull/7) merged after catalog, reusable fixture and browser checks ran locally.

| Capability | Readiness | Evidence | Remaining |
|---|---|---|---|
| Starter production | Partially operational | One-page fictional build. Package routing, evidence-led copy, assets, motion, and safe inquiry exercised. | A project-specific live review and release. |
| Professional production | Partially operational | Three pages within the five-page cap. Services, gallery and interactive matched comparison exercised. | Authorized video and advanced inquiry in a real scope. |
| Signature production | Partially operational | Five pages. Inherited package, case study and relevant service area page exercised. The fictional homepage scored 100 in Lighthouse performance and accessibility. | Bespoke exceptions and performance of the real site. |
| Research | Partially operational | Existing private package and source/claims schema. A tested import reuses explicitly reviewed claims with their source links. The builder rejects unverified evidence. | Project-specific sources and rights when an authorized project is selected. |
| Asset intelligence | Verified for fixture inputs | Existing asset planner and verified content hash checks. | Transformation showcase and letter flip remain candidates. |
| Site generation | Verified on loopback | Configuration produced three review sites. The paid candidate path uses an exact approved contact and retains noindex. A fictional redesign preserved the brand asset, service URL, deep link and browser interaction. | Project-specific components still require verified fit and site QA. |
| Motion | Verified on fixtures | Assembled websites and the private social, component and transformation suites passed local Chromium scenarios. | Recheck each client site and actual profile. |
| QA | Verified on fixtures | 63 page/viewport checks across the packages. Professional and Signature ran the guided inquiry offline. A changed build invalidates QA and release evidence until the verified bytes are restored or the new build is reviewed. | Verify the exact deployed release. |
| Cloudflare and customer-share URL | Live verification blocked | Protected preview dry-run and customer-share proof checks bind approval, homepage bytes, provider observation and desktop/mobile captures. The exact-approval indexing copy passed with a canonical sitemap and a 301 on loopback. | Authorized Cloudflare access, verified free capacity and a signed-out release check on the approved target. |
| Banner | Verified locally | The canonical private composer rendered actual fixture captures with alt text, capture provenance and output hashes. | Stable customer-facing image delivery and verification. |
| Gmail | Live verification blocked | Canonical HTML and plain text rendered offline. Outreach validation checks the recipient, preview, follow-up conversation, hosted image evidence and plain-link fallback. | Authorized Gmail draft access and visual verification of the saved draft. |
| Persistence and handoff | Verified on fixtures in [PR #24](https://github.com/McChesney-Web-Design/Website-design/pull/24) | Uses exact Git source, reports whether the source commit contains the active ledger, reuses current artifacts and carries the next step and its access requirements. The interruption rehearsal invalidates and restores release evidence. | Supply verified access and spend observations for the exact receiving runtime and project. |
| Maintenance | Partially operational | Versioned handoff and exact-approval intake into a local registry. Simulated subscription and actual attachment bytes updated one Starter page without new research. New care terms coexist with earlier contracts. | Independent maintenance repository access, authorized intake and live release. |

## Earlier pull requests

GitHub marked #22 merged through the combined change. The heads of #20 and #21 are ancestors. The following reviews compare the open feature proposals with the current `main` behavior.

| Website-design PR | Review of `main` |
|---|---|
| [#7](https://github.com/McChesney-Web-Design/Website-design/pull/7) | The current renderer omits the generic sales research page and keeps its sources in the internal report. The sales-kit regression covers both outputs. |
| [#9](https://github.com/McChesney-Web-Design/Website-design/pull/9) | The current standards and planner preserve authentic source assets and the protected Cloudflare workflow, including explicit preview opt-out. Source-policy and automatic-preview tests passed. Unattended provider provisioning still needs a live check. |
| [#12](https://github.com/McChesney-Web-Design/Website-design/pull/12) | The research-only entry point, package builder and evidence schemas are present. The production importer validates reuse of a reviewed research claim with its source. Fresh external source verification remains project-specific. |
| [#15](https://github.com/McChesney-Web-Design/Website-design/pull/15), [#16](https://github.com/McChesney-Web-Design/Website-design/pull/16) | Proposal instructions and release checks use the private approved template and composer, protect draft-only scope and require an exact signed-out link. The real Gmail draft remains a live acceptance item. |
| [#18](https://github.com/McChesney-Web-Design/Website-design/pull/18), [#19](https://github.com/McChesney-Web-Design/Website-design/pull/19) | The feature planner and transformation skill route rights-cleared evidence to the build. The private transformation component was exercised in Chromium. Its catalog entry remains a candidate, so production keeps the verified comparison fallback. |

The seven branches remain open for separate disposition. Public sharing and live customer deployment require their exact approvals.

The changes reuse the existing planner, verification, catalog, outreach renderer and Cloudflare process. They add no paid API, new agency controller, registries or website runtime dependencies. The measured photo-revision plan checked one route and skipped business research. Builds, QA, capture, banner rendering and evidence matching run deterministically. Source judgment, creative decisions and review of unusual client needs still use an agent. Actual model credits were unavailable and the checks incurred no additional spend.

Before live tests, verify hard zero spend controls, current free capacity, approved target repositories and Workers, and authority to connect native Cloudflare Builds. The GitHub app returned 404 on the proposed maintenance repository and 403 when checking organization membership and private Actions settings. These responses cannot establish whether the proposed repository exists or whether a different authorized owner can access it.

## Reproduce or continue

Run locally from Website-design. Choose fresh, isolated fixture paths.

    python3 -m unittest discover -s tests -p 'test_*.py'
    python3 -m unittest discover -s tests/operations
    node --test tests/operations/forms.test.mjs
    CHROMIUM_PATH="$(command -v chromium)" python3 examples/production/check.py "$fixture_root" --library "$resource_library"
    python3 scripts/maintenance_handoff.py validate "$fixture_root/starter/.agency/maintenance-fixture.json"

The fixture runner builds each package, serves it on an ephemeral loopback port, runs the structural, browser, motion and anonymous rendering checks, then rehearses the maintenance photo update. It saves local report and capture files. Use the private renderer separately with the exact local captures for the banner fixture. Simulated provider and email flags are confined to fixtures and do not represent real approvals.

The regression suites cover rejected over-scope builds, missing or changed assets, unsupported claims, unverified spending controls, missing approval, simulated provider failure, blocked outreach and state reuse after interruption. In the local recovery rehearsal, an intentionally broken link failed structural and Chromium QA. Restoring the known-good file passed all six page/viewport checks and preserved the non-transmitting inquiry. The main baseline passed both the [agency checks](https://github.com/McChesney-Web-Design/Website-design/actions/runs/47369660903) and [operations checks](https://github.com/McChesney-Web-Design/Website-design/actions/runs/47369660906).

Suggested handoff for Codex or an equivalent coding agent at standard speed and moderate reasoning:

> Start from the approved main commits above. Review PR #24 for the continuation tool and recovery checks. Generate the continuation with scripts/project_handoff.py from the existing private ledger. Reuse current artifacts and test evidence. When an authorized project is selected, verify Cloudflare and Gmail access and the zero-spend controls. Use the exact Worker and private repository with the existing release approval. Verify signed-out access and banner delivery before saving an approved draft. Confirm the independent maintenance consumer before live intake. Keep exact evidence and blockers in private state.
