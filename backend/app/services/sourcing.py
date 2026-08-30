import json
from uuid import UUID
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from fastapi import HTTPException
from datetime import datetime, timezone

from app.models import (
    SourcingRequest,
    Requirement,
    Supplier,
    RFQ,
    SupplierResponse,
    Quote,
    Recommendation,
    PurchaseOrder,
)
from app.models.sourcing_request import SourcingStatus
from app.ai import operations as ai


def add_timeline_event(sr: SourcingRequest, event: str):
    """Append a timeline event to the sourcing request."""
    timeline = json.loads(sr.ai_timeline or "[]")
    timeline.append({
        "event": event,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    })
    sr.ai_timeline = json.dumps(timeline)


def validate_requirements(data: dict) -> dict:
    """Validate and normalize AI-extracted requirements output."""
    if not isinstance(data, dict):
        raise ValueError("AI output must be a dict")
    if "requirements" not in data:
        data["requirements"] = []
    if "title" not in data:
        data["title"] = "Sourcing Request"
    if "summary" not in data:
        data["summary"] = ""

    validated = []
    for req in data["requirements"]:
        if not isinstance(req, dict):
            continue
        validated.append({
            "item": str(req.get("item", "Unknown Item")),
            "quantity": int(req.get("quantity", 0) or 0),
            "specifications": req.get("specifications") or {},
            "constraints": req.get("constraints") or {},
        })
    data["requirements"] = validated
    return data


def validate_suppliers(data: dict) -> dict:
    """Validate and normalize AI supplier discovery output."""
    if not isinstance(data, dict):
        raise ValueError("AI output must be a dict")
    if "suppliers" not in data:
        data["suppliers"] = []

    validated = []
    for s in data["suppliers"]:
        if not isinstance(s, dict):
            continue
        validated.append({
            "name": str(s.get("name", "Unknown Supplier")),
            "location": s.get("location"),
            "capabilities": s.get("capabilities") or [],
            "certifications": s.get("certifications") or [],
            "contact": s.get("contact") or {},
            "relevance": s.get("relevance", ""),
            "is_demo": s.get("is_demo", "demo"),
        })
    data["suppliers"] = validated
    return data


def validate_quote(data: dict) -> dict:
    """Validate and normalize AI quote extraction output."""
    if not isinstance(data, dict):
        raise ValueError("AI output must be a dict")

    # Ensure required fields exist with safe defaults
    data.setdefault("unit_prices", [])
    data.setdefault("total_price", None)
    data.setdefault("moq", None)
    data.setdefault("lead_time", None)
    data.setdefault("payment_terms", None)
    data.setdefault("shipping", None)
    data.setdefault("spec_compliance", {})
    data.setdefault("notes", [])
    data.setdefault("missing_info", [])
    return data


def validate_recommendation(data: dict) -> dict:
    """Validate and normalize AI recommendation output."""
    if not isinstance(data, dict):
        raise ValueError("AI output must be a dict")

    data.setdefault("recommended_supplier_name", "")
    data.setdefault("reasoning", "")
    data.setdefault("key_factors", [])
    data.setdefault("risks", [])
    data.setdefault("alternatives", [])

    # Normalize risks
    validated_risks = []
    for r in data["risks"]:
        if isinstance(r, dict):
            validated_risks.append({
                "supplier": str(r.get("supplier", "")),
                "risk": str(r.get("risk", "")),
                "severity": str(r.get("severity", "low")),
            })
    data["risks"] = validated_risks
    return data


def validate_purchase_order(data: dict) -> dict:
    """Validate and normalize AI PO generation output."""
    if not isinstance(data, dict):
        raise ValueError("AI output must be a dict")

    data.setdefault("items", [])
    data.setdefault("subtotal", 0)
    data.setdefault("delivery", "")
    data.setdefault("terms", "")
    data.setdefault("notes", [])

    validated_items = []
    for item in data["items"]:
        if isinstance(item, dict):
            validated_items.append({
                "item": str(item.get("item", "")),
                "quantity": int(item.get("quantity", 0) or 0),
                "unit_price": float(item.get("unit_price", 0) or 0),
                "total": float(item.get("total", 0) or 0),
            })
    data["items"] = validated_items
    return data


