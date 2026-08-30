# PartFlow UI Design Specification

## 1. Product UX Principles

PartFlow is an AI-assisted sourcing workspace for manufacturing and procurement teams. It turns an RFQ, BOM, or plain-language sourcing request into structured requirements, AI-suggested supplier candidates, simulated RFQ messages, manually ingested supplier responses, normalized quote comparisons, an AI recommendation, human approval, and a draft purchase order.

The interface must:

1. Make the current sourcing stage obvious at all times.
2. Keep the sourcing workspace as the primary product experience.
3. Show comparison-heavy information in tables and summary information in cards.
4. Clearly distinguish user-entered, AI-generated, simulated, persisted, and human-approved information.
5. Never imply that AI-suggested suppliers are verified or that simulated RFQs were emailed.
6. Keep human approval explicit before a draft PO is created.
7. Expose risks, missing information, and assumptions rather than hiding uncertainty.
8. Use progressive disclosure to maintain information density without making the workflow hard to scan.
9. Make errors actionable without requiring users to understand API or database states.
10. Preserve the current MVP scope: no authentication, supplier verification, email delivery, automatic inbound email ingestion, or PDF export.

## 2. Product Scope and Current Reality

### Primary user

A sourcing manager, procurement professional, operations lead, or manufacturing engineer evaluating suppliers for parts or components.

### Core job to be done

The user wants to transform an unstructured manufacturing requirement into a comparable sourcing decision and a reviewable draft PO, while retaining visibility into requirements, supplier candidates, quotes, risks, and approval history.

### AI involvement

The AI abstraction supports:

- requirement extraction;
- supplier candidate generation;
- RFQ message generation;
- supplier-response quote extraction;
- recommendation generation;
- draft PO generation.

The current implementation supports both `GeminiAIService` and deterministic `DemoAIService`. Live Gemini may be unavailable because of provider quota. The UI must therefore support clear provider/demo labeling without inventing confidence scores.

### Human responsibility

The user reviews extracted requirements, reviews suggested suppliers, reviews generated RFQs, pastes supplier responses, evaluates bid leveling, and explicitly approves the recommendation before PO drafting.

### Not currently supported

Do not design as if the following exist:

- authentication or account management;
- organization/user permissions;
- Supabase Auth or RLS;
- verified supplier directory or supplier verification;
- actual outbound email delivery;
- automatic inbound email ingestion;
- real supplier APIs or scraping;
- PDF generation/export;
- autonomous purchasing or PO sending.

## 3. Information Architecture

The smallest coherent MVP structure is:

```text
Dashboard
├── New Sourcing Request / Intake
└── Sourcing Workspace
    ├── Request summary and workflow status
    ├── Activity timeline
    ├── Requirements
    ├── Suggested suppliers
    ├── Simulated RFQ outreach
    ├── Supplier responses and extracted quotes
    ├── Bid leveling
    ├── AI recommendation and approval
    └── Draft purchase order
```

### Required screens

1. Dashboard.
2. New Sourcing Request / Intake.
3. Sourcing Workspace, containing the requirements, suppliers, RFQs, responses, quote comparison, recommendation, approval, PO, and timeline sections.

### Supporting views or states, not separate MVP routes

- Requirements Review is a workspace section or focused mode.
- Supplier Discovery / Supplier Review is a workspace section.
- RFQ Review is a workspace section.
- Supplier Response / Quote Review is a workspace section.
- Bid Leveling is a workspace section.
- Recommendation and Approval are workspace sections or focused panels.
- Purchase Order is a workspace section.
- Timeline / Activity is a workspace section.
- Loading, empty, error, and success states are reusable states, not separate pages.

### Unnecessary for this MVP

Do not add separate screens for supplier verification, email inbox, sent-email tracking, authentication, organization administration, analytics, ERP integration, payment, or PDF export.

## 4. Screen Inventory

