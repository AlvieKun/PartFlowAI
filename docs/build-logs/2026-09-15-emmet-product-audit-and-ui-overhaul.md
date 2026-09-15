# Build Session — Emmet Product Deepening, UI Overhaul, Customer-Discovery Research, Current-State Audit

## Project
Emmet (formerly PartFlow AI) — AI-assisted sourcing/procurement platform for high-mix, low-volume manufacturing.

## Date
2026-09-15

## Session Type
Feature / Refactor / UI / Backend / Database / AI / Other (research + audit)

## Objective
Four objectives accumulated across the session:
1. Upgrade the MVP into a functionally deeper, more realistic sourcing workflow (extended data model, deterministic quote engine, novel sourcing UX).
2. Overhaul the UI to a Vercel/Linear-grade design system with workflow-grouped navigation, no horizontal scroll, hidden scrollbar tracks, and procurement-specific interactions (bid-leveling focus mode, cost decomposition, procurement diffs).
3. Build a customer-discovery contact/email research database for Emmet validation using Agent Reach + public web research.
4. Produce a factual current-state audit of the whole codebase as the baseline for the next phase.

## What Changed

### Added
- **Backend**
  - `app/services/bid_engine.py` — deterministic sourcing engine: BOM↔quote-line matching (part number > drawing ref > token overlap), quote completeness, technical compliance checks (pass/warning/fail/insufficient_info — never fakes a pass), normalized cost (price breaks, NRE/tooling/setup amortization, demo FX rates, incoterm landed-cost factors), supplier ranking with explicit weights (cost .40 / technical .25 / lead .20 / risk .15).
  - `app/services/integrations.py` + `app/routers/integrations.py` — connections registry (8 providers, honest `not_connected` states), demo email/Drive fixtures, real email→workflow import path, CSV exports (bid leveling, normalized quotes, award comparison), Slack/Teams payload builders, RFC 5545 calendar generator.
  - `app/routers/sourcing.py` — new endpoints: outreach tracker, follow-up drafts, response ingestion, quote-line confirm, price breaks, exceptions list/decide, audit events, complete, award.
  - `app/models/quote.py` — `QuoteLineItem` (per-line commercial values with extraction provenance + buyer-confirmed values), `TechnicalException`, `Award`, `AuditEvent`, `Attachment` models; commercial envelope columns on `Quote`.
  - `app/models/requirement.py` — first-class part_number/revision/material/process/drawing_reference/specifications fields.
  - `app/models/supplier.py` — `is_demo` provenance (built/demo/coming_later).
  - `alembic/versions/0002_extended_sourcing.py` — migration for the extended schema.
  - Outreach/exception/award/PO services in `app/services/sourcing.py`.
- **Frontend**
  - `components/SideNav.tsx` — sticky workflow-grouped sidebar (Workspace/Sourcing/Suppliers/Commercial/Review/Decisions/System) + compact mobile nav.
  - `components/QuoteMatchBoard.tsx` — BOM↔quote-line relationship board with SVG connectors, search/filter toolbar, confirm/unmatch actions.
  - `components/BidVisuals.tsx` — tradeoff canvas, cost composition, price-break chart.
  - `components/ScenarioWorkspace.tsx` — split-award what-if builder (deterministic totals from real quote lines; explicitly not awarding).
  - `components/SupplierAlignment.tsx` — required capability × supplier declared capability matrix.
  - `components/VisualReview.tsx` — exception diff UI (required→offered), traceability strip, decision trail with audit evidence.
  - `components/ImportFromConnection.tsx` — demo email import panel.
  - `components/EmmetIcons.tsx` / `ConnectionIcons.tsx` — custom icon system + real brand icons.
  - Bid-leveling focus mode: selectable rows + `LevelingFocusPanel` (cost decomposition, commercial terms, price-break ladder, quoted lines with source evidence).
  - `Emmet_Email_Leads.xlsx` + `Emmet_Customer_Discovery_Leads.xlsx` at repo root — customer-discovery research (99 scored contacts; 42 published emails harvested from public pages).
  - `UI Revamp/` — Stitch design reference screens (visual reference only).
- **Docs**
  - `docs/build-logs/2026-09-15-emmet-product-audit-and-ui-overhaul.md` (this log).