async def create_sourcing_request(
    db: AsyncSession,
    title: str,
    description: str | None = None,
    required_date: str | None = None,
) -> SourcingRequest:
    sr = SourcingRequest(
        title=title,
        description=description,
        required_date=required_date,
        status=SourcingStatus.DRAFT,
    )
    add_timeline_event(sr, "RFQ Created")
    db.add(sr)
    await db.commit()
    await db.refresh(sr)
    return sr


async def get_sourcing_request(db: AsyncSession, sr_id: UUID) -> SourcingRequest:
    result = await db.execute(
        select(SourcingRequest)
        .options(
            selectinload(SourcingRequest.requirements),
            selectinload(SourcingRequest.suppliers),
            selectinload(SourcingRequest.recommendations).selectinload(Recommendation.supplier),
            selectinload(SourcingRequest.purchase_orders).selectinload(PurchaseOrder.supplier),
        )
        .where(SourcingRequest.id == sr_id)
    )
    sr = result.scalar_one_or_none()
    if not sr:
        raise HTTPException(status_code=404, detail="Sourcing request not found")
    return sr


async def list_sourcing_requests(db: AsyncSession) -> list[SourcingRequest]:
    result = await db.execute(
        select(SourcingRequest).order_by(SourcingRequest.created_at.desc())
    )
    return list(result.scalars().all())


async def get_dashboard_stats(db: AsyncSession) -> dict:
    result = await db.execute(select(SourcingRequest))
    requests = list(result.scalars().all())
    return {
        "active": len([r for r in requests if r.status not in (SourcingStatus.COMPLETED, SourcingStatus.DRAFT)]),
        "awaiting_responses": len([r for r in requests if r.status == SourcingStatus.RFQS_SENT]),
        "ready_for_review": len([r for r in requests if r.status in (SourcingStatus.BIDS_LEVELED, SourcingStatus.RECOMMENDATION_READY)]),
        "completed": len([r for r in requests if r.status == SourcingStatus.COMPLETED]),
    }


async def intake_sourcing_request(
    db: AsyncSession,
    title: str | None = None,
    description: str | None = None,
    text_input: str | None = None,
    required_date: str | None = None,
    file_content: str | None = None,
    filename: str | None = None,
) -> SourcingRequest:
    """Process an intake: create SR and extract requirements via AI."""
    # Determine the text to analyze
    analysis_text = ""
    if file_content:
        analysis_text = f"Document ({filename}):\n{file_content}"
    if text_input:
        analysis_text += f"\n\nUser description:\n{text_input}"
    if description:
        analysis_text += f"\n\nAdditional context:\n{description}"

    if not (file_content or text_input or description) or not (text_input or file_content or description or "").strip():
        raise HTTPException(status_code=400, detail="No content provided for analysis")
    if (text_input or file_content or description or "").strip() and len((text_input or file_content or description or "").strip()) < 10:
        raise HTTPException(status_code=400, detail="RFQ content is too short for analysis")

    # Create the sourcing request
    sr = SourcingRequest(
        title=title or "Sourcing Request",
        description=description,
        required_date=required_date,
        status=SourcingStatus.DRAFT,
    )
    add_timeline_event(sr, "RFQ Uploaded")
    db.add(sr)
    await db.flush()

    # AI: extract requirements (with validation)
    extracted = await ai.extract_requirements(analysis_text)
    extracted = validate_requirements(extracted)

    sr.title = extracted.get("title", title or "Sourcing Request")
    if not sr.description and extracted.get("summary"):
        sr.description = extracted["summary"]

    # Create requirement records
    for req_data in extracted.get("requirements", []):
        req = Requirement(
            sourcing_request_id=sr.id,
            item=req_data["item"],
            quantity=req_data.get("quantity", 0),
            specifications=req_data.get("specifications", {}),
            constraints=req_data.get("constraints", {}),
        )
        db.add(req)

    sr.status = SourcingStatus.REQUIREMENTS_EXTRACTED
    add_timeline_event(sr, "Requirements Extracted")
    await db.commit()
    await db.refresh(sr)
    return sr