| Screen | Priority | Purpose | Main User Action | Backend/API Dependencies |
|---|---|---|---|---|
| Dashboard | P0 | View sourcing workload and open a request | Open a request or create one | `GET /api/sourcing/dashboard`, `GET /api/sourcing/` |
| New Sourcing Request / Intake | P0 | Submit an RFQ/BOM or textual requirement | Enter title/content and start sourcing | `POST /api/sourcing/intake` |
| Sourcing Workspace | P0 | Operate the complete sourcing workflow | Review, discover, generate, ingest, compare, recommend, approve | `GET /api/sourcing/{id}`, plus all request mutation/read routes |
| Requirements Review | P0 section | Validate extracted items, quantities, specifications, constraints | Review and edit a requirement | `POST /api/sourcing/{id}/requirements/{req_id}/update` |
| Supplier Review | P0 section | Review AI-suggested candidates | Trigger discovery and inspect candidates | `POST /api/sourcing/{id}/discover-suppliers` |
| RFQ Review | P0 section | Review generated supplier-specific RFQs | Generate and inspect simulated outreach | `POST /api/sourcing/{id}/generate-rfqs`, `GET /api/sourcing/{id}/rfqs` |
| Supplier Response / Quote Review | P0 section | Paste responses and inspect extracted quote data | Submit one response per RFQ | `POST /api/sourcing/{id}/rfqs/{rfq_id}/respond`, `GET /api/sourcing/{id}/quotes` |
| Bid Leveling / Quote Comparison | P0 section | Compare supplier offers | Run and inspect comparison | `GET /api/sourcing/{id}/bid-leveling` |
| AI Recommendation & Approval | P0 section | Review recommendation and approve supplier | Approve recommendation | `POST /api/sourcing/{id}/recommend`, `GET /api/sourcing/{id}/recommendations`, `POST /api/sourcing/{id}/approve/{recommendation_id}` |
| Draft Purchase Order | P0 section | Review the generated draft PO | Review items and terms | `POST /api/sourcing/{id}/generate-po/{recommendation_id}`, `GET /api/sourcing/{id}/purchase-orders` |
| Timeline / Activity | P1 section | Understand workflow history | Inspect completed milestones | Included in `GET /api/sourcing/{id}` via `ai_timeline` |
| Request Editing | P1 section | Update top-level sourcing request details | Edit title/description/date | `PATCH /api/sourcing/{id}` |
| Not Found / API Error States | P1 reusable state | Recover from missing resources or failed operations | Retry, return to dashboard, correct input | All relevant routes |

## 5. Detailed Screen Specifications

## 5.1 Dashboard

### Purpose

Give the sourcing user a fast overview of active requests and a clear path into an existing workspace or a new request.

### User goal

Find the request needing attention, understand workload at a glance, or start a new sourcing event.

### Entry points

- Application root `/`.
- Return from the workspace using “Back to Dashboard”.
- Return after canceling intake.

### Layout

- Global application frame/navigation.
- Header with greeting and sourcing-overview context.
- Summary metric row.
- Primary “New Sourcing Request” action.
- Recent sourcing request list.

### Information displayed

The backend dashboard response provides:

- `active`;
- `awaiting_responses`;
- `ready_for_review`;
- `completed`.

Each listed sourcing request provides:

- title;
- description when available;
- status;
- created date;
- link to its workspace.

Use the actual statuses: `draft`, `requirements_extracted`, `suppliers_found`, `rfqs_sent`, `responses_received`, `quotes_normalized`, `bids_leveled`, `recommendation_ready`, `approved`, `po_drafted`, and `completed`.

### Actions

- **New Sourcing Request** → navigate to `/new`.
- **Open request** → navigate to `/sourcing/{id}` and load persisted request data.
- **Refresh/retry** → repeat dashboard and list requests reads if the design provides a retry control.

### States

- **Loading:** show dashboard skeleton or concise loading message while both stats and request list load.
- **Empty:** explain that no sourcing requests exist and direct the user to create one.
- **Populated:** show metrics and recent requests with readable status labels.
- **Error:** identify that dashboard data could not be loaded; provide retry and a route to create a request only if appropriate.
- **Success:** after returning from intake, show the new request in the list after reload.

### Backend mapping

- `GET /api/sourcing/dashboard`
- `GET /api/sourcing/`

### UX requirements

- Do not imply that “active” means purchase orders are being sent; it is a status count.
- Status labels should be human-readable but preserve the underlying state concept.
- The dashboard should prioritize requests requiring review, but the current backend only exposes aggregate counts, not a dedicated attention queue.

## 5.2 New Sourcing Request / Intake

### Purpose

Collect the initial RFQ/BOM or free-text sourcing brief and begin AI requirement extraction.

### User goal

Provide enough manufacturing context for PartFlow to structure the request.

### Entry points

- Dashboard “New Sourcing Request”.
- Direct `/new` navigation.

### Layout

- Page heading and explanation.
- File upload/drop zone.
- Alternative free-text description area.
- Title field.
- Optional additional context.
- Optional required-by date.
- Submission and cancel actions.

### Information displayed and entered

- `title` — required by the current frontend and sent as form data.
- `text_input` — free-text RFQ/BOM description.
- `description` — optional additional context.
- `required_date` — optional string date.
- `file` — optional uploaded file; current frontend accepts PDF, Word, Excel, CSV, and text extensions.

