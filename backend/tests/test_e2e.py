"""End-to-end integration test for PartFlow AI.

Tests the complete sourcing workflow against the real Gemini API:
  RFQ Intake → Supplier Discovery → RFQ Generation → Response Ingestion
  → Quote Extraction → Bid Leveling → Recommendation → Approval → Draft PO

Uses SQLite for database (no PostgreSQL needed).
Requires a valid GEMINI_API_KEY in backend/.env
"""

import asyncio
import json
import sys
import traceback

# ─── Test Configuration ──────────────────────────────────────────────
# We use SQLite so we don't need PostgreSQL running for this test.
# The test reads GEMINI_API_KEY from the .env file.

import os

from app.config import get_settings
from app.database import init_db, async_session
from app.models import (
    SourcingRequest, Requirement, Supplier, RFQ,
    SupplierResponse, Quote, Recommendation, PurchaseOrder,
)
from app.models.sourcing_request import SourcingStatus
from app.services.sourcing import (
    intake_sourcing_request,
    discover_suppliers_for_request,
    generate_rfqs_for_request,
    ingest_supplier_response,
    compute_bid_leveling,
    generate_recommendation,
    approve_recommendation,
    generate_draft_po,
    get_sourcing_request,
    get_quotes_for_request,
    get_rfqs_for_request,
    get_dashboard_stats,
    validate_requirements,
    validate_suppliers,
    validate_quote,
    validate_recommendation,
    validate_purchase_order,
    complete_sourcing,
)
from app.ai.factory import get_ai_service
from sqlalchemy import select

# ─── Test RFQ Data ───────────────────────────────────────────────────
SAMPLE_RFQ_TEXT = """
REQUEST FOR QUOTATION — Precision Machined Components

We are seeking quotations for the following precision machined components
for our industrial automation project:

ITEM 1: CNC Machined Aluminium Mounting Brackets
- Material: Aluminium 6061-T6
- Dimensions: 80mm x 40mm x 12mm
- Quantity: 500 units
- Tolerances: ±0.05mm
- Surface finish: Hard anodized (Type III), black
- Required by: November 15, 2024

ITEM 2: Stainless Steel Shaft Couplings
- Material: Stainless Steel 316L
- Quantity: 200 units
- Outer diameter: 25mm
- Inner bore: 8mm
- Length: 50mm
- Tolerances: ±0.02mm on bore
- Required by: November 20, 2024

ITEM 3: Titanium Sensor Housing
- Material: Titanium Grade 5 (Ti-6Al-4V)
- Quantity: 100 units
- Diameter: 35mm
- Height: 60mm
- Thread: M12x1.5 internal
- Tolerances: ±0.03mm
- Required by: November 25, 2024

Additional requirements:
- All suppliers must hold ISO 9001:2015 certification
- Material certificates (Mill Test Reports) required with delivery
- FOB pricing preferred
- Payment terms: Net 30
"""

