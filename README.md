# Website Design Agency OS

A reusable agent system for finding qualified local business prospects, auditing websites, producing custom website demos, building production sites, selling with approval, launching and maintaining client sites.

## Start
Open this repository in Codex or another coding agent with filesystem, browser and terminal access. Ask it to read AGENTS.md and invoke `$website-agency`. Use normal language, e.g. "Find 10 landscaping businesses around Monroe NC with poor websites and prepare an evidence-based shortlist." Or "Build a private redesign demo for [company URL]."

Local setup: Python 3.10+, Git, Node.js LTS and a browser. Run `python3 scripts/import_skills.py` to hydrate/refresh the full pinned upstream skill library; then `python3 scripts/check_skills.py`. Review downloaded code before executing any third-party script. Install Playwright in the individual project when needed. For live deployments, connect a client-owned Cloudflare account and obtain approval. No paid services are required for basic static development; usage limits and third-party fees vary.

## URL-to-redesign (new)
Use `$redesign-website https://example.com` or simply "Redesign this website for a sales pitch: [URL]." Default: evidence-backed audit, a complete multi-page preview for ordinary small business sites, before/after comparison, QA report and outreach draft. Larger sites receive an explicit scope and coverage ledger, never a false claim of full migration. `$build-website-demo` remains the fast homepage-only alternative. Stardust's `uplift` is optional for multiple homepage directions; its audit/extract tools support source reconstruction; direct/prototype/migrate are optional when justified by the improvement scope. Node 22+, Playwright Chromium and the vendored impeccable skill are required for the Stardust browser workflow. Never publish an unofficial demo without approval.

## Preservation-first website reconstruction
Existing-site redesigns now begin with `$reverse-engineer-business-website`: inventory routes, extract source-specific design and behavior, build a runnable baseline, compare it with the original, then repair proven weaknesses without losing working features. Use authorized original code and assets when available; otherwise reconstruct independently and disclose permission gaps. Full rebranding is opt-in. The existing `$redesign-website` entry point automatically calls this skill; the quick homepage workflow remains unchanged.

## Layout
- AGENTS.md: routing and operating rules
- .agents/skills/: original orchestration skills and vendored upstream skills
- workflows/: deliverable specifications
- standards/: design, security, launch, client ownership
- templates/: prospect, brief and QA artifacts
- sources.json and licenses/: pinned provenance and licenses
- scripts/: repeatable import and validation

**Public repo:** Never store client leads, contact lists, credentials, proposals or unpublished client projects here. Use separate private repositories. This is a toolkit, not a continuously running autonomous agent, and no live hosting or browser credentials are configured.