The backend intake endpoint returns a sourcing request response containing ID, title, description, required date, status, timestamps, and serialized timeline.

### Actions

- **Choose/drop file** → retain the file locally in the form; do not claim it was uploaded until `POST /api/sourcing/intake` succeeds.
- **Enter text/context/title/date** → validate locally before submission.
- **Start Sourcing** → submit multipart form to `POST /api/sourcing/intake`; AI extracts requirements; on success navigate to `/sourcing/{id}`.
- **Cancel** → return to the previous/dashboard route without creating a request.

### States

- **Initial:** empty form with clear distinction between file upload and text entry.
- **Validation:** require a title and either file or text; short/empty content should be explained before or after submission.
- **Submitting/AI processing:** disable duplicate submission and communicate “Analyzing…” or equivalent.
- **Success:** navigate to the workspace with requirements-extracted status.
- **Error:** show a safe, actionable message; preserve entered form data where possible. Provider failures should not imply the request was saved if the backend rolled back.
- **Disabled:** submit while processing; actions requiring content remain disabled until valid.

### Backend mapping

- `POST /api/sourcing/intake`
- The legacy `POST /api/sourcing/` also exists, but the current frontend uses `/intake`; treat `/intake` as the primary product path.

### UX requirements

- Explain that the AI will extract requirements and that the user will review them next.
- Do not promise PDF/Excel semantic parsing beyond what the current backend actually processes.
- Do not expose provider names or API errors unless the product intentionally adds a safe provider-status message.

## 5.3 Sourcing Workspace

### Purpose

Provide one persistent operating surface for the entire sourcing lifecycle.

### User goal

Move a request from unstructured intake to an approved, reviewable draft PO without losing context or needing to understand APIs.

### Entry points

- Dashboard request row.
- Redirect after successful intake.
- Direct `/sourcing/{id}` navigation with a persisted ID.

### Layout

Recommended information hierarchy:

1. Back-to-dashboard link and request header.
2. Request title, description, current status, and required date.
3. Workflow progress/timeline.
4. Requirements and next action.
5. Supplier candidates and provenance warning.
6. RFQ outreach and response collection.
7. Quote comparison/bid leveling.
8. Recommendation and approval.
9. Draft PO.

The page can remain a single workspace with sections, tabs, or anchored navigation. Do not split the core workflow into many mandatory routes unless usability testing proves it necessary.

### Information displayed

- Sourcing request: ID, title, description, status, timestamps, required date.
- Requirements: item, quantity, specifications, constraints.
- Suppliers: ID, name, location, capabilities, certifications/contact where available, and `is_demo` provenance.
- RFQs: supplier, subject, message body, status, simulated indicator.
- Supplier responses: response status and extracted quote availability; the current detail response does not preload response records directly, so the UI reads RFQ/quote endpoints.
- Quotes: supplier identity, location, provenance, unit/total price, MOQ, lead time, payment terms, shipping, specification compliance, notes.
- Bid leveling: rows, comparison columns, best-price marker, specification markers.
- Recommendation: supplier, reasoning, risks, status.
- PO: supplier, items, subtotal, delivery, terms, status.
- Timeline: serialized `ai_timeline` events with event name and timestamp.

### Actions

Each action must be visibly tied to the next workflow milestone:

- **Discover Suppliers** → `POST /api/sourcing/{id}/discover-suppliers`; persist candidates; refresh workspace.
- **Generate RFQs** → `POST /api/sourcing/{id}/generate-rfqs`; create simulated supplier-specific messages; refresh RFQs.
- **Add Supplier Response** → open inline response form for a specific RFQ.
- **Submit & Extract Quote** → `POST /api/sourcing/{id}/rfqs/{rfq_id}/respond`; persist response and quote; refresh workspace.
- **Compute Bid Leveling** → `GET /api/sourcing/{id}/bid-leveling`; retrieve comparison; refresh status/timeline.
- **Generate Recommendation** → `POST /api/sourcing/{id}/recommend`; retrieve recommendation; do not imply approval.
- **Approve Supplier** → `POST /api/sourcing/{id}/approve/{recommendation_id}`; after successful approval, call PO generation.
- **Generate Draft PO** → `POST /api/sourcing/{id}/generate-po/{recommendation_id}`; show draft only.
- **Edit requirement** → `POST /api/sourcing/{id}/requirements/{req_id}/update`; refresh requirement data.
- **Complete sourcing** → `POST /api/sourcing/{id}/complete` exists, but current frontend does not expose it; if designed, label it as a separate completion action, not automatic purchasing.