async def update_requirement(
    db: AsyncSession,
    req_id: UUID,
    item: str | None = None,
    quantity: int | None = None,
    specifications: dict | None = None,
    constraints: dict | None = None,
) -> Requirement:
    result = await db.execute(select(Requirement).where(Requirement.id == req_id))
    req = result.scalar_one_or_none()
    if not req:
        raise HTTPException(status_code=404, detail="Requirement not found")
    # The router validates request ownership before calling this service.
    if item is not None:
        req.item = item
    if quantity is not None:
        req.quantity = quantity
    if specifications is not None:
        req.specifications = specifications
    if constraints is not None:
        req.constraints = constraints
    await db.commit()
    await db.refresh(req)
    return req


async def discover_suppliers_for_request(db: AsyncSession, sr_id: UUID) -> list[Supplier]:
    """Use AI to discover suppliers, then persist them."""
    sr = await get_sourcing_request(db, sr_id)
    if not sr.requirements:
        raise HTTPException(status_code=409, detail="Requirements must be extracted before supplier discovery")
    if sr.status not in (SourcingStatus.REQUIREMENTS_EXTRACTED, SourcingStatus.SUPPLIERS_FOUND):
        raise HTTPException(status_code=409, detail="Supplier discovery is not valid in the current sourcing state")
    if sr.suppliers:
        return sr.suppliers
    reqs_text = _format_requirements(sr.requirements)

    result = await ai.discover_suppliers(reqs_text)
    result = validate_suppliers(result)

    suppliers = []
    for s_data in result.get("suppliers", []):
        supplier = Supplier(
            sourcing_request_id=sr.id,
            name=s_data["name"],
            location=s_data.get("location"),
            capabilities=s_data.get("capabilities", []),
            certifications=s_data.get("certifications", []),
            contact=s_data.get("contact", {}),
            is_demo=s_data.get("is_demo", "demo"),
        )
        db.add(supplier)
        suppliers.append(supplier)

    sr.status = SourcingStatus.SUPPLIERS_FOUND
    add_timeline_event(sr, "Suppliers Found")
    await db.commit()
    for s in suppliers:
        await db.refresh(s)
    return suppliers


async def generate_rfqs_for_request(db: AsyncSession, sr_id: UUID) -> list[RFQ]:
    """Generate RFQs for all discovered suppliers."""
    sr = await get_sourcing_request(db, sr_id)
    if sr.status not in (SourcingStatus.SUPPLIERS_FOUND, SourcingStatus.RFQS_SENT):
        raise HTTPException(status_code=409, detail="Supplier discovery must complete before RFQ generation")

    # Get suppliers scoped to this sourcing request
    result = await db.execute(
        select(Supplier).where(Supplier.sourcing_request_id == sr_id)
    )
    suppliers = list(result.scalars().all())

    if not suppliers:
        raise HTTPException(status_code=400, detail="No suppliers found. Run supplier discovery first.")
    existing = await db.execute(select(RFQ).where(RFQ.sourcing_request_id == sr_id))
    existing_rfqs = list(existing.scalars().all())
    if existing_rfqs:
        return existing_rfqs

    reqs_text = _format_requirements(sr.requirements)
    rfqs = []
    for supplier in suppliers:
        rfq_data = await ai.generate_rfq(supplier.name, sr.title, reqs_text)
        rfq = RFQ(
            sourcing_request_id=sr.id,
            supplier_id=supplier.id,
            status="generated",
            subject=rfq_data.get("subject", f"RFQ — {sr.title}"),
            message_body=rfq_data.get("body", ""),
        )
        db.add(rfq)
        rfqs.append(rfq)

    sr.status = SourcingStatus.RFQS_SENT
    add_timeline_event(sr, "RFQs Generated (Simulated)")
    await db.commit()
    for r in rfqs:
        await db.refresh(r)
    return rfqs


