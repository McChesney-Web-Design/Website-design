# Controlled practice deployment and acceptance results

November 29, 2026. Fictional Evergreen Practice Landscaping site using reserved example domains, no real customer or production infrastructure. Local and mocked tests only. No paid account, public deployment, new domain, DNS change, customer message or charge performed.

## Baseline and regression

Agency main baseline commit 01aeabda04872bd70e068d4011c118043e3cae84. Existing check_skills.py: 64/64 entry points, no missing/invalid; Python importer compiled; existing official Skill Creator quick validation for redesign passed. Redesign cases JSON is declarative guidance, not executable test suite; importer was not rerun because it changes vendored directories and upstream content is already pinned/hydrated. No changes to existing redesign/prospect/launch/maintenance skill bodies, vendored sources or import workflows. New routing row and separate validation added.

## Local results

| Check | Result |
|---|---|
| Original skills, importer syntax, original redesign validator | Passed at baseline |
| Seven new operations skill entry points | Passed existing official quick validator |
| Python operations unit tests | 28/28 passed locally: client isolation, configuration, approvals, missing credentials, DNS preservation, bounded public inspection, mocked empty-project creation, failed provider/CLI release, monitoring, backup, allowance and report |
| Worker form unit tests | 11/11 passed: valid provider acceptance, inputs, fixed target, origin, rate/Turnstile, malformed responses, quota, retry and duplicate-key behavior |
| Static QA | Passed for three fictional pages; intentionally broken local link failed |
| Local practice rehearsal | Passed: separate synthetic local Git repo, commits/branch and exact target/digest, build, hours update, failed QA gate, independent artifact hash restore |
| DNS dry run | One example A-record change; seven intact records, mail dependency review; protected/unrelated modifications rejected in tests |
| Mock incident threshold and recovery | Passed: one open after second failed sample; no duplicate, one recovery; no real alert |
| Mock report | 5 observations/2,880 intervals; 40% sampled, 0.17% coverage; synthetic 15/60 min used; unavailable actual traffic/form receipt |
| Browser and axe | Local Chromium download blocked, but GitHub Actions run #6 passed 9 page/viewport checks (3 pages x 360/768/1440), automated axe, keyboard, navigation, synthetic form UI and zero page errors. |
| Lighthouse | GitHub Actions run #6 on Ubuntu 24.04/runner-provided sandbox-capable Chrome: fictional loopback homepage, 3/3 runs each scored 100 performance, 100 accessibility, 100 SEO. All configured thresholds passed. Lab results only, not live website metrics. |
| QA dependency audit | `npm audit --package-lock-only --audit-level=high` on practice dependency lock reported 0 vulnerabilities at time of check; this is not a guarantee of security. |
| Remote private practice repo, live GitHub/Cloudflare deployment, domain and email | Not attempted; remote repo-creation CLI unauthenticated, no connected provider credentials/authorization established. |

Final regression: 71/71 skill entry points present; 7 new skills individually validated; Python compile and workflow YAML syntax passed. The test runner has 39 automated unit cases (28 Python + 11 Node), plus local integration rehearsal and HTML checks. Public intake and Pages provisioning were rehearsed with dry-run/mock responses only.

**Verified CI evidence:** [GitHub Actions run #6](https://github.com/dmcchesney96/Website-design/actions/runs/46308860017), commit 280ecbfc451ff0631c68a124c106c54cc292960e: all three jobs (validation, browser practice, performance practice) concluded success. Earlier browser runs uncovered two test-harness issues (explicit context and exact navigation selector) and the bundled Chrome failed its sandbox check; corrected and reran on runner-provided Chrome without disabling its sandbox.

Reproduce:

```sh
python3 scripts/check_skills.py
python3 -m py_compile scripts/check_skills.py scripts/import_skills.py operations/*.py
python3 -m unittest discover -s tests/operations -v
node --test tests/operations/forms.test.mjs
python3 examples/practice-deployment/rehearse.py
python3 operations/static_qa.py examples/practice-deployment/site
```

The synthetic dashboard and report renderer can be run against templates/operations/client-registry.example.json with examples/practice-deployment/sample-state.json and templates/operations/time-entries.example.json. No live data.

## Remaining mandatory live acceptance

Run only in an explicitly authorized test account and private repo; authorize any public publishing/domain change separately.

- [ ] Owner creates/invites accounts, approves exact test domain and budget; confirm terms, plan capabilities, permissions and MFA.
- [ ] Configure isolated private GitHub test repository, CI and client-owned Cloudflare test project. Verify workflow protection; use local operator if private environment reviewers unsupported. Check failed CI prevents release.
- [ ] Run browser QA/axe and representative Lighthouse, validate keyboard, responsive screenshots, links, metadata, console, redirects, form feedback, performance.
- [ ] Verify protected preview without credentials/in an unauthorized browser; no unofficial public preview.
- [ ] Approved practice production deployment and confirm provider ID/HTTPS; update through CI approved commit; inspect actual provider status.
- [ ] Full authorized DNS/legacy backup and mail dependency rehearsal; only approved test domain cutover. Verify root/www, DNSSEC, TLS, matched records, real synthetic mail send/receive and authentication.
- [ ] Client-specific sender, secrets, limiter, Turnstile; synthetic inquiry actual receipt and failure alert, provider dashboard, quota and privacy. Test real failure without live customer impact.
- [ ] Configure independent managed monitoring and authorized alert; controlled test outage and recovery notification, timing and coverage; renewals and backup checks.
- [ ] Record known-good provider release, approve and execute controlled restore and source reconciliation; verify functionality.
- [ ] Complete actual Essential and Professional maintenance checklist, report review, usage/time/cost and offboarding rehearsal.

**Readiness:** local starter implemented and usable for private preparation; not ready to promise managed production operations until the mandatory applicable live checks pass. No claim of live deployment, actual email receipt, real alert, or provider rollback.

## Follow-up live estimate-form evidence — November 30, 2026

A separate authorized private agency rehearsal successfully exercised the existing estimate handler on Cloudflare Workers, site-scoped managed Turnstile and a Resend sandbox sender. Static/browser and Worker unit QA passed; an isolated synthetic inquiry was accepted for delivery, and the designated inbox owner explicitly confirmed receipt. The enable switch was removed, the temporary sending-only API key was revoked, its runtime secret was deleted, and the test page confirmed sending disabled. No customer data, prospect contact, production DNS or billing change. Private evidence remains in the isolated repository; no provider/account IDs or inbox addresses are published here.

The integration capability is now proven; follow [the fast path](forms.md#proven-fast-path) instead of repeating this agency rehearsal. Per-client live approval, verified sender, recipient, failure alerting and receipt still require client-specific checks. This evidence does not imply a real client migration, domain cutover, failure alert or other production gate passed.