### States

- **Loading:** initial workspace load; distinguish page load from action processing.
- **Not found:** show request-not-found state and dashboard navigation.
- **Partial workflow:** show completed sections and clear next action; do not hide empty downstream sections.
- **AI processing:** identify operation-specific work, e.g. “Extracting quote…” or “Generating recommendation…”.
- **Provider failure:** show safe error with retry guidance; avoid duplicate submission while request is pending.
- **Persisted/reloaded:** the same workspace must reconstruct from API reads after refresh/restart.
- **Approved/PO drafted:** disable or hide actions that no longer make sense; show approval and draft status prominently.

### Navigation

- Back to Dashboard always returns to `/`.
- Workspace subsections may use tabs/anchors, but should preserve the request ID and current context.
- Refresh should reload all persisted data, not reset local state to an earlier step.

## 5.4 Requirements Review

### Purpose

Allow the user to inspect what AI extracted before supplier discovery.

### User goal

Confirm part names, quantities, specifications, and constraints are suitable for sourcing.

### Layout/components

- Requirement list or table.
- One row/card per requirement.
- Quantity prominently displayed.
- Expandable specifications and constraints.
- Edit affordance per requirement.
- A clear “Discover Suppliers” next action.

### Data

From `RequirementResponse`:

- `id`;
- `sourcing_request_id`;
- `item`;
- `quantity`;
- `specifications`;
- `constraints`.

### Actions

- **Edit requirement** → submit JSON to `POST /api/sourcing/{id}/requirements/{req_id}/update`; show saved state and refresh.
- **Discover Suppliers** → only enabled when requirements exist; call the discovery endpoint.

### States

- Empty: “No requirements extracted yet” with return/retry guidance.
- Populated: show every requirement and flexible key/value fields.
- Saving: disable the edited row and show progress.
- Error: retain unsaved values if possible and explain that no change was saved.
- Invalid transition: disable discovery when no requirements exist and show why.

## 5.5 Supplier Discovery / Supplier Review

### Purpose

Show the candidate suppliers generated for the current sourcing request and make provenance unambiguous.

### User goal

Review whether the AI-suggested candidates are plausible enough to receive simulated RFQs.

### Layout/components

- Candidate cards or a compact table.
- Supplier name and location.
- Capabilities and certifications when available.
- Provenance badge.
- Persistent warning that candidates are not independently verified.
- Discovery action and next RFQ action.

### Data

Supplier model fields:

- `id`;
- `sourcing_request_id`;
- `name`;
- `location`;
- `capabilities`;
- `certifications`;
- `contact`;
- `is_demo`.

Use current provenance values:

- `built` → “Verified” is currently used by the frontend label map, but this should not be interpreted as external supplier verification unless the backend actually provides it.
- `demo` → “AI Suggested” / demo.
- `coming_later` → “Coming Later”.

Because current DemoAI suppliers use `demo`, the default visual treatment should be “AI Suggested” and “Not independently verified.”

### Actions

- **Discover Suppliers** → `POST /api/sourcing/{id}/discover-suppliers`.
- **Generate RFQs** → `POST /api/sourcing/{id}/generate-rfqs` once candidates exist.

### States

- Loading/discovering.
- Empty/no suppliers found: explain that discovery returned no candidates and do not enable RFQ generation.
- Populated.
- Duplicate discovery: return existing candidates or show that discovery is already complete, consistent with current service behavior.
- Error: safe provider failure and retry.

## 5.6 RFQ Generation / RFQ Review

### Purpose

Let users inspect supplier-specific RFQ messages before treating them as simulated outreach.

### User goal

Understand what each candidate would receive and identify that no email has been sent.

### Layout/components

- RFQ list grouped by supplier.
- Supplier name, subject, status, and message body.
- Expand/collapse long message content.
- “Simulated” badge and explanatory callout.
- Response-entry affordance for each RFQ.

### Data

`RFQResponse` includes:

- `id`;
- `sourcing_request_id`;
- `supplier_id`;
- `subject`;
- `message_body`;
- `status`;
- `sent_at`;
- `created_at`.

The workspace RFQ read route returns supplier name plus the display fields above.

### Actions

- **Generate RFQs** → `POST /api/sourcing/{id}/generate-rfqs`.
- **View RFQs** → `GET /api/sourcing/{id}/rfqs`.
- **Add Supplier Response** → open manual paste form; no outbound communication occurs.

### States

- Empty: explain that supplier discovery must happen first.
- Generating: disable duplicate generation and show AI generation progress.
- Populated: show all generated messages.
- Already generated: return/display existing RFQs rather than imply a second send.
- Error: show that RFQ generation failed and no RFQ data was saved when applicable.