async def get_rfqs_for_request(db: AsyncSession, sr_id: UUID) -> list[dict]:
    """Get RFQs with supplier info for display."""
    result = await db.execute(
        select(RFQ).where(RFQ.sourcing_request_id == sr_id).options(selectinload(RFQ.supplier))
    )
    rfqs = list(result.scalars().all())
    return [
        {
            "id": str(rfq.id),
            "supplier_name": rfq.supplier.name,
            "supplier_id": str(rfq.supplier_id),
            "status": rfq.status,
            "subject": rfq.subject,
            "message_body": rfq.message_body,
        }
        for rfq in rfqs
    ]


async def ingest_supplier_response(
    db: AsyncSession,
    rfq_id: UUID,
    response_text: str,
    document_name: str | None = None,
) -> SupplierResponse:
    """Ingest a supplier response and extract quote data."""
    result = await db.execute(
        select(RFQ).where(RFQ.id == rfq_id).options(
            selectinload(RFQ.sourcing_request).selectinload(SourcingRequest.requirements)
        )
    )
    rfq = result.scalar_one_or_none()
    if not rfq:
        raise HTTPException(status_code=404, detail="RFQ not found")
    existing_response = await db.execute(select(SupplierResponse).where(SupplierResponse.rfq_id == rfq_id))
    if existing_response.scalars().first():
        raise HTTPException(status_code=409, detail="A response has already been submitted for this RFQ")

    sr = rfq.sourcing_request
    reqs_text = _format_requirements(sr.requirements)

    # Extract quote data via AI (with validation)
    quote_data = await ai.extract_quote(reqs_text, response_text)
    quote_data = validate_quote(quote_data)

    # Create response record
    sr_response = SupplierResponse(
        rfq_id=rfq_id,
        raw_document=response_text,
        raw_document_name=document_name,
        status="extracted",
        extracted_data=quote_data,
    )
    db.add(sr_response)
    await db.flush()

    # Create quote record
    quote = Quote(
        supplier_response_id=sr_response.id,
        unit_price=quote_data.get("unit_prices", [{}])[0].get("price") if quote_data.get("unit_prices") else None,
        total_price=quote_data.get("total_price"),
        moq=quote_data.get("moq"),
        lead_time=quote_data.get("lead_time"),
        payment_terms=quote_data.get("payment_terms"),
        shipping=quote_data.get("shipping"),
        spec_compliance=quote_data.get("spec_compliance", {}),
        notes=quote_data.get("notes", []),
    )
    db.add(quote)

    # Check if all RFQs have responses
    rfq_result = await db.execute(
        select(RFQ).where(RFQ.sourcing_request_id == sr.id)
    )
    all_rfqs = list(rfq_result.scalars().all())
    all_responded = True
    for rfq in all_rfqs:
        resp_result = await db.execute(
            select(SupplierResponse).where(SupplierResponse.rfq_id == rfq.id)
        )
        if not resp_result.scalars().first():
            all_responded = False
            break

    if all_responded:
        sr.status = SourcingStatus.RESPONSES_RECEIVED
        add_timeline_event(sr, "Responses Received")
        add_timeline_event(sr, "Quotes Normalized")

    await db.commit()
    await db.refresh(sr_response)
    return sr_response


async def get_quotes_for_request(db: AsyncSession, sr_id: UUID) -> list[dict]:
    """Get all quotes with supplier info for bid leveling."""
    result = await db.execute(
        select(RFQ).where(RFQ.sourcing_request_id == sr_id).options(selectinload(RFQ.supplier))
    )
    rfqs = list(result.scalars().all())

    quotes = []
    for rfq in rfqs:
        resp_result = await db.execute(
            select(SupplierResponse).where(SupplierResponse.rfq_id == rfq.id)
        )
        for resp in resp_result.scalars().all():
            quote_result = await db.execute(
                select(Quote).where(Quote.supplier_response_id == resp.id)
            )
            quote = quote_result.scalar_one_or_none()
            if quote:
                quotes.append({
                    "supplier_id": str(rfq.supplier_id),
                    "supplier_name": rfq.supplier.name,
                    "supplier_location": rfq.supplier.location,
                    "is_demo": rfq.supplier.is_demo,
                    "unit_price": float(quote.unit_price) if quote.unit_price else None,
                    "total_price": float(quote.total_price) if quote.total_price else None,
                    "moq": quote.moq,
                    "lead_time": quote.lead_time,
                    "payment_terms": quote.payment_terms,
                    "shipping": quote.shipping,
                    "spec_compliance": quote.spec_compliance or {},
                    "notes": quote.notes or [],
                })
    return quotes


