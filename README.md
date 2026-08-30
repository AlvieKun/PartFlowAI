# PartFlow AI — AI Sourcing Agent

AI-assisted sourcing platform for high-mix, low-volume procurement.

## Architecture

```
frontend/    Next.js + TypeScript + Tailwind CSS
backend/     Python FastAPI + SQLAlchemy + PostgreSQL
AI Layer:    Google Gemini (REST API) with demo fallback
```

## Quick Start

### Prerequisites

- Node.js 18+
- Python 3.12+
- PostgreSQL 14+ (or Docker); Supabase PostgreSQL is supported for the runtime database
- Google Gemini API key (optional — demo mode works without it)

### Option 1: Docker Compose

```bash
cp backend/.env.example backend/.env
# Edit backend/.env with your Gemini API key (optional)
docker compose up
```

- Frontend: http://localhost:3000
- Backend: http://localhost:8000
- API docs: http://localhost:8000/docs

### Option 2: Local Development

**Backend:**
```bash
cd backend
cp .env.example .env
# Set DATABASE_URL to your Supabase pooled psycopg URL and optionally set Gemini credentials
pip install -r requirements.txt
python run_server.py
```

**Frontend:**
```bash
cd frontend
npm install
npm run dev
```

## How It Works

1. **Upload RFQ/BOM** — Upload a document or describe what you need
2. **AI extracts requirements** — Parts, quantities, specifications, constraints
3. **Discover suppliers** — AI finds relevant suppliers based on requirements
4. **Generate RFQs** — AI creates supplier-specific RFQ messages (simulated)
5. **Ingest responses** — Paste supplier responses for AI extraction
6. **Bid leveling** — Side-by-side comparison matrix
7. **AI recommendation** — Explainable supplier recommendation
8. **Approve & draft PO** — Human approval triggers PO generation

## Database and Supabase configuration

The backend preserves its asynchronous SQLAlchemy architecture using psycopg 3 and can use Supabase PostgreSQL by setting `DATABASE_URL` to the Supabase pooled connection string with the `postgresql+psycopg://` scheme. SQLite remains available only for deterministic local tests. On Windows, start the backend with `python run_server.py` so psycopg async uses the selector event loop.

Supabase Auth, Storage, RLS, and the service-role integration are intentionally not implemented yet. `SUPABASE_SERVICE_ROLE_KEY` is reserved as a backend-only placeholder for a later infrastructure task.

Frontend-safe variables are limited to `NEXT_PUBLIC_API_URL`, `NEXT_PUBLIC_SUPABASE_URL`, and `NEXT_PUBLIC_SUPABASE_ANON_KEY`. Never place `DATABASE_URL`, `DIRECT_URL`, `SUPABASE_SERVICE_ROLE_KEY`, or `GEMINI_API_KEY` in frontend environment files.

## AI Provider

The application uses **Google Gemini** as the AI provider via REST API (no SDK required).

### How it works

```
AIService (abstract interface)
    ↓
GeminiAIService (REST API via httpx)
    ↓
DemoAIService (deterministic fallback)
```

### Configuration

| Variable | Description | Default |
|----------|-------------|---------|
| `AI_PROVIDER` | AI provider name | `gemini` |
| `GEMINI_API_KEY` | Google Gemini API key | (required for live AI) |
| `GEMINI_MODEL` | Gemini model name | `gemini-2.5-flash` |

### Demo Mode

When no `GEMINI_API_KEY` is configured, the application automatically falls back to a deterministic demo service with realistic sample data. The UI clearly marks demo/simulated content.

## Data Model

- SourcingRequest → Requirement (1:many)
- SourcingRequest → RFQ → SupplierResponse → Quote
- SourcingRequest → Recommendation → PurchaseOrder
- Supplier (standalone, referenced by RFQ/Recommendation/PO)

## Status

| Capability | Status |
|-----------|--------|
| RFQ/BOM Upload | Built |
| Requirement Extraction (Gemini) | Built |
| Supplier Discovery (Gemini) | Built — AI Suggested |
| RFQ Generation (Gemini) | Built — Simulated Send |
| Response Ingestion | Built |
| Quote Extraction (Gemini) | Built |
| Bid Leveling | Built |
| AI Recommendation (Gemini) | Built |
| Human Approval | Built |
| Draft PO (Gemini) | Built |
| Real Supplier Verification | Coming Later |
| Email Integration | Coming Later |
| Real Supplier Database | Coming Later |