## 5.7 Supplier Response / Quote Review

### Purpose

Capture a manually pasted supplier response and show the resulting structured quote.

### User goal

Turn supplier-provided text into comparable commercial and technical data.

### Layout/components

- RFQ-specific response form.
- Multiline response text area.
- Optional document name.
- Submit/extract action.
- Quote result summary associated with the supplier.
- Missing information and specification-compliance indicators.

### Data

Quote fields:

- supplier identity from the RFQ relationship;
- unit price;
- total price;
- MOQ;
- lead time;
- payment terms;
- shipping;
- specification compliance;
- notes.

The supplier-response model also stores raw document text/name, status, received timestamp, and extracted data, but raw response content should be progressively disclosed because it may be lengthy.

### Actions

- **Submit & Extract Quote** → `POST /api/sourcing/{id}/rfqs/{rfq_id}/respond` with multipart `response_text` and optional `document_name`.
- **View quotes** → `GET /api/sourcing/{id}/quotes`.
- **Compute bid leveling** → `GET /api/sourcing/{id}/bid-leveling` after usable quotes exist.

### States

- Empty response form.
- Disabled submit for blank text.
- Processing quote extraction.
- Success: show response accepted and quote extracted.
- Invalid/malformed response: explain that pricing or required information could not be reliably extracted; do not imply a valid quote exists.
- Duplicate response: explain that one response already exists for this RFQ.
- AI failure: show safe extraction failure; preserve the pasted text locally where possible.

## 5.8 Bid Leveling / Quote Comparison

### Purpose

Present supplier quotes side by side so the procurement user can compare price and commercial/technical conditions.

### User goal

Identify tradeoffs without treating lowest price as an automatic purchasing decision.

### Layout/components

- Comparison table.
- Supplier identity and location.
- Provenance badge.
- Unit price and total price.
- MOQ.
- Lead time.
- Payment terms.
- Specification-compliance indicators.
- Shipping.
- Notes/missing information via disclosure.
- Best-price marker only where supplied by backend.

### Backend data

`GET /api/sourcing/{id}/bid-leveling` returns:

- `sourcing_request_id`;
- `rows`;
- `column_names`.

Rows include supplier identity, quote values, specification compliance, notes, and `best_price`.

### Actions

- **Compute Bid Leveling** → `GET /api/sourcing/{id}/bid-leveling`.
- **Open recommendation** → after comparison, use the recommendation section/action.

### States

- Empty/no quotes: explain that supplier responses and quotes are required.
- Loading/computing.
- Populated comparison.
- Missing fields: render `—`, “Not provided,” or equivalent; never fabricate values.
- Partial specification compliance: use explicit labels/tooltips, not unexplained color alone.
- Error: safe API error and retry.

### UX requirements

- Preserve supplier identity in every row.
- Keep demo/AI-suggested provenance visible in the table.
- Avoid declaring an objectively “best supplier”; `best_price` is only a price comparison marker.
- Make currency visible when quote data provides it; current comparison rows do not expose a currency field, so do not invent one.

## 5.9 AI Recommendation and Approval

### Purpose

Turn persisted quote comparison data into an explainable recommendation requiring a human decision.

### User goal

Review why a supplier is recommended, understand risks, and explicitly approve the recommendation.

### Layout/components

- Recommendation card/panel.
- Recommended supplier name.
- Recommendation status: recommended or approved.
- Reasoning.
- Risks with severity.
- Key factors/alternatives only if returned by the endpoint/provider contract.
- Clear separation between recommendation and approval.
- Approval confirmation control.

### Data

Recommendation model:

- `id`;
- `sourcing_request_id`;
- `supplier_id`;
- `reasoning`;
- `risks`;
- `status`;
- `created_at`.

The current recommendations read route additionally returns supplier name. Do not invent an approval user, approval timestamp, rejection reason, or confidence score; those are not currently provided.

### Actions

- **Generate Recommendation** → `POST /api/sourcing/{id}/recommend`; requires usable quotes.
- **View recommendations** → `GET /api/sourcing/{id}/recommendations`.
- **Approve Supplier** → `POST /api/sourcing/{id}/approve/{recommendation_id}`; then the current frontend requests PO generation.
- **Request More Information** is present visually in the current component but has no backend operation. Treat it as unavailable or clearly non-functional until a route exists; do not design it as a working action.

### States