async def compute_bid_leveling(db: AsyncSession, sr_id: UUID) -> dict:
    """Compute the bid leveling matrix."""
    quotes = await get_quotes_for_request(db, sr_id)
    if not quotes:
        raise HTTPException(status_code=400, detail="No quotes available for bid leveling")

    # Find best price
    prices = [q["unit_price"] for q in quotes if q["unit_price"] is not None]
    min_price = min(prices) if prices else None

    sr = await get_sourcing_request(db, sr_id)
    sr.status = SourcingStatus.BIDS_LEVELED
    add_timeline_event(sr, "Bids Leveled")
    await db.commit()

    rows = []
    for q in quotes:
        rows.append({
            "supplier_id": q["supplier_id"],
            "supplier_name": q["supplier_name"],
            "supplier_location": q.get("supplier_location"),
            "is_demo": q.get("is_demo", "built"),
            "unit_price": q["unit_price"],
            "total_price": q["total_price"],
            "moq": q["moq"],
            "lead_time": q["lead_time"],
            "payment_terms": q["payment_terms"],
            "shipping": q["shipping"],
            "spec_compliance": q["spec_compliance"],
            "notes": q.get("notes", []),
            "best_price": q["unit_price"] == min_price if q["unit_price"] and min_price else False,
        })

    return {
        "sourcing_request_id": str(sr_id),
        "rows": rows,
        "column_names": ["unit_price", "total_price", "moq", "lead_time", "payment_terms", "shipping", "spec_compliance"],
    }


async def generate_recommendation(db: AsyncSession, sr_id: UUID) -> Recommendation:
    """Generate an AI recommendation."""
    sr = await get_sourcing_request(db, sr_id)
    if sr.status not in (SourcingStatus.RESPONSES_RECEIVED, SourcingStatus.QUOTES_NORMALIZED, SourcingStatus.BIDS_LEVELED, SourcingStatus.RECOMMENDATION_READY):
        raise HTTPException(status_code=409, detail="Quotes must be available before recommendation")
    reqs_text = _format_requirements(sr.requirements)
    quotes = await get_quotes_for_request(db, sr_id)
    quotes_text = json.dumps(quotes, indent=2, default=str)

    existing_recommendation = await db.execute(
        select(Recommendation).where(Recommendation.sourcing_request_id == sr_id)
    )
    prior_recommendation = existing_recommendation.scalars().first()
    if prior_recommendation:
        return prior_recommendation

    rec_data = await ai.generate_recommendation(sr.title, reqs_text, quotes_text)
    rec_data = validate_recommendation(rec_data)

    # Find the supplier scoped to this sourcing request
    supplier_name = rec_data.get("recommended_supplier_name", "")
    if not quotes:
        raise HTTPException(status_code=400, detail="No quotes available for recommendation")
    result = await db.execute(
        select(Supplier).where(
            Supplier.name == supplier_name,
            Supplier.sourcing_request_id == sr_id,
        )
    )
    supplier = result.scalar_one_or_none()
    if not supplier:
        # Fall back to first supplier for this sourcing request
        result = await db.execute(
            select(Supplier).where(Supplier.sourcing_request_id == sr_id).limit(1)
        )
        supplier = result.scalar_one_or_none()

    recommendation = Recommendation(
        sourcing_request_id=sr.id,
        supplier_id=supplier.id if supplier else None,
        reasoning=rec_data.get("reasoning", ""),
        risks=rec_data.get("risks", []),
        status="recommended",
    )
    db.add(recommendation)

    sr.status = SourcingStatus.RECOMMENDATION_READY
    add_timeline_event(sr, "Recommendation Ready")
    await db.commit()
    await db.refresh(recommendation)
    return recommendation


