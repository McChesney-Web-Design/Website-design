---
name: configure-managed-forms
description: Configure and validate a consented estimate or inquiry form using per-client Worker secrets, Turnstile and verified email delivery.
---
Inputs: approved fields, domain, private recipient, verified sender, privacy/retention terms, plan and integration access. Read docs/operations/forms.md and operations/forms/worker.mjs. Use client-owned rate limits, Turnstile and sender configuration; never allow browsers to supply recipients or credentials. Run local unit tests and sandbox receipt test with fictional data; do not enable production until the operator verifies receipt, provider monitoring and failed-delivery response. Mark accepted vs delivered distinctly. No real user submissions or logs in public artifacts. Report quotas and remaining checks; stop when configuration or rate limit binding is missing.