### Modified
- `app/services/sourcing.py` (+~1200 lines): intake with commercial envelope + drawing matching, supplier selection/approval, RFQ generation, response ingestion with transactional rollback, bid leveling computation, deterministic recommendation (AI explains, code decides), approval + Award recording, PO generation, audit events, timeline.
- `app/ai/demo_service.py` (860 lines) — deterministic demo story (500 aluminium housings RFQ, 4 fictional suppliers, 4 realistic quotes with deliberate imperfections: partial response, expiring quote, material deviation, tolerance deviation). Extraction parses actual provided text; unknowns stay None/"Not provided".
- `app/ai/gemini_service.py` — real REST calls (httpx, retry+backoff on 429/5xx, global 3s rate spacing).
- `app/ai/factory.py` — provider selection: `AI_PROVIDER=demo` forces DemoAIService; else Gemini if key present.
- `app/database.py` — SQLite test runtimes create schema from models; production stays Alembic-managed.
- `app/main.py` — integrations router registered.
- Tests: `test_workflow.py` (7), `test_hardening.py` (4), standalone `test_e2e.py` (50-check harness).
- Frontend design system: Inter + JetBrains Mono typography, zinc monochrome + kiln-rust accent tokens, scrollbar discipline (hidden tracks, scrolling preserved), `overflow-x: hidden` guards, shared `PageHeader`/`SectionLabel`/`Button` primitives, compact page headers, table-fixed layouts (no min-width horizontal scroll), focus-visible rings.
- Workspace page (9 tabs): overview (metrics + commercial envelope + decision trail), requirements (BOM table + traceability + drawing package), suppliers (cards + capability matrix + approve), quotes (outreach tracker + match board + audit cards), review (exception diffs), bid leveling (standard table + visual mode + focus inspector), scenarios, decision (evidence-based recommendation card), PO & exports.

### Removed
- Old single-page workspace layout and generic dashboard cards (replaced by the tabbed workspace and work-queue dashboard).
- Legacy per-screen styling in favor of shared primitives.
- Leftover local test DB artifacts (`http_verify*.db`, `ui_verify*.db`, audit temp DBs).

## Technical Decisions
- **Deterministic engine owns all numbers; AI explains.** Ranking, matching, compliance, and cost math are pure code (`bid_engine.py`) so results are reproducible and testable. Gemini only writes prose reasoning and is skipped silently when unavailable. This keeps the product honest and demo-stable.
- **Demo-first AI provider.** `DemoAIService` parses the actual provided text (no invented commercial values), making the demo both safe to show and a real test of the pipeline.
- **Honest provenance everywhere.** Suppliers flagged `is_demo`; FX rates labeled demo; incoterm costs labeled estimates; OAuth providers report `not_connected`; simulated RFQ outreach says so in the UI. No fake PDF export, no autonomous email sending.
- **`QuoteLineItem` as the provenance unit.** Every extracted commercial value carries `source_snippet`, `extraction_confidence`, `match_status/method/confidence`, and separate `confirmed_*` buyer fields — enabling audit trails and the match board.
- **JSON for PO items and timeline kept for MVP** (queryability not yet required); relational for anything needing joins (quotes, exceptions, awards).
- **Scrollbar/overflow discipline:** hidden scrollbar tracks (`scrollbar-width: none`) while preserving scrolling; body-level `overflow-x: hidden`; tables use fixed layout + truncation + expandable detail rows instead of horizontal scroll.
- **CORS**: restricted localhost allowlist with credentials — fine for MVP, flagged for pre-deployment change.

## Problems Encountered
1. **Supabase project auto-paused** (free tier, ~7 days inactivity): every DB-backed request fails with `FATAL: (ENOTFOUND) tenant/user postgres.xhlvhgotebrtaiucinds not found` from the pooler. `/api/health` still passes (no DB). Only the user can restore it from the Supabase dashboard.
2. **CORS vs arbitrary dev ports**: the backend allowlist covers ports 3000/3001/13000/13001, but the Next dev server auto-bound 54392, so the browser blocked all API calls while curl worked. Diagnosed via preview network logs + curl.
3. **Tailwind v4 arbitrary-color class generation** was flaky for dynamically composed class names — fixed by keeping utility classes static.
4. **Supabase schema drift**: initial migration used PostgreSQL `JSONB` while ORM used generic `JSON` — alignment handled in migration `0002_extended_sourcing.py`.
5. **Email harvesting for discovery found almost no personal work emails** — most companies publish only generic inboxes or form-only contact pages. The spreadsheet honestly records 0 fabricated addresses; 42 verbatim-published emails (4 personal, 20 generic, 18 press/IR/HR).
6. **Gemini 429/quota** blocked live-AI E2E all session; all verification ran on DemoAI.

## Solutions
- Paused DB: documented in run doc; all verification used the SQLite test harness (`DATABASE_URL=sqlite+aiosqlite://...`) without weakening production PostgreSQL config.
- CORS: identified root cause and the exact fix (add port or `NEXT_PUBLIC_API_URL` proxy); left unimplemented as audit found it during analysis-only phase.
- Provenance/modeling: solved via `QuoteLineItem` + `is_demo` + explicit `fixture: True` flags end to end.
- Test isolation: SQLite-only `init_db` branch creates schema for tests; Alembic remains the only production path.

