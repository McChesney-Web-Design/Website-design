# Monitoring, maintenance and reporting

## Monitoring

Recommended starting service: UptimeRobot private account, approved site home and key endpoints, no public status page. Its published free plan supports commercial use, 50 monitors and five-minute intervals at time of research; verify terms, actual alert types and retention before enabling, then use paid tier only with approval. Configure one primary website monitor plus contact/key page as appropriate (not POST submissions). Alert to authorized agency account. Confirm outages and recovery by controlled test, then review business-hours inbox. Track missing check intervals and coverage. Domain and TLS expiry, broken links, deployment failures and form checks need separate reviewed data sources; do not imply every check is covered by a single uptime monitor.

For private on-demand checks: `python3 operations/ops.py --registry private/client-registry.json check CLIENT` performs plain HTTPS GET of approved paths, validating certificate and reporting status, response time and expiry; it does not follow redirects, crawl, scan vulnerabilities or send forms. Store JSON privately. Review redirects manually and check canonical destination. Use `monitor-record CLIENT private/state.json private/sample.json` to ingest client observations in timestamp order; two consecutive failed samples open incident, next success closes; duplicates/out-of-order samples rejected. Do not treat an event printed by a local mock as a real alert. Feed scheduler-managed private check logs/monitor exports into state only after validating mapping and timestamp. Store monitoring histories for at least report period; export monthly before 10,000-observation cap. UTC slots are used for coverage. Local CLI is not a continuously running service.

GitHub Actions cron is a best-effort fallback only; scheduled jobs can be delayed/dropped, and 15-minute checks use ~2,880 runs/month. Do not rely on it for sole availability alerting. Uptime Kuma requires an independently maintained always-on host, backup, patching and alert configuration. Upptime's issue/status approach creates privacy and scheduling concerns; no public deployment. At scale, managed monitor budget or approved independently hosted service.

Optional private batch checker: `python3 operations/monitor_all.py --registry private/client-registry.json --state-dir private/operations-state` previews scope; add `--execute` only for authorized monitored clients. Schedule on an approved always-on host at e.g. 7,22,37,52 minutes past the hour if needed, with private output/log storage, one scheduler, freshness check and authorized alert integration. It bounds concurrency, prevents overlapping runs, stores per-client evidence and emits deduplicated events; it does not send notifications itself. Review a stale lock after confirming no job is running. Prefer independent managed alerts as primary.

## Incident procedure

1. Confirm site, exact client and monitor freshness. Check provider dashboard, approved key paths and certificate. Do not infer origin failure from CDN.
2. Open a private incident record with detection, evidence and customer impact. Deduplicate and apply the customer’s signed acknowledgment commitment. Business hours are Mon–Fri 9–5 Eastern excluding holidays unless separately agreed. Acknowledgment does not guarantee resolution or round-the-clock staffing.
3. Compare releases, provider status, recent DNS changes, integration quota, email provider errors. Fix in separate branch or prepare approved rollback; never perform production changes without approval.
4. After authorization, restore or release, independently verify availability, HTTPS/redirects, mail/form as appropriate. Record timeline and recovery. Follow up with client only after communication approval. If monitoring stops, treat coverage as unknown and restore monitor rather than count gaps as uptime.

## Backup and restoration

At release and monthly, record commit, lockfile, exact built artifact/manifest SHA, deployment ID, routes/redirects, raw DNS export, config, approved assets, integration settings and encrypted secret references (not secrets). Keep private source and independent encrypted versioned copies accessible to owner. Proposed retention: last 3 known-good releases plus monthly snapshots for 12 months; review data retention/contract, restore test quarterly. Provider deployment history is not independent backup. GitHub source is not database or email backup. For dynamic systems, separately scope encrypted database dumps/versioned object assets, migration versions, recovery point/objectives and tested restore in isolated environment.

`ops.py backup CLIENT BUILD NEW_BACKUP_DIR PLAN_JSON` verifies artifact digest and makes a new backup. `ops.py verify-backup CLIENT BACKUP_DIR` verifies hash and exact client. Restore to fresh private working directory, confirm hash, review provider rollback process in deployment.md. Never overwrite current live files blindly. Test missing/tampered artifacts and record blocked recovery.

## Care scope and intake

- Review monitor alerts/coverage, TLS certificate/renewal and domain records (owner confirms renewal).
- Review deployment failures, known-good releases, backup inventory and evidence of independent backup.
- Review dependency/security update advisories for managed source, run agreed routine fixes in approved branch, run tests and release with approval. No offensive scans or exploitation.
- Review critical links, contact page reachable, incidents and technical health. Log unavailable checks.
- Track completed, blocked and owner-review items and actual time. Approve extra work separately.

New agreements follow the [versioned care catalog](../../workflows/care-plans.json): Essential $39 for 30 minutes and a three-business-day acknowledgment, Business $79 for 90 minutes and a two-business-day acknowledgment, and Growth $149 for 180 minutes and a next-business-day acknowledgment. A higher allowance replaces lower terms. Existing registries without a plan version keep legacy pricing and time limits. Do not migrate signed agreements automatically. Agency defect corrections during the included launch support period do not draw down paid content time.

Use `operations/maintenance_intake.py` to review a verified handoff, the exact customer target and a separately verified subscription. Start with the [intake evidence template](../../templates/operations/maintenance-intake.example.json). Run without `--apply` to get the plan hash. With written approval, add `--apply --approval PRIVATE_PATH`. The exact-plan approval expires and the registry is checked for duplicate client, domain, repository and account. Applying prepares an onboarding record. Provider settings, billing, monitoring activation and customer messages still have their own gates. The `--fixture` switch requires both a fictional handoff and a private registry explicitly marked as a fixture.

Scope any additional operations in the agreement. Examples include an authorized synthetic inquiry receipt test, representative Lighthouse/monthly SEO checks, and a draft client report based on observed results. Disclose unavailable data and review any message before sending.

## Portfolio and reports

Copy template registry to private workspace. Never commit real registry to the agency repository. `ops.py portfolio` calculates active contract MRR (not receipts). Store approved contact references/permissions/renewals, provider IDs, latest deployment, form/monitor/backup state, report status, open incidents/tasks and expenses. Per-client state files and allowed URLs only.

```sh
python3 operations/ops.py --registry private/client-registry.json allowance CLIENT private/time-entries.json 2026-11
python3 operations/ops.py --registry private/client-registry.json report CLIENT private/state.json private/time-entries.json 2026-11
python3 operations/render.py --registry private/client-registry.json dashboard > private/dashboard.html
python3 operations/render.py --registry private/client-registry.json report CLIENT private/state.json private/time-entries.json 2026-11 > private/draft-report.md
```

Review report and fill authorized measured data using templates/operations/monthly-report.md; print/export private PDF if desired. Monthly checklist is in templates/operations/maintenance-checklist.md. Sample synthetic report is provided. For current calendar-month allowance use local Eastern work dates in entries. Monitoring coverage uses full UTC month: expected 96 slots/day, observed unique slots, worst result if multiple checks in a slot. Coverage and sampled availability are distinct and not SLA. No incident details, costs, PII or dashboard published publicly.

## Offboarding

Confirm authorized owner, cancellation date, billing and handoff scope in writing. Inventory ownership and ensure owner has repository/domain/hosting/provider access. Transfer client-approved code, build documentation, backups, DNS/config, releases and access details through approved private channels. Verify receipt, restoration instructions and continuing website/mail/forms. Then separately approve pausing monitoring/agency access revocation, ending billing and deleting data per retention. Never delete client production resources or suspend domain because of cancellation; keep private evidence.
