# Managed website operations architecture

Status: starter implementation, November 29, 2026. The existing presales/design system remains unchanged. This post-sale layer is separately callable via website-operations.

## Ownership and isolation

| Component | Owner and location | Reason |
|---|---|---|
| Agency toolkit | This public repository | Only reusable code, skills, examples and validation |
| Client website | Separate client-owned private GitHub repo | Access, source and release lifecycle isolated |
| Cloudflare | Client-owned account and separate project/Worker | Client owns billing/domain/hosting; token cannot operate elsewhere |
| Domain and email | Client-owned registrar/DNS and existing mail provider | Do not migrate mail by default |
| Inquiry delivery | Client-owned Resend account and verified sending subdomain, fixed recipient | No shared sender keys or shared inquiry data |
| Monitoring | Private agency managed-service account, approved endpoints only | Independent availability checks and authorized alerts |
| Registry/logs/backup copies | Agency private workspace + independent encrypted backups, client access as agreed | No client records in this public repository |

Start with JSON registry, CLI and offline HTML dashboard; a private shared spreadsheet may be added only if collaboration needs justify it. Use one client per account; do not mass-create accounts or evade limits. Account holder creates/invites agency; MFA, scoped account-specific credentials, separate DNS role, quarterly access review. Provider usage is client-owned; agency sells skilled care, not free-tier access. Review terms with each owner; legal templates are drafts.

## Product choice

Prefer Workers Static Assets for new builds (official [recommendation](https://developers.cloudflare.com/workers/best-practices/)); Pages remains supported for existing deployments and simple static compatibility requests. Pages Direct Upload permits explicit gated GitHub deployment; choosing it cannot later be converted to Git integration without a new project. Existing Git-integrated Pages: disable automatic production builds until controls reviewed or use a protected main branch; do not migrate unrelated projects. Worker form requires rate-limit binding, explicit routes, secrets; use a single canonical origin. Pure Pages sites without server functionality use Pages; if embedding the Worker backend use approved same-origin route and separately test, otherwise move to Workers Static Assets. No live deployment is implied.

## Release flow

```mermaid
flowchart TD
  A["Private client branch"] --> B["CI build and QA; no production secrets"]
  B --> C{"QA passes?"}
  C -- No --> D["Fix and retest"]
  C -- Yes --> E["Local or verified protected preview"]
  E --> F["Approval of exact commit and artifact"]
  F --> G["Protected production release"]
  G --> H["Smoke, provider ID and log"]
  H --> I["Known-good inventory and monitoring"]
  H -- Failure --> J["Incident and approved restore"]
```

Production release is opt-in; local operator release script needs written approval digest and verified backup; GitHub template requires protected production environment and explicit dispatch. Default local staging is loopback or private artifact. Never use production credentials in pull-request jobs. Production environment capability varies by GitHub plan; if not supported use local manual deploy. Never publish an unofficial preview.

## Data and failure boundaries

Each website uses the minimum approved data. No password sharing; secret references, never values in registry. No card/health fields. Form sends plaintext to provider, with provider retention and authorized mailbox policy reviewed. No local storage of inquiry bodies. Monitoring logs only approved paths, status, timestamps, certificate days and duration; no page body stored. Do not log tokens, customer IPs or submissions. Back up release content, source/lockfiles, DNS/redirects and configuration, not credentials; dynamic data has separate encrypted restoration process and agreement.

No unattended DNS changes, purchases, public publication, customer communication, access revocation, billing or destructive work. Proof of approval is independently verified by operator; JSON approval is binding by digest, not an authentication system. All client assets and logs must stay private.

## Implementation boundaries

The CLI validates targets, plans bounded public discovery and dry-run DNS, checks exact Git commit/build, verifies backups, tracks observations/time and renders reports. Empty Pages project creation has a scoped approval-gated adapter; deployment requires existing authorized provider account/project and tested client setup. Worker bootstrap/domain attach/rollback remain operator actions with approval; only local and mocked tests existed at initial handoff. Real form receipt, preview access, region/runtime limits, live DNS, monitor alert routing, remote restore and end-to-end CI must be tested before onboarding a paying customer. See practice-results.md.
