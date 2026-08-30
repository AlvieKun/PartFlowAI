# Build Session — Frontend Stitch Design Integration

## Project
PartFlow AI

## Date
2026-08-30

## Session Type
UI / Frontend

## Objective
Reintegrate the finalized Google Stitch export (`stitch_partflow_b2b_procurement_interface/`) natively into the existing Next.js frontend, connecting every interactive element to the already-working FastAPI + Supabase backend. The goal was to make the interface feel like one intentionally designed "modern industrial sourcing operating environment" rather than a generic SaaS dashboard, while preserving truthful MVP product states (AI-suggested suppliers, simulated RFQ outreach, manual responses, unavailable PDF export, DemoAI working against real persisted backend state).

## What Changed

### Added
- `frontend/src/components/PartFlowPrimitives.tsx`
  - Shared design-system primitives: `TechnicalLabel`, `ProvenanceTag`, `WorkflowRail`, `SpatialObject`.
  - `WorkflowRail` renders the sourcing lifecycle as connected stages (INTAKE → REQUIREMENTS → SUPPLIERS → RFQs → RESPONSES → QUOTES → DECISION → PO) driven by the backend `status` string.
  - `ProvenanceTag` distinguishes AI SUGGESTED / DEMO DATA / SIMULATED / USER CONFIRMED / COMING LATER.
- New frontend routes and pages (relative to the Create Next App baseline):
  - `frontend/src/app/new/page.tsx` — new sourcing intake.
  - `frontend/src/app/sourcing/[id]/page.tsx` — sourcing workspace.
  - Other newly created source directories under `frontend/src/`: `components/`, `lib/`, `types/`.

### Modified
- `frontend/src/app/globals.css`
  - Added the Stitch-derived design system: Hanken Grotesk + JetBrains Mono fonts, terracotta primary accent, acid-lime AI/active state, off-white structural palette, hairline-bordered flat surfaces, technical grid background utility, and label/data typographic utilities.
- `frontend/src/app/layout.tsx`
  - Adopted the shared primitives and updated the app shell/navigation ("Map" and "Intake"), plus AI-provider and supplier-status indicators.
- `frontend/src/app/page.tsx`
  - Redesigned the dashboard as an active sourcing operations map with a live metrics strip, spatial portfolio nodes mapped to workflow stages, a recent request/decision ledger, and loading/empty/error states. Backed by `GET /api/sourcing/dashboard` and `GET /api/sourcing/`.
- Shared components restyled/updated:
  - `frontend/src/components/Timeline.tsx`
  - `frontend/src/components/BidLevelingMatrix.tsx`
  - `frontend/src/components/RecommendationCard.tsx`
  - `frontend/src/components/PurchaseOrderView.tsx`

### Removed
- None recorded.

## Technical Decisions
- The backend, database, Supabase configuration, and AI provider abstraction were NOT modified. The frontend continues to call the existing FastAPI routes (`/api/sourcing/*`) defined in `frontend/src/lib/api.ts`; it does not call Gemini directly and contains no backend secrets.
- No new frontend-driven fake workflow state was introduced: the workspace reloads persisted state from the backend (`GET /api/sourcing/{id}` plus RFQs, recommendations, purchase orders, bid leveling), preserving restart-safe behavior.
- Provenance is surfaced in the UI so AI-suggested/demo suppliers, simulated RFQ outreach, and manual supplier responses are clearly distinguishable from verified input.
- Spatial relationships (requirements → suppliers → RFQs → quotes → decision/PO) are represented as connected "SpatialObject" nodes and a workflow rail driven by backend status, rather than unrelated cards. Complex node-editor/graph mechanics were deliberately avoided.
- Care was taken to keep the design grounded in the actual backend capabilities (19 implemented sourcing routes) documented in `docs/UI_DESIGN_SPEC.md`.

## Problems Encountered
- The first `npm run build` after introducing `PartFlowPrimitives.tsx` failed (TypeScript/build error). The cause was an invalid/unused import in `PartFlowPrimitives.tsx`; it was removed, the file was corrected, and the build was rerun successfully.
- The live Preview previously reported an API state showing "Failed to fetch" because the separate FastAPI backend was not running in that restarted session. This is an environment/session issue, not an application defect.