- No recommendation: explain that quote comparison is required.
- Generating: show AI processing and prevent duplicate generation.
- Recommended: approval required; PO action unavailable.
- Approved: show explicit approved state and enable draft PO transition.
- Already approved: display idempotent approved state without implying a second approval event.
- Error: sanitized recommendation/approval failure.

### UX requirements

- Approval must be a deliberate human action, not a side effect of viewing.
- The recommendation must be labeled as AI-generated advice, not an automated purchasing decision.
- Risks and missing information should be visible before approval.

## 5.10 Draft Purchase Order

### Purpose

Display the draft PO generated from an approved recommendation and persisted sourcing data.

### User goal

Review supplier, line items, prices, subtotal, delivery, terms, and draft status before any future sending workflow.

### Layout/components

- Draft status header.
- Supplier identity.
- Line-item table with item, quantity, unit price, and total.
- Subtotal summary.
- Delivery and payment terms.
- Clear “Draft” indicator.
- Unavailable export control labeled as unavailable.

### Data

Purchase order fields:

- `id`;
- `sourcing_request_id`;
- `supplier_id`;
- `items`;
- `subtotal`;
- `delivery`;
- `terms`;
- `status`;
- `created_at`.

The current workspace PO list additionally displays supplier name.

### Actions

- **Generate Draft PO** → `POST /api/sourcing/{id}/generate-po/{recommendation_id}`; only after approval.
- **View POs** → `GET /api/sourcing/{id}/purchase-orders`.
- **Export PDF** → unavailable; show disabled “Coming Later” treatment because no PDF endpoint exists.
- **Print** → if retained, label it as browser print only and do not imply generated/exported PDF functionality.

### States

- Empty/pre-approval: explain that approval is required.
- Generating: show draft creation progress.
- Populated: show persisted draft and status.
- Duplicate generation: display existing draft rather than create an unintended duplicate.
- Error: explain that no draft PO was created if generation failed.

### UX requirements

- Never label a draft as sent, issued, or approved for purchase.
- Make subtotal and line-item totals legible, but do not claim tax/freight/grand total because those fields are not currently modeled.

## 5.11 Timeline / Activity

### Purpose

Make the request’s progress traceable and explain what has already happened.

### User goal

Understand the sequence of AI and human milestones without inspecting technical logs.

### Layout/components

- Horizontal progress indicator on desktop or vertical timeline on narrow screens.
- Event label and timestamp.
- Current step emphasis.
- Simulated/AI/human markers where known.

### Data

The current implementation stores `ai_timeline` as serialized JSON text on the sourcing request. Existing event names include:

- `RFQ Uploaded`;
- `Requirements Extracted`;
- `Suppliers Found`;
- `RFQs Generated (Simulated)`;
- `Responses Received`;
- `Quotes Normalized`;
- `Bids Leveled`;
- `Recommendation Ready`;
- `Supplier Approved`;
- `PO Drafted`;
- optionally `Sourcing Completed`.

### States

- Empty/early: show the first recorded event and pending milestones.
- Populated: preserve chronological order.
- Reloaded: reconstruct entirely from `GET /api/sourcing/{id}`.
- Malformed timeline: gracefully show available status and a recoverable activity error rather than crashing the workspace.

## 6. Navigation Model

### Global navigation

The MVP needs only:

- Dashboard/home.
- New Sourcing Request.
- Current sourcing workspace.

Avoid permanent navigation for unavailable areas such as suppliers directory, email inbox, analytics, settings, or administration.

### Back behavior

- Workspace → Dashboard.
- Intake cancel → previous/dashboard.
- Successful intake → new workspace.
- Failed actions → remain on the current workspace with context intact.

### Deep links

`/sourcing/{id}` is a meaningful persisted deep link. Loading it should retrieve the request and associated data from the backend. Invalid IDs should produce a clear not-found state.

## 7. User-Facing Workflow and State Model

```text
New request submitted
  ↓ POST /api/sourcing/intake
Requirements extracted
  ↓ user reviews/edits
Suppliers found
  ↓ POST /discover-suppliers
RFQs generated (simulated)
  ↓ POST /generate-rfqs
Responses received / quotes extracted
  ↓ manual response paste + AI extraction
Bids leveled
  ↓ GET /bid-leveling
Recommendation ready
  ↓ human reviews
Approved
  ↓ explicit approval
PO drafted
```

### State-to-action guidance

