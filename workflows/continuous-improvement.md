# Proportionate continuous improvement

## Trigger and retrieval

The master planner automatically selects closeout for Professional/Flagship substantial website projects and any pending meaningful event, including a significant solved problem, consequential feedback, milestone or release. Operations invokes the same learning when appropriate. Routine small revisions do not trigger it. At intake and troubleshooting, the planner selects up to five relevant lessons by industry/topic; only read linked resources if necessary. Use scripts/agency_learning.py lookup for specific diagnostic topics. Record applied lesson IDs in the client manifest where useful. The owner never initiates technical work.

## From evidence to action

Classify each meaningful observation: company-requirement, owner-preference, industry-principle, design-principle, technical-solution, component-improvement, workflow-improvement, efficiency-improvement, hypothesis, mistake-prevention. Include cause, conditions, limits, evidence, target resource and action state. A single compliment is a preference/candidate, not a universal design rule. Distinguish objective usability/fidelity improvements from taste; client brand and users win. If a mistake: missing/contradictory/not-followed instructions or failure of tool? correct the root at appropriate layer, add regression test/visual criterion, run actual test, record. If repeated technical fix, link code/verified commands and conditions. If no durable lesson, record no_reusable_lesson.

Company facts/feedback remain in project. An owner-preference stays in the owner-private index (configured AGENCY_PRIVATE_KNOWLEDGE, otherwise sibling private projects' .agency-private-knowledge/owner-lessons.json). In Work, use the existing private Agency_Design_Preferences.json if available and persist meaningful changes to the same private file; never commit it to public Git. Keep the active path in an authorized private workspace. For broad reusable lessons, sanitize names, URLs, contact, artifacts, exact client identification; link only repository-contained evidence in knowledge/lessons.json. Review privacy manually; the checker is not a DLP guarantee. Validate with scripts/agency_learning.py validate-index. Retain verified technical solutions and applicability; don't rerun a proven agency rehearsal.

## Action and approval

Select an existing workflow, skill, reference, industry file, component, script, test or template. For skill changes, follow existing official skill-creator (do not create a separate skill engineering layer); use its initializer only for genuinely new skills, favor focused references and deterministic scripts, verify structure and actual task behavior separately. Low-risk improvements: on already authorized feature branch, implement smallest testable patch, run tests and record change/validation. Important behavior, production security, data, dependencies/business choices: prepare proposal or PR, identify exact expected effect and tests, leave pending approval. Never silently modify main or live customer systems; require explicit authorization to merge/publish. If access unavailable or no authority for edits, prepare actionable proposed patch/target, do not claim applied. Do not automatically modify upstream vendor skill directories.

Example learning review uses templates/learning-review.json; fill it from actual results, save in private project and run:

```sh
python3 scripts/agency_learning.py closeout --workspace "$project_dir" --review .agency/review.json
```

This updates the project history and writes a private learning report; owner preferences are retained separately. A reusable agency lesson stays proposed until the sanitized index and target patch are actually created/tested or reviewed. Use change_ref and approval_ref for agency/core changes. Retain actual measured usage if host exposes it; otherwise count research operations, builds/tests, repeated stages and reviews as proxies. No manufactured savings claims. Minimize retro length: usually one to three useful lessons or no-new-lesson.

## Mandatory substantial closeout

For valuable reusable resources, follow `workflows/resource-reuse.md`; record actual `resource_candidates` proposals in the review and resource-linked owner preferences in the existing private index. The closeout reports selected resources and decisions, not assumed credit savings.

Checklist: current project state; durable feedback; solved technical problems; design insights; root causes addressed; tests/criteria; research reused/stored; privacy; pending proposals. Record evidence and state. Report “How Our Agency Improved” with what was learned, applied or proposed, verification, mistakes now guarded against, future reusable assets and expected (not assumed measured) efficiency. Do not close substantial project while this remains accidentally omitted; report actual blockers.
