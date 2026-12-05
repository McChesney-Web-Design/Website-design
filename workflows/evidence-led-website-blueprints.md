# Evidence-led blueprint for every website tier

Use this decision guide during discovery and creative direction. It is not a page entitlement, a theme, a new approval gate, or a substitute for the existing planner. All tiers use the same visual and factual standard. Page count is a ceiling, not a target. Reuse private project state and the existing assembler rather than building a second workflow.

## 1. Turn research into a short brief

Record the decision in the existing private `discovery`, `creative`, `routes`, and reuse records. Reference IDs in the facts, claims, and assets ledgers; do not copy whole reports into the build instructions.

| Decide | Record |
| --- | --- |
| Who and why now | Main buyer, task, urgency, real service/geography and next step; optional audience only if it needs a distinct path. |
| What persuades | One specific answer or proof point for the main objection, with its fact/asset ID. What is verified, unknown, or excluded? |
| What makes it this company | Actual logo, the best site photo and its phone crop, one type/palette direction, one visual emphasis. Name one thing that must survive a redesign from the existing site. |
| What is being built | Routes or anchors, job of each, linked proof, primary action and fallback. A page needs a distinct visitor question and material to answer it. |
| What gets reused | Select the pinned component and variant only when it solves that task. Record the static fallback, skip reason, and the exact rendered states to inspect. |

Read the relevant rows below, not every optional resource. A research packet is input; the brief is the decision. See [source assets](source-assets.md) and [selective skill routing](skill-routing.md).

## 2. Match page structure and proof to the buyer

| When evidence shows... | Put first | Main proof and route | Skip |
| --- | --- | --- | --- |
| Urgent service | Plain service, verified coverage and immediately recognizable contact | Reachability and real crew/process proof. Keep a scheduled route separate only when it exists. Demo contact is non-live. | Entrances, autoplay, sticky controls covering content, and unverified 24/7 or response promises. |
| Planned residential / craftsmanship | Best authentic finished project, service fit and estimate or consultation | Feature one real job with a scope caption, wide view and useful detail. Add a selected work gallery only when several jobs earn it. | A wall of equal cards, generic testimonials, stock imagery standing in for the work. |
| Recurring maintenance | Who the service is for, where, and what it covers | Compare verified inclusions, frequency and exclusions; one short plan explanation if there is only one real option. | Invented tiers, schedules, capacity or prices. |
| Inspection / technical homeowner | Describe a real symptom and give an inspection path | Explain what the crew checks, what an inspection can establish, and the next step. A factual photo or short case can answer one objection. | Diagnosing from an image, guarantees, or interactive widgets where plain text is clearer. |
| Commercial / civil / estimating | Scope, region and estimating action | Show project role, verified scale, crew/equipment in context, constraints and services. Keep careers separate. Start with a static capability/case layout. | Unsupported capacity, numbers, safety badges, corporate splash videos, or asking a visitor to find the bid contact through recruiting. |

Use one coherent layout for the overall company. An individual route can emphasize its own task without a separate brand system. Preserve verified phone, availability, forms, and useful legacy links rather than replacing them for visual symmetry.

## 3. Scale substance, not decoration

| Tier | Strong first plan |
| --- | --- |
| Starter | One substantive page with real branding and a real project photo, one buyer path, early proof, scannable services, and one repeated main action. Follow the existing Starter assembler contract. |
| Professional | Up to the package limit: home plus only the routes that earn a place, often Services, Work or one substantial service, About, and Inquiry. Give each service a supporting project or credible fact. Connect service to work to the same relevant action. Use the approved gallery when there is enough useful media, not to fill space. |
| Signature | Add differentiated service/area pages, project cases, or commercial capabilities for genuine buyer needs. A case records situation, company role, scope/constraint, real imagery, substantiated result if known, and next action. One distinct interaction may help tell one strong story; it is never the basis of the package. |

Use the [catalog](commercial-packages.json) for actual limits and scope. If a route would only repeat a city name, review, or identical paragraph, keep it as a section or omit it. Preserve confirmed working routes and redirects for redesigns.

## 4. Reuse a small set of behaviors and verify the result

- Design and copy: let `impeccable` and `business-website` operate from the short brief. Use copy or architecture skills only when the relevant stage needs them. Reuse layout, nav, gallery and inquiry behaviors; derive typography, composition, information order and photo treatment from the actual client.
- Images: favor captioned static proof first. Use the existing gallery/slideshow when it makes several relevant jobs easier to review. Only use matched before/after for verified same-job, comparable images and an approved component. Nonmatching angles can use labeled stages or finished work.
- Inquiry: use the existing approved form/contact mechanism. A homeowner estimate, inspection request and commercial bid ask different questions. Ask only for information that changes routing or response. The demo does not deliver real messages or pretend to have done so.
- Review: start with an actual phone and desktop rendering of the homepage, one page per distinct route type, and the full contact path. Check the first screen before/after load, early proof, crops, link continuity, action visibility, focus, reduced motion and no-JavaScript basics. Check every in-scope route with the existing QA tools and keep evidence bound to the exact build. A public preview needs a verified signed-out link; see the existing [Cloudflare workflow](../docs/operations/autonomous-cloudflare.md). Test fixtures are for code; a real-company pilot is for visual and task quality.

## Smallest useful follow-up

Pilot one real planned-project build and one real commercial or inspection build before adding more reusable modules. Measure initial time to a reviewable page, manual corrections and whether someone can find the right proof and action without coaching. Ship a further reusable section or skill change only when a real build demonstrates a repeated gap. Do not read engagement or animated impressions as qualified leads.

## Optional assembler contract

Set `page_plan` in the existing private build JSON, and run the same `scripts/build_client_site.py --workspace ... --config ... --output ...` command. Leave it absent to use the original workflow. The plan requires a verified company logo, a verified `service_area` fact, exactly the configured in-scope routes, and an evidence-backed block on every route except a stand-alone inquiry. Example entry:

```json
{
  "journey": "planned-project",
  "coverage_fact": "verified-area",
  "routes": [
    {
      "path": "/",
      "task": "Identify the services and see an actual example",
      "hero_layout": "editorial",
      "proof": {"kind": "project", "title_fact": "verified-title", "description_fact": "verified-scope",
                "image": {"asset": "real-job-photo", "alt": "Describe the actual photo", "size": [1200, 900]}},
      "next_route": "/contact/"
    },
    {"path": "/contact/", "task": "Try the estimate path"}
  ]
}
```

- `hero_layout` is optional: `split`, `editorial` or `capability`. Use the existing figure schema for optional captions and a real phone crop. Proof can be `fact`, `project`, `capability`, `inspection` or `plan`, with up to three `supporting_facts` IDs.
- `commercial-estimating` uses a capability → real project → inquiry route chain; a one-page plan instead has one genuine project photo and a verified top-level `capability_fact`. `inspection` needs specific verified evidence of what the crew checks. `recurring-service` needs verified plan inclusions. Use `urgent-service` only for actual urgent work and supply a verified `phone_fact`.
- `next_route` defaults to the one inquiry route and cannot go outside approved scope or create a cycle. The path is supplemental to the primary contact action, not a new independent form. The original demo behavior is non-live; approved paid contact uses the existing paid gate. Only plan-driven builds use the added styles and plan fingerprint.
- In an A/B comparison, keep business facts, usable asset pool, route scope, device sizes, and intent fixed. Start a new output folder for each build. Test both with the existing route, image, mobile, reduced-motion and no-send checks. Compare what a buyer understands or can do, not which variant has more sections.
