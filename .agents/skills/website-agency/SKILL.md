---
name: website-agency
description: Run the website agency workflow from prospect research to private demos, proposals, production builds, authorized deployment and maintenance.
---
# Agency orchestrator
Read AGENTS.md, workflows/pipeline.md and standards/agency-standards.md. Determine the requested stage; invoke the matching local orchestration skill, then selectively load upstream skills listed in AGENTS.md. If dependencies are missing, check sources.json and run the importer only in an authorized environment. Maintain an evidence log and status (not started, verified, blocked, awaiting approval, complete). Never send outreach or publish without approval. Deliver the requested artifact, code/tests when applicable, actual verification, limitations and next steps. Use a separate private client project for sensitive work.

For a supplied URL and a request to make the site better, rebuild it, or produce a pitch, invoke redesign-website for the complete multi-page demo; use build-website-demo only if a quick homepage is explicitly requested. For all existing-site redesigns, run reverse-engineer-business-website first to capture a source-specific baseline and preservation ledger, except explicit full-rebrand requests (which still require an audit and route/function inventory). Preserve strong original features and document reasons for changes. Do not finish with recommendations alone.