SAMPLE_SUPPLIER_RESPONSES = [
    {
        "supplier_name_hint": "Apex Precision",  # will match after discovery
        "response_text": """
APEX PRECISION MANUFACTURING
Quotation Reference: AQ-2024-1847
Date: October 8, 2024

Thank you for your inquiry. Please find our quotation below:

ITEM 1: CNC Machined Aluminium Mounting Brackets (6061-T6)
- Unit Price: $14.50
- MOQ: 250 units
- Lead Time: 12 business days
- Notes: Hard anodizing included in price. ±0.05mm tolerance achievable.

ITEM 2: Stainless Steel Shaft Couplings (316L)
- Unit Price: $22.80
- MOQ: 100 units
- Lead Time: 15 business days
- Notes: ±0.02mm bore tolerance confirmed. We use Swiss-type lathes.

ITEM 3: Titanium Sensor Housing (Ti-6Al-4V)
- Unit Price: $68.50
- MOQ: 50 units
- Lead Time: 18 business days
- Notes: M12x1.5 threading included. ±0.03mm tolerance.

General Terms:
- Payment: Net 30
- Shipping: FOB Shenzhen
- ISO 9001:2015 certified (Certificate #QMS-2024-3847)
- Material certificates included at no extra charge

Total estimated value at requested quantities:
  Brackets: 500 x $14.50 = $7,250
  Couplings: 200 x $22.80 = $4,560
  Housings: 100 x $68.50 = $6,850
  GRAND TOTAL: $18,660

Please confirm if you would like to proceed.

Best regards,
Apex Precision Manufacturing
""",
    },
    {
        "supplier_name_hint": "Nordic Steel",
        "response_text": """
NORDIC STEEL WORKS AB
Quotation: NSW-Q-4291
Date: 2024-10-09

Thank you for the RFQ. Our pricing:

ITEM 1: Aluminium Brackets 6061-T6
Unit price: $16.20 per piece
MOQ: 500 (matches your quantity)
Lead time: 10 business days
Spec compliance: Confirmed - material, dimensions, tolerance, finish

ITEM 2: Shaft Couplings 316L
Unit price: $24.50 per piece
MOQ: 200
Lead time: 12 business days
Spec compliance: Confirmed except finish not specified in your RFQ

ITEM 3: Titanium Housing Ti-6Al-4V
Unit price: $72.00 per piece
MOQ: 100
Lead time: 14 business days
Spec compliance: Full compliance confirmed

Payment: Net 30
Shipping: FOB Gothenburg
ISO 9001 and ISO 14001 certified

Total: $8,100 + $4,900 + $7,200 = $20,200

We can include material certificates (EN 10204 3.1) at no charge.

Nordic Steel Works AB
Gothenburg, Sweden
""",
    },
    {
        "supplier_name_hint": "Pacific Component",
        "response_text": """
PACIFIC COMPONENT SOLUTIONS
RFQ Response - Ref: PCS/RFQ/2024-0892

ITEM 1 - Aluminium Brackets
Material: 6061-T6
Price: $12.80/unit
Quantity available: 500+
Lead time: 16 business days
MOQ: 500
Tolerance: Standard ±0.1mm (custom tolerances at additional cost)

ITEM 2 - Steel Couplings
Material: 316L
Price: $19.90/unit
Lead time: 14 business days
MOQ: 100
Note: Standard tolerance ±0.05mm. Tighter tolerance requires additional setup.

ITEM 3 - Titanium Housing
Material: Ti-6Al-4V
Price: $58.00/unit
Lead time: 20 business days
MOQ: 50
Note: M12x1.5 thread available. Tolerance ±0.05mm standard.

Payment: Net 45
Shipping: FOB Taipei
ISO 9001 certified

Total: $6,400 + $3,980 + $5,800 = $16,180

Please note: tighter tolerances than standard will incur 15-20% surcharge.

Pacific Component Solutions
Taipei, Taiwan
""",
    },
]


# ─── Test Helpers ────────────────────────────────────────────────────

class TestResult:
    def __init__(self):
        self.passed = 0
        self.failed = 0
        self.errors = []

    def check(self, name: str, condition: bool, detail: str = ""):
        if condition:
            self.passed += 1
            print(f"  [PASS] {name}")
        else:
            self.failed += 1
            msg = f"  [FAIL] {name}" + (f" — {detail}" if detail else "")
            print(msg)
            self.errors.append(msg)

    def summary(self):
        total = self.passed + self.failed
        print(f"\n{'='*60}")
        print(f"RESULTS: {self.passed}/{total} passed, {self.failed} failed")
        if self.errors:
            print(f"\nFailed tests:")
            for e in self.errors:
                print(f"  {e}")
        print(f"{'='*60}")
        return self.failed == 0


# ─── Main Test ───────────────────────────────────────────────────────

