---
name: maintain-client-website
description: Review an existing client site, verify reliability and prepare approved maintenance changes.
---

Apply [release continuity](../../../workflows/release-continuity.md) before edits, promotion or deployment. Use the fresh authoritative branch, preserve approved behavior, and require candidate-bound QA and exact active release verification; existing approval boundaries still apply.
Read web-perf, analytics, conversion-tracking, local-seo-audit, playwright and security-best-practices as applicable. Check uptime, HTTPS, build/dependency status, links, forms with authorization, accessibility, performance, Search Console and consent-respecting analytics if granted. Compare against baseline, note missing coverage, prioritize issues and draft report. Keep PII private; no live edits or scheduled monitoring unless authorized and configured. Propose patches, test in staging, confirm scope and rollback, obtain approval and verify deployment. Never invent traffic/leads.