| State | Primary UI emphasis | Allowed next action |
|---|---|---|
| `draft` | Intake/incomplete request | Provide analyzable content or reload |
| `requirements_extracted` | Requirements review | Discover suppliers |
| `suppliers_found` | Candidate review | Generate RFQs |
| `rfqs_sent` | Simulated outreach / waiting for manual responses | Paste responses |
| `responses_received` / `quotes_normalized` | Quote review | Bid leveling |
| `bids_leveled` | Comparison | Generate recommendation |
| `recommendation_ready` | AI advice and risks | Approve recommendation |
| `approved` | Human decision recorded | Generate draft PO |
| `po_drafted` | Draft PO review | Optional completion if exposed |
| `completed` | Historical/completed view | No purchasing action implied |

The UI should use backend errors as the final authority because some stages can be partially complete, and the current service supports idempotent returns for selected operations.

## 8. Backend/API Mapping

| User-facing capability | Method and route | UI use |
|---|---|---|
| Dashboard metrics | `GET /api/sourcing/dashboard` | Load aggregate counts |
| Request list | `GET /api/sourcing/` | Populate recent requests |
| Intake | `POST /api/sourcing/intake` | Create request and extract requirements |
| Legacy create route | `POST /api/sourcing/` | Existing backend route; not primary frontend path |
| Request detail | `GET /api/sourcing/{id}` | Reconstruct workspace |
| Request edit | `PATCH /api/sourcing/{id}` | Update title/description/date |
| Requirement edit | `POST /api/sourcing/{id}/requirements/{req_id}/update` | Save requirement edits |
| Supplier discovery | `POST /api/sourcing/{id}/discover-suppliers` | Generate/persist candidates |
| RFQ generation | `POST /api/sourcing/{id}/generate-rfqs` | Generate/persist simulated RFQs |
| RFQ list | `GET /api/sourcing/{id}/rfqs` | Display messages and response controls |
| Response ingestion | `POST /api/sourcing/{id}/rfqs/{rfq_id}/respond` | Paste response and extract quote |
| Quotes | `GET /api/sourcing/{id}/quotes` | Load normalized quotes |
| Bid leveling | `GET /api/sourcing/{id}/bid-leveling` | Load comparison matrix |
| Recommendation generation | `POST /api/sourcing/{id}/recommend` | Generate AI recommendation |
| Recommendation list | `GET /api/sourcing/{id}/recommendations` | Load recommendation card |
| Approval | `POST /api/sourcing/{id}/approve/{rec_id}` | Record human approval |
| Draft PO generation | `POST /api/sourcing/{id}/generate-po/{rec_id}` | Create draft PO after approval |
| PO list | `GET /api/sourcing/{id}/purchase-orders` | Load persisted draft PO |
| Completion | `POST /api/sourcing/{id}/complete` | Optional explicit completion; currently not used by frontend |

## 9. Global Loading, Error, Empty, and Success Patterns

### Loading

- Use page-level loading for initial reads.
- Use operation-specific loading labels for AI/database actions.
- Disable the relevant action while in flight.
- Avoid making the whole workspace unusable for a single section action.

### Errors

- Show a concise human-readable message near the affected section.
- Preserve user-entered response text where possible.
- Provide retry when the operation is safe to retry.
- Use conflict language for duplicates or invalid state, e.g. “This RFQ already has a response.”
- Never display stack traces, SQL, filesystem paths, credentials, or raw provider payloads.

### Empty states

Every section must explain both what is missing and the next action:

- no requests → create request;
- no requirements → complete intake;
- no suppliers → run discovery;
- no RFQs → discover suppliers and generate RFQs;
- no quotes → paste supplier responses;
- no bid matrix → obtain usable quotes;
- no recommendation → run bid leveling/generate recommendation;
- no PO → approve recommendation.

### Success feedback

Use inline status changes, timeline updates, and persisted data refreshes. Avoid success messages that imply unsupported external effects, such as “Email sent” or “PO submitted.”

### Duplicate actions

- Preserve idempotent results where backend behavior returns existing suppliers, RFQs, recommendations, or PO.
- Show an explicit conflict for duplicate supplier responses.
- Disable buttons while requests are pending.

## 10. AI-vs-Human Interaction Rules

| Information type | Required UI treatment |
|---|---|
| User-entered RFQ/context | Identify as request input |
| AI-extracted requirements | Label “AI extracted — review” until user confirms/edits |
| AI-suggested supplier | Label “AI Suggested”; state not independently verified |
| Generated RFQ | Label “Generated” and “Simulated”; never “Sent” unless a real delivery capability is added |
| Manually pasted supplier response | Label supplier-provided/manual input |
| Extracted quote | Label extracted/normalized and show missing information |
| AI recommendation | Label AI recommendation/advice |
| Human approval | Label approved by user; keep distinct from AI recommendation |
| Draft PO | Label “Draft”; never imply sent or issued |
| Demo provider data | Clearly mark demo/simulated where provenance is available |

