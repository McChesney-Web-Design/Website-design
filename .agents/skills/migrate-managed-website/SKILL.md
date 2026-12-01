---
name: migrate-managed-website
description: Prepare or carry out an explicitly authorized managed website migration while preserving domains, email and SEO.
---
Inputs: verified client ID, current and proposed complete authorized zone exports, site/redirect inventory, signed change window, rollback owner and known-good release. Read inspect-client-infrastructure, local-site-migration and docs/operations/migration.md. Run `ops.py dns-plan` against complete normalized snapshots. Review unchanged mail records, apex/www dependencies, DNSSEC, provider requirements and backup. A dry run is not DNS permission. Obtain explicit approval for exact record changes and domain attachment. Only an authorized operator applies reviewed changes at the provider; no broad nameserver changes or destructive cleanup. Verify web and email via approved test send/receive, HTTPS, redirects and callbacks; stop/restore if verification fails. Record evidence privately and hand off to deploy-managed-website.
