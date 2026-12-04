# McChesney Web Design production workflow

Website-design owns planning, assembly, testing and launch handoff. The private resource library owns reusable components, the outreach template and banner. Each customer has a private project repository with its own source ledger and portable output. The maintenance system consumes a verified handoff when available.

| Owner request | Workflow |
|---|---|
| Build a Starter website for this business. | One-page scope. Verify the identity, services, assets and contact details, then assemble and test. |
| Prepare a Professional website and sales kit. | Up to five substantive pages. Use deeper service content, galleries, and paired images or video when the evidence supports them. |
| Redesign this site with Signature. | Inventory existing routes and functionality. Add case studies and localized pages when justified, within the ten-page scope. |
| Research this business only. | Prepare the existing private research package. |
| Change the homepage headline. | Reuse the existing state and check only affected routes, then preserve release gates. |
| Make the demo customer-shareable. | Verify rights and the exact protected release, confirm approval, then test its stable URL while signed out. |
| Prepare a sales email. | Reuse verified captures and the approved template, then prepare and verify the Gmail draft when authorized. |
| Launch the approved site. | Verify the exact tested change, approvals, provider, DNS/email safeguards and rollback. |
| Prepare a maintenance handoff. | Export verified production state for the maintenance reviewer. |

Commercial scope and execution intent are separate. The [package catalog](../workflows/commercial-packages.json) contains pricing, scope, revision rounds and 30 days of agreed-scope defect correction. Introductory prices apply to the first five paying customers, then the owner reviews future pricing. The approved care plans are Essential Care ($39 for 30 minutes), Business Care ($79 for 90 minutes), and Growth Care ($149 for 180 minutes). Their acknowledgment commitments are three business days, two business days and next business day respectively. Higher allowances replace lower ones. Agreed-scope defects in the first 30 days after launch use their own support terms.

## Agent operations

1. Find the existing private client project first. Use project_workflow.py init or plan with the intended task and the explicitly named commercial package. The agent can pass the owner's phrase to --request to extract its named package. Keep review-only, research-only and revision requests bounded. Use the existing preview opt-out when requested.
2. Follow the business discovery skill. Record classified facts, sources, asset provenance, use rights and hashes in private state. To reuse a completed research package, select reviewed claim IDs for the current project and run scripts/import_reviewed_research.py with workspace-relative research and mapping paths. Each mapping supplies a claim_id, fact_id and field. The selection names the project_id and sets reviewed to true. Review the dry run before applying. The importer preserves the whole verified claim and requires resolution of any owner action. Preserve existing routes or record approved redirects. Include only substantive in-scope routes and review each SEO title and description.
3. Build a private .agency/site.json from the source ledger using the [fixture generator](../examples/production/rehearse.py) as a shape example. Select and adapt one of the approved layouts to the brand. Use explicit section and media choices. Vendor headline-drop-bounce for motion, animated-social-links for verified profiles, and media-motion for approved interactive comparisons. Record reuse and any skipped features.
4. Run scripts/build_client_site.py with the private workspace, configuration path and a fresh relative output directory. Save the JSON output as build evidence. The result is a portable static review build with a non-transmitting inquiry and preview indexing safeguards. Serve it on loopback for local QA. Custom systems still use the established agent-led build workflow.
5. Test the exact build using the structural demo gate and locked browser dependencies. Check temporal motion, keyboard, touch, reduced motion, no JavaScript and overflow at relevant widths. Capture the reviewed desktop and mobile views. Keep client data, evidence and provider metadata outside the served directory.
6. Prepare the sales kit from that same version. A first website uses actual desktop and mobile captures. A redesign uses annotated original and deployed views. Run the private banner renderer with actual captures and verified provenance. Check the image and stable signed-out preview before creating a real outreach draft. Sending requires a separate authorization.
7. For maintenance, export using scripts/maintenance_handoff.py only after verified production launch. Match the private deployment evidence to the recorded release and current approved build. Validate the output before import. A contract export never enrolls a customer.

Professional and Signature can use the guided inquiry example. It reuses the verified business interactions component with preset choices and no browser form, personal data or live endpoint. When including testimonials, record both attribution and reuse permission. For customer-share requests, use the [exact-release checklist and probe](operations/autonomous-cloudflare.md#customer-share-release-gate-required-after-approved-demo-deployment). Record a customer's consolidated cycle with project_workflow.py record-revision. Use agency-defect for correction work so it does not consume discretionary rounds. Produce a private owner report with scripts/project_completion.py and a machine-readable handoff with the same command using --format json. Reports show unverified and blocked states instead of generating a link or assuming a stage passed.

For an existing site, use the [preservation and SEO staging checks](../workflows/seo-and-claims.md#preservation-and-approved-indexing) against the authorized original and the revised output. For an approved paid project, the static builder's `--target paid-candidate` generates a still-noindex candidate with an explicitly approved verified phone or email instead of the demonstration inquiry. Select `production_contact_fact` in the private site configuration and record `approvals.production_contact` with the approved fact ID and its exact project ledger digest. The builder does not connect a form provider. Approval for production indexing and release still applies to the exact reviewed candidate.

## Agent handoff

Preserve the exact repo, branch, commit, package, populated private project ledger, evidence files, completed and blocked stages, approvals, and next verification in the private progress record. Resume the existing plan and rerun affected or stale stages only. Use scripts for build, QA, hashing, assets and banner composition. The handoff command emits a copyable prompt or JSON:

    python3 scripts/project_handoff.py --workspace "$project_dir"
    python3 scripts/project_handoff.py --workspace "$project_dir" --observations .agency/runtime-capabilities.json --format json

Supply only current, dated capability evidence for that exact private project using the [example](../templates/runtime-capabilities.example.json). Put the preferred verified host first. The command recommends a host only if it matches the stage, private project access and verified zero additional spending. Unavailable or stale checks remain visible. A Gmail connector match additionally requires an existing reviewed draft artifact and verified signed-out preview. A handoff does not grant approval to change a provider or send anything. See the [checkpoint](agency-production-review.md) for the entire workflow.

If the ledger is missing from the reported commit or its bytes differ, transfer the current ledger through the authorized private project channel. A checkout of that commit alone will miss the current state. When the build changes, the handoff withholds its earlier QA and signed-out proof. Restore verified files for an interrupted run or record and test the new build before using the release evidence.
