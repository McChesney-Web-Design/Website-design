# Managed website operations manual

The agency toolkit handles post-sale website operations separately from your existing prospecting and redesign system. You can talk to it naturally; the agent will route to website-operations. It is a toolbox, not a live continuously running service.

## Before the first sale

1. Review current draft care plan and this branch's research, security boundaries and practice results.
2. Create a separate **fictional, private practice** GitHub repo and an authorized Cloudflare test project; no real customer, public launch, paid account, purchased domain or DNS change without decision. Select an existing test domain/subdomain you own and explicitly approve its use. Configure authorized practice Resend mailbox, Turnstile, monitoring and browser QA. Ask the agent to complete the live acceptance checklist. No test customer data.
3. Decide whether to stay with local release approval (no paid GitHub required) or approve a plan supporting independently enforced private CI deployment reviews. Confirm monitor and budget configuration.
4. Only after all relevant checks pass, accept a first client, signed scope and plan; have the client create and own accounts, invite you as appropriate. Do not collect passwords. Keep private records in separate private workspace.

## Requests you can give the agent

| Prompt | Expected output | Approval |
|---|---|---|
| Inspect the hosting and domain configuration for this business | Evidence, platform recommendation, access needs | Read-only authorization; no DNS edits |
| Onboard client ACME on Professional Care | Private intake, registry and checklist | Signed scope and delegated access |
| Prepare ACME for production deployment | Build/tests, local preview, exact commit/asset hash, plan | Review and approval before publish |
| Migrate ACME's existing domain | Complete zone comparison, mail-safe plan and rollback | Explicit domain/DNS change window |
| Update ACME's hours | Branch, QA, preview, time allowance, release plan | Approved edit and release |
| Check all managed sites | Private dashboard, monitoring coverage, incidents | Approved URLs/service only |
| Run Essential Care for all eligible clients | Internal monthly checklist and unresolved items | Approval before changes |
| Run Professional Care and draft reports | Essential plus SEO/performance, synthetic form test, update time and draft report | Authorized mailbox test; separate report-send approval |
| Investigate ACME's website outage | Evidence, incident log, recovery option | Restore only after explicit approval |
| Restore ACME's previous website | Known-good version and restore plan | Explicit exact restore approval |
| Offboard ACME | Owner handoff, backups, access transfer and cancellation checklist | Approve revocation/deletions/billing separately |

Example: open the repo in Codex or ChatGPT with GitHub access, say “Run website-operations for client exact-ID. Prepare the change to hours, run tests, show me a private preview and proposed release. Stop before production.” Review actual plan. Then explicitly approve exact commit, build and target, never just “do everything” if account/permissions unknown.

## Where to look

- [Architecture](architecture.md), [research](research.md), [deployment](deployment.md), [migration](migration.md), [forms](forms.md), [maintenance](maintenance.md), [practice results](practice-results.md).
- Registry, onboarding, approval, update logs, draft agreements, checklists and reports: templates/operations.
- Deterministic commands: operations/ops.py --help, operations/inspect_infrastructure.py --help, operations/provision.py --help, operations/release.py --help, operations/monitor_all.py --help and operations/render.py --help.

## Pricing and support

Design $1,500–$2,500 one-time, complex work separately quoted. Essential $49/month, Professional $99/month with 60-minute minor content allowance. Routine technical managed-site maintenance, not unlimited content or functionality. No 24/7 humans or guaranteed uptime; providers, domains, email and paid additions separately agreed. Keep real labor/expenses for first three clients and revisit pricing. Proposed business-hours/response targets in service scope; do not promise beyond capacity.
