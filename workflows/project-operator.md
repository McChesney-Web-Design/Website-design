# Project operator: run only what matters

This guide is for the **agent**. The owner simply says “Redesign [URL] for a construction contractor,” “Make a quick homepage concept,” “Continue our project,” “Improve the typography,” or “Prepare the approved website for launch.” The AI finds the private workspace, makes normal implementation choices, asks only consequential questions, runs commands and reports preview/decision links. The owner should never be asked to maintain JSON or run a terminal command.

## State and operating modes

Use a dedicated, persistent **private client repo/workspace**, not this public toolkit. Keep .agency/project.json, source captures/ratings, brand/assets, evidence and test reports there. If a local workspace is temporary, use an authorized private repo or durable private workspace before claiming cross-session persistence. Never push these into the toolkit. For raw PII/credentials use the client's access-controlled systems and environment secrets; don't store credentials in the manifest. Avoid duplicates; find the client workspace first. Agency knowledge lives in sanitized knowledge/; owner preferences in a separate owner-private index. In ChatGPT Work, resolve the existing private Agency_Design_Preferences.json when available, make its bytes available in a private workspace and set AGENCY_PRIVATE_KNOWLEDGE for the planner; reuse it during the session. Persist changes to the same authorized private record only when meaningful preferences change. Other hosts use the existing configured private index. The agent handles this; never ask the owner to copy files. No client-specific assets, websites, leads or proposals here.

| Mode | When | Starting limits |
|---|---|---|
| Express | audit, prospect concept, narrow revision | 1 representative page, inventory up to 8, 5 external research operations, 1 competitor/direction/review, no delegation |
| Professional | ordinary full site/default | all agreed substantive routes, inventory up to 30, 12 research operations, up to 3 competitors, 1–2 concise directions, initial review + focused verification, no default delegation |
| Flagship | expressly higher-value/complex | agreed larger scope, inventory up to 60, 20 research operations, 5 competitors, up to 3 concepts/reviews, at most 1 justified independent review |

These are configurable soft defaults in project-plan.json. Serious defects, inaccessible evidence, larger inventories and scope exceptions require explicit reporting and appropriate approval. A page limit never implies missing pages were migrated. Stop research once reliable facts suffice; stop directions after selecting one; stop optional iterations when only subjective low-value preferences remain. Essential security, accuracy, functionality, access and accessibility checks never become optional.

## Agent operations

Run from the toolkit root, with an absolute private workspace `$project_dir` (an agent-local variable, not a request for the owner):

```sh
python3 scripts/project_workflow.py --workspace "$project_dir" init --id contractor-example --name "Example Contractor" --kind existing --url https://example.com --industry excavation
python3 scripts/project_workflow.py --workspace "$project_dir" plan --task redesign
python3 scripts/project_workflow.py --workspace "$project_dir" questions
python3 scripts/project_workflow.py --workspace "$project_dir" record intake
python3 scripts/project_workflow.py --workspace "$project_dir" record audit --evidence evidence/screenshots
python3 scripts/project_workflow.py --workspace "$project_dir" validate
```

Populate only the fields needed for the selected stage; record after its evidence is real. The planner emits run/reuse/recheck/blocked, dependencies, required completion and targeted references. On recheck, replan after the upstream result; identical content hashes may permit reuse. For unavailable work, record stage --status blocked --note with the actual limitation. Stage completion is not delivery approval. Provide evidence paths from the private workspace; no symlink escapes. Build hashes include actual output and declared source paths. QA is bound to the current build. Source dates and configurable refresh intervals guard stale external evidence; revalidate changed facts and risky claims, not every unchanged page.

For a new site set --kind new; audit and baseline disappear. Select --task audit for evidence only, demo for Express concept, seo/visual for defined improvements, discovery for focused questions, production for readiness, launch only after explicit authorization. plan --remember stores active task/mode; plan --task resume restores it. Specify mode only for a consequential scope choice.

**Incremental example:** after reading state, plan --task revision --change typography --changed site/home.css --route / --revision-id change-unique-id --remember. The agent supplies a new unique revision ID for each distinct request; resume uses the saved scope. The plan contains affected routes/checks, no unrelated research/discovery. Map the exact route files and shared files; unknown dependencies conservatively widen scope. Update source, output and test evidence, record build and QA with actual coverage, keep prior evidence and note revision. Full launch regression remains required even if a minor check passes. Record a full build or QA as Professional only when its actual scope supports that.

**Learning:** on meaningful outcomes run project_workflow.py event significant-problem/consequential-feedback/milestone/completion/release --summary ... --evidence ... (select one event type), then plan. It automatically includes closeout when pending; professional/flagship full projects include closeout anyway. Run the agent learning playbook, not another broad audit. No event for ordinary one-line CSS tweaks.

Record resource proxies with usage external_research/competitors/directions/optional_reviews/delegations/builds/tests/tool_calls --add N; attach a reason for a justified budget exception. Use host usage numbers only when actually available. No credit or savings estimates from proxy counts. The plan returns budget overruns; ask before major optional scope expansion. CI and deterministic tools reuse unchanged evidence instead of consuming extra model review.

## Compact state contract

Template: templates/project-state.json. Keep fact and evidence IDs stable.

| Section | Example / requirement |
|---|---|
| sources | id, reference (authorized URL or private path), reviewed_on (ISO date), optional refresh_after_days, capture hash |
| facts | id, field, value, status (verified/reported/inferred/industry/unknown/contradictory/approval-required), source_ids; owner_confirmed/ requires_owner_confirmation |
| questions | id, field, prompt, priority, blocking, status, answer, reason, owner_confirmed; never ask resolved questions twice |
| assets | id, reference, kind, rights (owner-approved/licensed/original/illustration/unknown/excluded), rights_evidence, used, presented_as_actual |
| routes | path, original, decision, archetype, files (relative source paths), in_scope/notes; preserve original paths or plan redirects |
| preservation | decision plus observed component/route, reason, evidence, rights and acceptance test |
| brand/creative | identity/logo source, tokens, identity/voice; selected thesis, signature, palette/type, layout, imagery, mobile and a11y approach |
| seo.pages | route, title, description, canonical (approved HTTPS origin/path), intent, internal_links, target service and verified geography |
| claims | id, kind business/industry, text, status verified/assumption/unresolved/excluded, fact_ids, routes, used; never publish unsupported claims |
| implementation | output_dir, source_files, shared_files, routes; paths are workspace-relative |
| qa | gates with status/evidence, dimensions with points/kind/evidence, build_hash; see scorecard. qa-report.json required. |
| preview | method loopback/authenticated/not-available, privacy_verified, review_status, limitations; attach verified test/render evidence |
| approvals | scope/content/brand/launch objects; status approved only from actual owner decision; launch.build_hash must match current build |
| learning | meaningful events, applied_lessons, history, closeout and proposals; keep company data private |

Record current source code, route inventory, decisions and test reports in the private project. Update test evidence only for verified results. Record honest partial results if there is no browser, rights, provider or approvals.

## Launch and closeout

Run validate --launch only for a paid project before handing off to website-operations. The checker verifies structural/evidence gates, approved scope/content, rebrand approval if needed, rights, claims, page coverage, preview privacy and exact revision. It does not authorize external actions itself. Review actual production/provider-specific controls with the operations skill. Never publish unofficial demos, alter DNS/email, send inquiry or contact a prospect without authorization.

Before substantial handoff, complete the learning stage. Provide the owner an actual review link or local demonstrable preview, concise outcomes, decisions, remaining gates and “How Our Agency Improved.” No claims of capability, savings or results without evidence.