async def approve_recommendation(db: AsyncSession, recommendation_id: UUID) -> Recommendation:
    """Approve a recommendation."""
    result = await db.execute(
        select(Recommendation)
        .where(Recommendation.id == recommendation_id)
        .options(
            selectinload(Recommendation.sourcing_request),
            selectinload(Recommendation.supplier),
        )
    )
    rec = result.scalar_one_or_none()
    if not rec:
        raise HTTPException(status_code=404, detail="Recommendation not found")
    if rec.status == "approved":
        return rec
    if rec.status != "recommended":
        raise HTTPException(status_code=409, detail="Recommendation is not in an approvable state")

    rec.status = "approved"
    sr = rec.sourcing_request
    sr.status = SourcingStatus.APPROVED
    add_timeline_event(sr, "Supplier Approved")

    await db.commit()
    return rec


async def generate_draft_po(db: AsyncSession, sr_id: UUID, recommendation_id: UUID) -> PurchaseOrder:
    """Generate a draft purchase order from an approved recommendation."""
    sr = await get_sourcing_request(db, sr_id)
    reqs_text = _format_requirements(sr.requirements)

    # Get the recommendation and its supplier
    result = await db.execute(
        select(Recommendation)
        .where(
            Recommendation.id == recommendation_id,
            Recommendation.sourcing_request_id == sr_id,
        )
        .options(selectinload(Recommendation.supplier))
    )
    rec = result.scalar_one_or_none()
    if not rec or not rec.supplier:
        raise HTTPException(status_code=404, detail="Recommendation not found for this sourcing request")
    if rec.status != "approved":
        raise HTTPException(status_code=409, detail="Recommendation must be approved before drafting a purchase order")
    # Get the quote for this supplier
    quotes = await get_quotes_for_request(db, sr_id)
    supplier_quote = next((q for q in quotes if q["supplier_name"] == rec.supplier.name), None)
    quote_text = json.dumps(supplier_quote, indent=2, default=str) if supplier_quote else "{}"

    po_data = await ai.generate_purchase_order(rec.supplier.name, reqs_text, quote_text)
    po_data = validate_purchase_order(po_data)

    existing_po = await db.execute(select(PurchaseOrder).where(PurchaseOrder.sourcing_request_id == sr.id, PurchaseOrder.supplier_id == rec.supplier_id))
    prior_po = existing_po.scalar_one_or_none()
    if prior_po:
        return prior_po

    po = PurchaseOrder(
        sourcing_request_id=sr.id,
        supplier_id=rec.supplier_id,
        items=po_data.get("items", []),
        subtotal=po_data.get("subtotal"),
        delivery=po_data.get("delivery"),
        terms=po_data.get("terms"),
        status="draft",
    )
    db.add(po)

    sr.status = SourcingStatus.PO_DRAFTED
    add_timeline_event(sr, "PO Drafted")
    await db.commit()
    await db.refresh(po)
    return po


async def complete_sourcing(db: AsyncSession, sr_id: UUID) -> SourcingRequest:
    """Mark a sourcing request as completed."""
    sr = await get_sourcing_request(db, sr_id)
    sr.status = SourcingStatus.COMPLETED
    add_timeline_event(sr, "Sourcing Completed")
    await db.commit()
    return sr


def _format_requirements(requirements) -> str:
    """Format requirements for AI consumption."""
    if not requirements:
        return "No requirements specified."
    lines = []
    for r in requirements:
        specs = json.dumps(r.specifications or {}, indent=2)
        constraints = json.dumps(r.constraints or {}, indent=2)
        lines.append(f"- {r.item}: Qty {r.quantity}\n  Specs: {specs}\n  Constraints: {constraints}")
    return "\n".join(lines)