### Problems from prior related sessions (context, not fixed here)
- Windows/psycopg `ProactorEventLoop` issue was resolved in an earlier session via `backend/run_server.py` (selector event-loop launcher) and `app/database.py` module-level policy. Separate-process Supabase workflow and restart persistence were verified in that earlier session.
- Live Gemini E2E remains externally blocked by HTTP 429/quota in prior sessions.

## Solutions
- Removed the invalid import that broke the build; reran the production build until it passed.
- Confirmed the frontend renders its error state (instead of fake data) when the backend is not running, which is the intended truthful behavior.
- Enforced the design system across pages by extracting shared primitives instead of styling each page independently.

## Architecture / Technical Details
- Frontend: Next.js 16 / React 19 / Tailwind CSS v4, with `src/lib/api.ts` as the single API client against `NEXT_PUBLIC_API_URL` (default `http://localhost:8000`).
- Storage convention: caches/temp/dev storage kept on D:; no secrets stored in the frontend. Backend secrets remain exclusively in `backend/.env`.
- The workspace derives its workflow stage from the backend `status` string (`draft` → `requirements_extracted` → `suppliers_found` → `rfqs_sent` → `responses_received` → `quotes_normalized`/`bids_leveled` → `recommendation_ready`/`approved` → `po_drafted`/`completed`).
- Timeline data is read from the persisted `ai_timeline` JSON field on the sourcing request.

## Testing & Verification
- **PASS** `npm run build` (includes TypeScript compilation and Next.js production build) after fixing the broken import.
- **PASS** Live Preview (`http://127.0.0.1:13002/`) rendered the Stitch-inspired portfolio/operations map successfully via the preview tools.
- **NOT TESTED IN THIS SESSION** backend pytest, demo E2E, and Alembic — the backend was not modified in this session; prior records show 11/11 pytest and 50/50 demo E2E already passing.
- **KNOWN STATE** Live Gemini E2E remains externally blocked by quota from prior sessions.

## Current State
- The frontend has been reimplemented along the Stitch design system with shared primitives, redesigned portfolio and intake, and a spatial sourcing workspace wired to the existing backend.
- The production build passes and the preview renders.
- The backend is unchanged and remains the functional source of truth.
- Live Gemini remains externally blocked by quota; DemoAIService is the reliable regression path.

## Next Steps
- Optionally add a supplier inspection drawer that opens from the spatial workspace without introducing a new backend capability, and browser-level workflow tests (refresh, navigation away/back, duplicate actions, API error recovery).
- Run the live Gemini E2E when quota becomes available, keeping Demo vs live provider results clearly separated.
- Continue to the product/design overhaul downstream once backend and UI readiness checks are complete.

## Files Changed
- `frontend/src/components/PartFlowPrimitives.tsx` (new)
- `frontend/src/app/globals.css` (modified)
- `frontend/src/app/layout.tsx` (modified)
- `frontend/src/app/page.tsx` (modified)
- `frontend/src/app/new/page.tsx` (new)
- `frontend/src/app/sourcing/[id]/page.tsx` (new)
- `frontend/src/components/Timeline.tsx`, `BidLevelingMatrix.tsx`, `RecommendationCard.tsx`, `PurchaseOrderView.tsx` (restyled/updated)
- `frontend/src/lib/api.ts`, `frontend/src/types/index.ts` (existing, used as the API client/type contract)
- `docs/build-logs/2026-08-30-frontend-stitch-design-integration.md` (this log)

## Notes for Future Writeup
- Good portfolio debugging story: extracting repeated visual patterns (typography, borders, provenance labels, workflow rail, spatial objects) into shared primitives to keep the product coherent across many Stitch screens, and fixing the resultant Build/import regression.
- Strong content on preserving "AI proposes, human decides" and truthful MVP labeling (AI-suggested vs verified suppliers, simulated RFQ outreach, unavailable PDF) directly in the UI.
- Demonstrate how the frontend stays faithful to real persisted backend state (reload-safe workspace) rather than inventing frontend-only workflow state — relevant to an interviewer around product engineering discipline.
- No credentials, URLs containing credentials, API keys, or environment-file contents are recorded here.