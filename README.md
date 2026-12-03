# Website Design Agency 2.0

A reusable agent system for finding qualified local business prospects, auditing websites, producing custom website demos, building production sites, selling with approval, launching and maintaining client sites.

## Start
Open this repository in Codex or another coding agent with filesystem, browser and terminal access. Use normal language; AGENTS.md and the existing agency orchestrator handle the rest. Example: **"Redesign https://example.com. They specialize in excavation, grading and septic installation. Guide me through anything you need."** No technical commands, skill selection or knowledge maintenance expected from the owner.

Agent setup: Python 3.10+, Git, Node.js LTS and a browser. Check installed skills with `python3 scripts/check_skills.py`; the pinned upstream library is already hydrated, so import only if missing or an approved refresh is needed. Review third-party code before execution. Install existing locked Playwright/axe/Lighthouse dependencies once when needed; use client-owned Cloudflare accounts only with authorization. See [project operator guide](workflows/project-operator.md).

Use the [agency production guide](docs/agency-production.md) for Starter, Professional and Signature website requests, evidence-led site assembly, sales materials and the production-to-maintenance handoff.

## One project entry point
Redesign-website routes creation, full redesign, quick demo, audit, discovery, SEO, visual changes, continuation and incremental revisions by intent. Express is quick and scoped; Professional is default for a complete site; Flagship is an approved premium scope. State and approvals stay in a persistent **private project**, with source/date evidence, stage hashes, questions, brand, asset rights, SEO, creative direction, tests and feedback. Do not re-audit or re-interview when the state is current.

- “Just audit this site” → audit only.
- “Show me a quick homepage” → Express, limited scope and actual private preview.
- “Continue the project” → read saved state, reuse completed evidence.
- “Change this headline or font” → affected pages, checks and state update.
- “Learn from this mistake / improve our workflow” → meaningful learning and existing official Skill Creator for justified skill edits; implement/test or propose changes on a branch.

The deterministic planner gives stage scope and selectively loaded resources; it never crawls, does AI billing control, or deploys anything itself. [Construction knowledge](knowledge/industries/construction.md), [nine design benchmarks](knowledge/design/benchmarks.md), [SEO & claims](workflows/seo-and-claims.md), [creative and scorecard](workflows/quality-and-creative.md) and [original components](components/README.md) accelerate work without forcing a common appearance.

## Research-to-development handoff
Say **“Run the full business discovery and website research skill for [Company] in [City, State]. Prepare the complete website development research package.”** For preliminary qualification ask for a preliminary assessment. The [research skill](.agents/skills/business-discovery-and-website-research/SKILL.md) creates a private, resumable evidence package and ZIP, not a live website. Pass the ZIP to redesign-website for implementation; never store real prospect packages in this public toolkit or private reusable library. Offline scaffold/check/ZIP: `python .agents/skills/business-discovery-and-website-research/scripts/package.py --help`.

## Preservation-first website reconstruction
Existing-site redesigns inventory routes and existing strengths, extract design and behavior, preserve useful identity/functionality, compare a runnable baseline where needed, then repair proven weaknesses. Use the original business logo and relevant source photos first for user-authorized, access-protected private demos, where lawful and permitted; optimize local copies and document provenance. Avoid placeholders when real source assets are usable. Independently reconstruct code unless authorized to reuse it, and disclose missing media or public-use permission gaps. Full rebrand is approval-gated. Audit-only stops before implementation, quick demo limits baseline scope and new sites skip reconstruction. Never publish an unofficial demo without approval.

## Continuous improvement

The reuse-first process searches a small public component catalog and, when authorized, the private agency-resource-library. See [resource reuse](workflows/resource-reuse.md) for selective retrieval, project manifests, candidate review, and the private component gallery. No client content is stored in the public toolkit.
Meaningful solved problems, consequential feedback, substantial projects and release milestones automatically route to [continuous improvement](workflows/continuous-improvement.md), with targeted retrieval of past verified solutions, private client/owner preferences, action/validation and a concise “How Our Agency Improved” closeout. Routine minor edits do not invoke a full retrospective. The official pinned skill-creator is reused for justified skill changes; structural validation and real task regression evidence are separate. No new orchestration layer or unattended protected-branch edits.

## Rehearsals and evidence
The [initial assessment and implementation results](docs/agency-v2/baseline-and-results.md) explain verified capabilities and limitations. Two original fictional examples are buildable with examples/agency-v2/build.py: seven sitework pages (industrial editorial) and one landscaping homepage (quiet editorial). Both use illustrations clearly marked as fictional, not client projects.

## Layout
- AGENTS.md: routing and operating rules
- .agents/skills/: original orchestration skills and vendored upstream skills
- workflows/: deliverable specifications
- standards/: design, security, launch, client ownership
- templates/: prospect, brief and QA artifacts
- sources.json and licenses/: pinned provenance and licenses
- scripts/: repeatable import and validation
- knowledge/: sanitized industry, design and verified lesson index (not client data)
- components/: original modular site building blocks, not a single template

**Public repo:** Never store client leads, contact lists, credentials, proposals or unpublished client projects here. Use separate private repositories. This is a toolkit, not a continuously running autonomous agent, and no live hosting or browser credentials are configured.

## Managed website operations
Use `$website-operations` for post-sale hosting, migration, deployment, care plans, incidents and portfolio management. Start with [the owner manual](docs/operations/owner-manual.md), [architecture](docs/operations/architecture.md) and [practice results](docs/operations/practice-results.md). All example data is fictional. Run `python3 -m unittest discover -s tests/operations -v` and `node --test tests/operations/forms.test.mjs`. Copy templates into **private** client workspaces only; never deploy the public toolkit.

For private dependency-free static concept QA, run `python3 scripts/check_private_demo.py /path/to/private/site --json`. This offline, conservative structural gate checks links, assets, metadata, accessibility basics and non-transmitting demo conventions; it does not substitute for rendered browser, network performance, real-device, or production QA. Run toolkit tests with `python3 -m unittest discover -s tests -p 'test_*.py'`.