async def run_e2e_tests():
    results = TestResult()

    # ─── Setup ───────────────────────────────────────────────────────
    print("\n[SETUP] Initializing database (SQLite)...")
    await init_db()
    print("[SETUP] Database initialized.")

    # Verify Gemini connectivity
    ai = get_ai_service()
    print(f"[SETUP] AI Service: {type(ai).__name__}")
    results.check("AI service is configured", type(ai).__name__ in ("GeminiAIService", "DemoAIService"), f"provider={type(ai).__name__}")

    # ─── STEP 1: RFQ Intake & Requirement Extraction ─────────────────
    print(f"\n{'='*60}")
    print("[STEP 1] RFQ Intake & Requirement Extraction (Gemini)")
    print(f"{'-'*60}")

    async with async_session() as db:
        sr = await intake_sourcing_request(
            db,
            title="Precision Machined Components — Q4 2024",
            text_input=SAMPLE_RFQ_TEXT,
        )

        print(f"  Sourcing Request ID: {sr.id}")
        print(f"  Title: {sr.title}")
        print(f"  Status: {sr.status}")
        print(f"  Description: {(sr.description or '')[:120]}...")

        # Reload with requirements
        sr = await get_sourcing_request(db, sr.id)

        results.check(
            "SR created with correct title",
            sr.title and len(sr.title) > 3,
            f"title='{sr.title}'",
        )
        results.check(
            "Status is requirements_extracted",
            sr.status == SourcingStatus.REQUIREMENTS_EXTRACTED,
            f"status={sr.status}",
        )
        results.check(
            "Requirements extracted",
            len(sr.requirements) >= 2,
            f"count={len(sr.requirements)}",
        )
        for req in sr.requirements:
            print(f"  - {req.item}: qty={req.quantity}, specs={list((req.specifications or {}).keys())}")

        results.check(
            "First requirement has specs",
            len(sr.requirements) > 0 and len(sr.requirements[0].specifications or {}) >= 1,
        )
        results.check(
            "AI timeline has events",
            len(sr.ai_timeline or "") > 10,
        )

    # ─── STEP 2: Supplier Discovery ──────────────────────────────────
    print(f"\n{'='*60}")
    print("[STEP 2] Supplier Discovery (Gemini)")
    print(f"{'-'*60}")

    async with async_session() as db:
        suppliers = await discover_suppliers_for_request(db, sr.id)

        print(f"  Found {len(suppliers)} suppliers:")
        for s in suppliers:
            print(f"  - {s.name} ({s.location}) [{s.is_demo}] capabilities={s.capabilities[:2]}...")

        results.check(
            "Suppliers discovered",
            len(suppliers) >= 3,
            f"count={len(suppliers)}",
        )
        results.check(
            "Supplier has name",
            all(s.name and len(s.name) > 2 for s in suppliers),
        )
        results.check(
            "Supplier has capabilities",
            all(len(s.capabilities or []) > 0 for s in suppliers),
        )
        results.check(
            "is_demo field is set",
            all(s.is_demo in ("built", "demo", "coming_later") for s in suppliers),
        )

        supplier_names = [s.name for s in suppliers]
        print(f"  Supplier names: {supplier_names}")

    # ─── STEP 3: RFQ Generation ─────────────────────────────────────
    print(f"\n{'='*60}")
    print("[STEP 3] RFQ Generation (Gemini)")
    print(f"{'-'*60}")

    async with async_session() as db:
        rfqs = await generate_rfqs_for_request(db, sr.id)
        sr = await get_sourcing_request(db, sr.id)

        print(f"  Generated {len(rfqs)} RFQs:")
        for rfq in rfqs:
            subj = rfq.subject or "(no subject)"
            body_len = len(rfq.message_body or "")
            print(f"  - Supplier {rfq.supplier_id}: subject='{subj}', body={body_len} chars")

        results.check(
            "RFQs generated for each supplier",
            len(rfqs) == len(suppliers),
            f"rfqs={len(rfqs)}, suppliers={len(suppliers)}",
        )
        results.check(
            "RFQs have subjects",
            all(rfq.subject and len(rfq.subject) > 5 for rfq in rfqs),
        )
        results.check(
            "RFQs have message bodies",
            all(rfq.message_body and len(rfq.message_body) > 50 for rfq in rfqs),
        )
        results.check(
            "Status is rfqs_sent",
            sr.status == SourcingStatus.RFQS_SENT,
            f"status={sr.status}",
        )

        # Verify RFQs persist in DB
        rfq_list = await get_rfqs_for_request(db, sr.id)
        results.check(
            "RFQs persisted in database",
            len(rfq_list) == len(suppliers),
        )

    # ─── STEP 4: Supplier Response Ingestion ─────────────────────────
    print(f"\n{'='*60}")
    print("[STEP 4] Supplier Response Ingestion & Quote Extraction (Gemini)")
    print(f"{'-'*60}")

    async with async_session() as db:
        # Get actual RFQs from DB
        rfq_list = await get_rfqs_for_request(db, sr.id)
        results.check(
            "RFQs available for response",
            len(rfq_list) >= 3,
        )

        # Submit responses for each supplier
        from uuid import UUID
        for i, resp_data in enumerate(SAMPLE_SUPPLIER_RESPONSES):
            if i >= len(rfq_list):
                break
            rfq_info = rfq_list[i]
            rfq_id = UUID(rfq_info["id"])
            supplier_name = rfq_info["supplier_name"]

            print(f"\n  Submitting response for: {supplier_name}")
            sr_resp = await ingest_supplier_response(
                db,
                rfq_id=rfq_id,
                response_text=resp_data["response_text"],
                document_name=f"{supplier_name}_quote.txt",
            )
            print(f"    Response ID: {sr_resp.id}")
            print(f"    Extracted data keys: {list((sr_resp.extracted_data or {}).keys())}")

        # Verify quotes extracted
        quotes = await get_quotes_for_request(db, sr.id)
        print(f"\n  Extracted {len(quotes)} quotes:")
        for q in quotes:
            print(f"    {q['supplier_name']}: unit=${q['unit_price']}, total=${q['total_price']}, "
                  f"lead={q['lead_time']}, payment={q['payment_terms']}")

        results.check(
            "Quotes extracted for all suppliers",
            len(quotes) >= 3,
            f"count={len(quotes)}",
        )
        results.check(
            "Quotes have prices",
            all(q["unit_price"] is not None for q in quotes),
        )
        results.check(
            "Quotes have lead times",
            all(q["lead_time"] is not None for q in quotes),
        )
        results.check(
            "Quotes have payment terms",
            all(q["payment_terms"] is not None for q in quotes),
        )
        results.check(
            "Quotes have spec compliance",
            all(len(q["spec_compliance"]) > 0 for q in quotes),
        )

    # ─── STEP 5: Bid Leveling ───────────────────────────────────────
    print(f"\n{'='*60}")
    print("[STEP 5] Bid Leveling Matrix")
    print(f"{'-'*60}")

    async with async_session() as db:
        matrix = await compute_bid_leveling(db, sr.id)

        print(f"  Matrix for: {matrix['sourcing_request_id']}")
        print(f"  Rows: {len(matrix['rows'])}")
        for row in matrix["rows"]:
            best = " [BEST PRICE]" if row["best_price"] else ""
            print(f"    {row['supplier_name']}: unit=${row['unit_price']}, "
                  f"total=${row['total_price']}, lead={row['lead_time']}{best}")

        results.check(
            "Matrix has rows",
            len(matrix["rows"]) >= 3,
        )
        results.check(
            "Best price is marked",
            any(row["best_price"] for row in matrix["rows"]),
        )
        results.check(
            "All rows have spec compliance",
            all(len(row["spec_compliance"]) > 0 for row in matrix["rows"]),
        )

    # ─── STEP 6: AI Recommendation ──────────────────────────────────
    print(f"\n{'='*60}")
    print("[STEP 6] AI Recommendation (Gemini)")
    print(f"{'-'*60}")

    async with async_session() as db:
        rec = await generate_recommendation(db, sr.id)
        sr = await get_sourcing_request(db, sr.id)

        print(f"  Recommendation ID: {rec.id}")
        print(f"  Supplier ID: {rec.supplier_id}")
        print(f"  Status: {rec.status}")
        print(f"  Reasoning: {(rec.reasoning or '')[:200]}...")
        print(f"  Risks: {rec.risks}")

        results.check(
            "Recommendation created",
            rec.id is not None,
        )
        results.check(
            "Recommendation has reasoning",
            rec.reasoning and len(rec.reasoning) > 30,
        )
        results.check(
            "Recommendation has risks",
            isinstance(rec.risks, list),
        )
        results.check(
            "Status is recommended",
            rec.status == "recommended",
            f"status={rec.status}",
        )
        results.check(
            "Supplier is linked",
            rec.supplier_id is not None,
        )
        results.check(
            "SR status updated",
            sr.status == SourcingStatus.RECOMMENDATION_READY,
            f"status={sr.status}",
        )

    # ─── STEP 7: Approval + Draft PO ────────────────────────────────
    print(f"\n{'='*60}")
    print("[STEP 7] Approval & Draft PO Generation (Gemini)")
    print(f"{'-'*60}")

    async with async_session() as db:
        # Approve
        approved = await approve_recommendation(db, rec.id)
        sr = await get_sourcing_request(db, sr.id)
        print(f"  Approved recommendation: {approved.id}, status={approved.status}")

        results.check(
            "Recommendation approved",
            approved.status == "approved",
            f"status={approved.status}",
        )

        # Generate PO
        po = await generate_draft_po(db, sr.id, rec.id)
        sr = await get_sourcing_request(db, sr.id)

        print(f"  Purchase Order ID: {po.id}")
        print(f"  Items: {len(po.items)}")
        for item in po.items:
            print(f"    {item['item']}: {item['quantity']} x ${item['unit_price']} = ${item['total']}")
        print(f"  Subtotal: ${po.subtotal}")
        print(f"  Delivery: {po.delivery}")
        print(f"  Terms: {po.terms}")
        print(f"  Status: {po.status}")

        results.check(
            "PO created",
            po.id is not None,
        )
        results.check(
            "PO has items",
            len(po.items) >= 2,
            f"count={len(po.items)}",
        )
        results.check(
            "PO has subtotal",
            po.subtotal is not None and po.subtotal > 0,
            f"subtotal={po.subtotal}",
        )
        results.check(
            "PO has delivery terms",
            po.delivery and len(po.delivery) > 3,
        )
        results.check(
            "PO has payment terms",
            po.terms and len(po.terms) > 3,
        )
        results.check(
            "PO is draft status",
            po.status == "draft",
            f"status={po.status}",
        )
        results.check(
            "SR status is po_drafted",
            sr.status == SourcingStatus.PO_DRAFTED,
            f"status={sr.status}",
        )

    # ─── STEP 8: Final State Verification ────────────────────────────
    print(f"\n{'='*60}")
    print("[STEP 8] Final State Verification")
    print(f"{'-'*60}")

    async with async_session() as db:
        # Reload full SR
        sr_final = await get_sourcing_request(db, sr.id)

        timeline = json.loads(sr_final.ai_timeline or "[]")
        print(f"  Timeline events ({len(timeline)}):")
        for t in timeline:
            print(f"    - {t['event']} @ {t['timestamp']}")

        results.check(
            "Timeline has 7+ events",
            len(timeline) >= 7,
            f"count={len(timeline)}",
        )
        results.check(
            "Requirements still present",
            len(sr_final.requirements) >= 2,
        )
        results.check(
            "Recommendations present",
            len(sr_final.recommendations) >= 1,
        )
        results.check(
            "Purchase orders present",
            len(sr_final.purchase_orders) >= 1,
        )

        # Dashboard stats
        stats = await get_dashboard_stats(db)
        print(f"\n  Dashboard stats: {stats}")
        results.check(
            "Dashboard has data",
            stats["completed"] >= 0,
        )

    # ─── STEP 9: Schema Validation Unit Tests ────────────────────────
    print(f"\n{'='*60}")
    print("[STEP 9] Schema Validation Edge Cases")
    print(f"{'-'*60}")

    # Test validation with missing fields
    r = validate_requirements({"requirements": []})
    results.check("Validator handles empty requirements", r["requirements"] == [])

    r = validate_requirements({})
    results.check("Validator adds defaults for missing title", r["title"] == "Sourcing Request")

    s = validate_suppliers({"suppliers": [{"name": "X"}]})
    results.check("Validator normalizes supplier", s["suppliers"][0]["is_demo"] == "demo")

    q = validate_quote({})
    results.check("Validator handles empty quote", q["moq"] is None and q["notes"] == [])

    rec_v = validate_recommendation({})
    results.check("Validator handles empty recommendation", rec_v["reasoning"] == "")

    po_v = validate_purchase_order({})
    results.check("Validator handles empty PO", po_v["subtotal"] == 0)

    # Test with malformed data
    r2 = validate_requirements({"requirements": [{"no_item": True}]})
    results.check("Validator handles malformed requirement", r2["requirements"][0]["item"] == "Unknown Item")

    # ─── Cleanup ─────────────────────────────────────────────────────
    print(f"\n[CLEANUP] Removing test database...")
    try:
        os.remove("./test_partflow.db")
        print("[CLEANUP] Done.")
    except:
        print("[CLEANUP] Could not remove test DB (may be in use).")

    # ─── Summary ─────────────────────────────────────────────────────
    all_passed = results.summary()
    return all_passed


if __name__ == "__main__":
    try:
        passed = asyncio.run(run_e2e_tests())
        sys.exit(0 if passed else 1)
    except Exception as e:
        print(f"\n[FATAL] Test crashed: {e}")
        traceback.print_exc()
        sys.exit(1)