Do not invent confidence percentages, verification scores, supplier trust scores, or approval metadata not returned by the backend.

## 11. API Contract and Data Presentation Notes

- Use IDs internally but do not make users interpret UUIDs as primary content.
- Render nullable fields as “Not provided” or `—`.
- Render timestamps in a readable local format while retaining precise timestamps in detail views/tooltips.
- Render flexible JSON specifications and constraints as labeled key/value data, not raw JSON by default.
- Preserve decimal prices as numeric values with visible currency context only where the backend supplies or product policy defines it.
- Do not assume `supplier_name` exists on every generic `RecommendationResponse`; the current recommendations list route adds it, while the model response schema itself centers on IDs.
- Several frontend API helpers use `any`; the design should nevertheless specify the actual fields above and avoid depending on undocumented fields.

## 12. Responsive Behavior Requirements

### Desktop

- Primary layout target.
- Use a wide workspace with readable section widths.
- Keep bid leveling horizontally scannable with sticky supplier/header context if needed.
- Allow timeline and request status to remain visible near the top.

### Tablet

- Collapse multi-column requirement/supplier cards as needed.
- Preserve comparison table usability through horizontal scrolling or a deliberate stacked comparison mode.
- Keep primary action controls visible without excessive scrolling.

### Mobile

- Treat the workspace as a vertical sequence of workflow sections.
- Use compact status/progress summary at the top.
- Convert tables to horizontally scrollable regions or stacked supplier cards; do not hide critical price/lead-time/specification fields.
- Keep response-paste forms usable with touch input.
- Make approval confirmation and draft status prominent.
- Preserve back-to-dashboard navigation.

## 13. Design Priorities

### First design pass: top five

1. **Sourcing Workspace** — establishes the product’s core operating model and information hierarchy.
2. **New Sourcing Request / Intake** — establishes the first-run experience and AI handoff.
3. **Bid Leveling / Quote Comparison** — demonstrates the core procurement decision value.
4. **AI Recommendation and Approval** — makes human-vs-AI responsibility clear.
5. **Dashboard** — establishes workload orientation and entry into active sourcing work.

### Second pass

- RFQ review and simulated outreach.
- Supplier response/quote review.
- Draft purchase order.
- Requirements review focused mode.
- Timeline refinements.

## 14. OpenDesign Handoff Notes

Design the product as a serious, information-dense B2B sourcing tool, not as a generic chatbot. The most important visual and interaction relationship is:

```text
unstructured request
→ AI-structured requirements
→ AI-suggested candidates
→ simulated outreach
→ supplier-provided response
→ comparable quote data
→ AI recommendation
→ explicit human approval
→ draft PO
```

The interface must preserve traceability at each handoff. A user should always know:

- what PartFlow generated;
- what came from a supplier or user;
- what is simulated;
- what still needs review;
- what has been approved;
- what remains unavailable.

Do not design authentication, RLS, supplier verification, real email sending, automatic email ingestion, PDF export, or autonomous purchasing in this pass. Those are future capabilities, not current product screens.

## DESIGN HANDOFF SUMMARY

- **Screens specified:** 12 named screens/sections, with the MVP consolidated into three primary routes: Dashboard, New Sourcing Request, and Sourcing Workspace.
- **Backend endpoints mapped:** 19 currently implemented sourcing/dashboard routes, including the primary intake, workflow mutation, retrieval, approval, PO, and completion routes.
- **Important states specified:** `draft`, `requirements_extracted`, `suppliers_found`, `rfqs_sent`, `responses_received`, `quotes_normalized`, `bids_leveled`, `recommendation_ready`, `approved`, `po_drafted`, and `completed`, plus loading, empty, error, processing, duplicate, approved, and not-found states.
- **Known product limitations represented:** DemoAI/AI-suggested suppliers, simulated RFQ outreach, manual supplier-response paste, quota-blocked live Gemini possibility, no supplier verification, no email delivery/inbound ingestion, no PDF export, and no authentication/RLS.
- **Top 5 screens to design first:** Sourcing Workspace, New Sourcing Request / Intake, Bid Leveling / Quote Comparison, AI Recommendation and Approval, Dashboard.
- **Core workflow:** `Create request → AI extract requirements → review → discover AI-suggested suppliers → generate simulated RFQs → paste supplier responses → extract quotes → bid leveling → AI recommendation → human approval → draft PO → timeline tracking`.
- **Most important UX principle:** Always make provenance and responsibility obvious: users must distinguish AI suggestions, supplier/user input, simulated actions, persisted facts, and human-approved decisions.
