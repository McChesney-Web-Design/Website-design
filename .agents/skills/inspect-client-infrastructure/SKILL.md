---
name: inspect-client-infrastructure
description: Identify public website hosting, DNS, CMS and email-dependency evidence for an authorized client intake without intrusive checks.
---
Inputs: client-authorized domain/URL, known ownership, existing provider access if granted. Use the migration runbook at docs/operations/migration.md. Record public RDAP registrar, ordinary DNS answers, visible HTTP/TLS metadata and public page evidence; no origin discovery, hidden subdomain enumeration or intrusive scanning. Distinguish CDN from host and observed from inferred; do not treat public DNS as a zone export. Obtain authorized DNS export, email dependencies and platform access before migration. Output private evidence ledger, compatibility recommendation and access checklist; escalate unknown email/ownership or conflicting evidence. No changes.