## Architecture / Technical Details
- Two backend routers (`sourcing`, `integrations`) over three services; ~6.5k backend LOC, ~3.5k frontend LOC.
- 13-table schema: `sourcing_requests`, `requirements`, `suppliers`, `rfqs`, `supplier_responses`, `quotes`, `quote_line_items`, `technical_exceptions`, `awards`, `recommendations`, `purchase_orders`, `attachments`, `audit_events`. Full ownership checks + cascade deletes; state machine `draft → requirements_extracted → suppliers_found → rfqs_sent → responses_received → quotes_normalized → bids_leveled → recommendation_ready → approved → po_drafted → completed`.
- Frontend state: local hooks + typed `api.ts` client; no state library (appropriate at this scale).
- Preview/dev: Next dev server auto-port; backend via `run_server.py` (Windows Selector event loop for psycopg async); run doc at `.freebuff/run.md`.

## Testing & Verification
- PASS — Demo E2E harness: 50/50 (SQLite, DemoAI) re-run during audit.
- PASS — pytest: 11/11 (7 workflow + 4 hardening) re-run during audit.
- PASS — `tsc --noEmit` clean; `next build` green (routes: `/`, `/new`, `/connections`, `/sourcing/[id]`, `/icon.svg`).
- PASS — Live preview DOM checks: no horizontal overflow, scrollbar tracks hidden, sticky sidebar present.
- PASS — `/api/health` 200; `/api/integrations/connections` 200 against running backend.
- PARTIALLY TESTED — Live Gemini: wired and previously verified; blocked by external 429/quota this session; DemoAI used for all pipeline verification.
- FAIL (environment, not code) — DB-backed endpoints through the live server: Supabase project paused (`tenant not found`). Restore required from Supabase dashboard.
- NOT TESTED — Real email/Drive/Slack/Calendar integrations (fixtures only by design).

## Current State
- Full sourcing workflow works end-to-end in demo mode against a real database engine; deployment is blocked only by the paused Supabase project and the CORS dev-port mismatch.
- UI reflects the new design system across all four routes; navigation is workflow-grouped (sidebar leaf items are dashboard-anchor duplicates — known cosmetic debt).
- Customer-discovery spreadsheets (99 contacts; 42 published emails) ready for outreach planning; nobody was contacted.

## Next Steps
- Restore Supabase project; add the dev port (or env-driven origins) to CORS; re-run live-DB E2E.
- Attempt one controlled live-Gemini E2E when quota allows.
- Binary document parsing (PDF/XLSX) for quotes/BOMs — biggest functional gap for real usage.
- Real supplier data source; SMTP-based "human clicks send" outreach.
- Convert sidebar anchor duplicates into real routes or collapse groups.
- Authentication + multi-user audit identity before any external deployment.

## Files Changed
Backend: `app/services/bid_engine.py` (new), `app/services/integrations.py` (new), `app/routers/integrations.py` (new), `app/services/sourcing.py`, `app/routers/sourcing.py`, `app/models/*` (quote, requirement, supplier, sourcing_request, rfq, __init__), `app/schemas/*` (6 files), `app/ai/{base,demo_service,gemini_service,operations}.py`, `app/database.py`, `app/main.py`, `alembic/versions/0002_extended_sourcing.py` (new), `tests/{test_e2e,test_hardening,test_workflow}.py`.
Frontend: `src/app/{globals.css,layout.tsx,page.tsx,new/page.tsx}`, `src/app/sourcing/[id]/page.tsx`, `src/app/connections/page.tsx` (new dir), `src/components/{SideNav,QuoteMatchBoard,BidVisuals,ScenarioWorkspace,SupplierAlignment,VisualReview,ImportFromConnection,EmmetIcons,ConnectionIcons,BidLevelingMatrix,PartFlowPrimitives,PurchaseOrderView,RecommendationCard}.tsx`, `src/lib/api.ts`, `src/types/index.ts`, `src/app/icon.svg` (new).
Research/docs: `Emmet_Email_Leads.xlsx`, `Emmet_Customer_Discovery_Leads.xlsx`, `docs/build-logs/2026-09-15-emmet-product-audit-and-ui-overhaul.md`.
Reference: `UI Revamp/` (Stitch design explorations).

## Notes for Future Writeup
- **"AI explains, code decides"**: the recommendation architecture (deterministic weighted scoring; LLM only authors prose) is a genuinely interesting pattern for trustworthy AI in procurement — strong portfolio material with the `bid_engine.py` test coverage as evidence.
- **Provenance-first data modeling**: `QuoteLineItem` carrying source snippet + confidence + separate buyer-confirmed values is the kind of audit-trail design interviewers ask about.
- **Honest-demo philosophy**: `is_demo` flags, `fixture: True`, "not verified" labels, simulated-send disclosure — a deliberate product-truthfulness strategy worth writing up.
- **Debugging stories**: the Supabase auto-pause diagnosis (pooler `ENOTFOUND tenant` on a healthy `/api/health`), and the CORS-vs-auto-port detective work (browser blocked, curl fine) are both instructive.
- **Procurement-diff UX**: rendering spec deviations like code diffs (`− required` / `+ offered`) is a novel interaction worth showcasing.
- Lessons: free-tier databases pause; dev-server auto-ports fight hardcoded CORS allowlists; deterministic cores make AI features testable.
