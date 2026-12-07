---
name: website-operations
description: Orchestrate authorized post-sale website hosting, migrations, deployment, client updates, forms, backups, incidents, care plans, reports, portfolio management and offboarding.
---
# Website operations

Before client source changes, promotion or deployment, apply [release continuity](../../../workflows/release-continuity.md): resolve the permanent branch and Worker, use fresh remote baseline, preserve approved features, and require candidate-bound QA and exact active release evidence before completion. Preserve existing approval and no-deploy gates.
For authorized presales Worker previews, use `docs/operations/autonomous-cloudflare.md` before any provider operation. Native Workers Builds, independent private GitHub repositories, fail-closed preview protection and permanent $0 additional cost are required. Existing post-sale release and DNS approvals remain separate.
Read AGENTS.md, standards/agency-standards.md, docs/operations/architecture.md and docs/operations/owner-manual.md. Confirm operation, exact client ID, private repository, domain, environment, plan and authorization. Never infer the target from a similar business name. No credentials or real client records in the agency's public repository. Use only authorized access; never probe vulnerabilities or enumerate unrelated infrastructure.

Route to:
- Infrastructure discovery or domain migration: inspect-client-infrastructure, migrate-managed-website.
- New client: onboard-website-client for requirements, then manage-client-portfolio for private intake.
- Deploy, update, or restore: deploy-managed-website; reuse launch-client-website for quality and acceptance.
- Forms (including contractor estimate requests): configure-managed-forms; use the proven fast path and existing templates instead of rerunning the agency practice deployment. Keep presales simulation offline and require one actual authorized inbox receipt per new live client setup.
- Outages, backups and periodic maintenance: operate-managed-website; reuse maintain-client-website.
- Care plan tracking and reporting: manage-client-portfolio and operate-managed-website.
- Offboarding: manage-client-portfolio.

Read the routed skill, relevant runbook, templates and only provider docs needed for the current operation. Reuse verified defaults and evidence; do not rediscover unchanged capabilities or repeat full rehearsals. Start with dry-run/inspection, collect evidence, verify costs and authorization, stop before external changes unless explicitly approved. Use `python3 operations/ops.py --help` for deterministic local checks; no credentials required for practice. Never equate a prepared template, mock test, provider acceptance or scheduled job with actual live success. Record client, approved scope, exact target, evidence, timestamps, errors and next action privately.

Before solving a nonroutine technical problem, consult the targeted agency-continuous-improvement lookup (hosting, form, launch, technical or actual issue topic). After a significant resolved issue, consequential feedback or completed release, record a project learning event and automatically perform its focused closeout. Reuse the existing project's manifest; do not create duplicate client records. Routine health checks and minor maintenance do not need retrospectives. Propose or implement tested toolkit changes only on authorized branches; never publish client details or modify core production controls silently.
