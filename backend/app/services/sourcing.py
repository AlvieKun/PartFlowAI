import json
import re
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from uuid import UUID
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from fastapi import HTTPException

from app.models import (
    SourcingRequest,
    Requirement,
    Supplier,
    RFQ,
    SupplierResponse,
    Quote,
    QuoteLineItem,
    TechnicalException,
    Award,
    AuditEvent,
    Attachment,
    Recommendation,
    PurchaseOrder,
)
from app.models.sourcing_request import SourcingStatus
from app.ai import operations as ai
from app.services import bid_engine
from app.services.bid_engine import (
    match_line_item,
    check_technical_compliance,
    normalize_cost,
    rfq_outreach_status,
    overdue_days,
    quote_expiry_days,
    rank_suppliers,
    price_break_analysis,
    INCOTERM_FACTORS,
    DEMO_FX_RATES,
)


def add_timeline_event(sr: SourcingRequest, event: str):
    """Append a timeline event to the sourcing request."""
    timeline = json.loads(sr.ai_timeline or "[]")
    timeline.append({
        "event": event,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    })
    sr.ai_timeline = json.dumps(timeline)


async def add_audit_event(
    db: AsyncSession,
    sr_id: UUID,
    event_type: str,
    description: str,
    actor: str = "buyer",
    payload: dict | None = None,
):
    db.add(AuditEvent(
        sourcing_request_id=sr_id,
        event_type=event_type,
        description=description,
        actor=actor,
        payload=payload or {},
    ))


# ---------------------------------------------------------------------------
# AI output validation (defensive normalization before persistence)
# ---------------------------------------------------------------------------

def validate_requirements(data: dict) -> dict:
    if not isinstance(data, dict):
        raise ValueError("AI output must be a dict")
    data.setdefault("requirements", [])
    data.setdefault("title", "Sourcing Request")
    data.setdefault("summary", "")
    validated = []
    for req in data["requirements"]:
        if not isinstance(req, dict):
            continue
        validated.append({
            "item": str(req.get("item", "Unknown Item")),
            "part_number": req.get("part_number"),
            "revision": req.get("revision"),
            "quantity": int(req.get("quantity", 0) or 0),
            "material": req.get("material"),
            "process": req.get("process"),
            "required_date": req.get("required_date"),
            "drawing_reference": req.get("drawing_reference"),
            "specifications": req.get("specifications") or {},
            "constraints": req.get("constraints") or {},
            "extraction_confidence": req.get("extraction_confidence") or "medium",
        })
    data["requirements"] = validated
    for key in ("rfq_number", "requester", "buyer", "project", "currency", "incoterms", "payment_terms", "quote_validity_days", "notes"):
        data.setdefault(key, None)
    if isinstance(data.get("quote_validity_days"), str):
        try:
            data["quote_validity_days"] = int(data["quote_validity_days"])
        except ValueError:
            data["quote_validity_days"] = None
    return data


def validate_suppliers(data: dict) -> dict:
    if not isinstance(data, dict):
        raise ValueError("AI output must be a dict")
    data.setdefault("suppliers", [])
    validated = []
    for s in data["suppliers"]:
        if not isinstance(s, dict):
            continue
        validated.append({
            "name": str(s.get("name", "Unknown Supplier")),
            "location": s.get("location"),
            "capabilities": s.get("capabilities") or [],
            "certifications": s.get("certifications") or [],
            "materials": s.get("materials") or [],
            "contact_person": s.get("contact_person"),
            "contact_email": s.get("contact_email"),
            "moq": s.get("moq"),
            "typical_lead_time": s.get("typical_lead_time"),
            "contact": s.get("contact") or {},
            "relevance": s.get("relevance", ""),
            "is_demo": s.get("is_demo", "demo"),
        })
    data["suppliers"] = validated
    return data


def validate_quote(data: dict) -> dict:
    if not isinstance(data, dict):
        raise ValueError("AI output must be a dict")
    data.setdefault("line_items", [])
    for key in ("quote_number", "quote_date", "valid_until", "currency", "incoterms",
                "payment_terms", "nre", "tooling", "setup_fee", "freight", "moq", "mpq",
                "lead_time", "ncnr"):
        data.setdefault(key, None)
    data.setdefault("notes", [])
    data.setdefault("missing_info", [])
    if not isinstance(data["line_items"], list):
        data["line_items"] = []
    return data


def validate_recommendation(data: dict) -> dict:
    if not isinstance(data, dict):
        raise ValueError("AI output must be a dict")
    data.setdefault("recommended_supplier_name", "")
    data.setdefault("reasoning", "")
    data.setdefault("key_factors", [])
    data.setdefault("risks", [])
    data.setdefault("alternatives", [])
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


# ---------------------------------------------------------------------------
# Sourcing request CRUD / intake
# ---------------------------------------------------------------------------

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
            selectinload(SourcingRequest.attachments),
            selectinload(SourcingRequest.exceptions),
            selectinload(SourcingRequest.awards),
            selectinload(SourcingRequest.audit_events),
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


def _parse_lead_days(value: str | None) -> int | None:
    if not value:
        return None
    m = re.search(r"(\d+)", str(value))
    return int(m.group(1)) if m else None


async def get_dashboard_stats(db: AsyncSession) -> dict:
    result = await db.execute(select(SourcingRequest))
    requests = list(result.scalars().all())
    now = datetime.now(timezone.utc)
    alerts: list[dict] = []

    for r in requests:
        rfq_result = await db.execute(
            select(RFQ).where(RFQ.sourcing_request_id == r.id).options(selectinload(RFQ.supplier))
        )
        for rfq in rfq_result.scalars().all():
            status = rfq_outreach_status(rfq, now)
            if status == "overdue":
                alerts.append({
                    "type": "overdue_supplier",
                    "severity": "high",
                    "sourcing_request_id": str(r.id),
                    "sourcing_request_title": r.title,
                    "supplier_name": rfq.supplier.name if rfq.supplier else "Unknown",
                    "message": f"{rfq.supplier.name if rfq.supplier else 'Supplier'} response overdue by {overdue_days(rfq, now)} days",
                })
    alerts.sort(key=lambda a: 0 if a["severity"] == "high" else 1)
    return {
        "active": len([r for r in requests if r.status not in (SourcingStatus.COMPLETED, SourcingStatus.DRAFT)]),
        "awaiting_responses": len([r for r in requests if r.status == SourcingStatus.RFQS_SENT]),
        "ready_for_review": len([r for r in requests if r.status in (SourcingStatus.BIDS_LEVELED, SourcingStatus.RECOMMENDATION_READY)]),
        "completed": len([r for r in requests if r.status == SourcingStatus.COMPLETED]),
        "alerts": alerts[:20],
    }


def _match_attachments_to_requirements(requirements: list[Requirement], filenames: list[str]) -> list[dict]:
    """Deterministic drawing/package matching by filename tokens."""
    matches = []
    for filename in filenames:
        base = filename.rsplit(".", 1)[0].lower()
        best: dict = {"filename": filename, "requirement_id": None, "status": "unmatched", "confidence": 0, "reason": "No part number or drawing reference found in filename"}
        for req in requirements:
            pn = (req.part_number or "").lower()
            dwg = (req.drawing_reference or "").lower()
            if pn and pn in base:
                conf = 95
                best = {"filename": filename, "requirement_id": str(req.id), "status": "matched", "confidence": conf, "reason": f"Filename contains part number {req.part_number}"}
                break
            if dwg and dwg in base:
                conf = 90
                if conf > best["confidence"]:
                    best = {"filename": filename, "requirement_id": str(req.id), "status": "matched", "confidence": conf, "reason": f"Filename contains drawing reference {req.drawing_reference}"}
            else:
                pn_tokens = set(re.split(r"[-_\s]+", pn)) - {""} if pn else set()
                base_tokens = set(re.split(r"[-_\s]+", base))
                overlap = pn_tokens & base_tokens
                if pn_tokens and overlap and len(overlap) >= 1:
                    conf = min(70, 40 + 15 * len(overlap))
                    if conf > best["confidence"]:
                        best = {"filename": filename, "requirement_id": str(req.id), "status": "possible", "confidence": conf, "reason": f"Partial token match on {req.part_number} — review"}
        matches.append(best)
    return matches


async def intake_sourcing_request(
    db: AsyncSession,
    title: str | None = None,
    description: str | None = None,
    text_input: str | None = None,
    required_date: str | None = None,
    file_content: str | None = None,
    filename: str | None = None,
    extra_filenames: list[str] | None = None,
) -> SourcingRequest:
    """Process an intake: create SR, extract BOM lines + commercial envelope, match drawings."""
    analysis_text = ""
    if file_content:
        analysis_text = f"Document ({filename}):\n{file_content}"
    if text_input:
        analysis_text += f"\n\nUser description:\n{text_input}"
    if description:
        analysis_text += f"\n\nAdditional context:\n{description}"

    combined = (text_input or file_content or description or "")
    if not combined.strip():
        raise HTTPException(status_code=400, detail="No content provided for analysis")
    if len(combined.strip()) < 10:
        raise HTTPException(status_code=400, detail="RFQ content is too short for analysis")

    sr = SourcingRequest(
        title=title or "Sourcing Request",
        description=description,
        required_date=required_date,
        status=SourcingStatus.DRAFT,
    )
    add_timeline_event(sr, "BOM Uploaded" if file_content else "RFQ Uploaded")
    db.add(sr)
    await db.flush()

    extracted = await ai.extract_requirements(analysis_text)
    extracted = validate_requirements(extracted)

    sr.title = extracted.get("title", title or "Sourcing Request")
    if not sr.description and extracted.get("summary"):
        sr.description = extracted["summary"]
    # Commercial envelope — only persist what the AI actually found
    sr.rfq_number = extracted.get("rfq_number")
    sr.requester = extracted.get("requester")
    sr.buyer = extracted.get("buyer")
    sr.project = extracted.get("project")
    if extracted.get("currency"):
        sr.currency = str(extracted["currency"])[:10]
    sr.incoterms = extracted.get("incoterms")
    sr.payment_terms = extracted.get("payment_terms")
    sr.quote_validity_days = extracted.get("quote_validity_days")
    sr.notes = extracted.get("notes")

    requirements: list[Requirement] = []
    for idx, req_data in enumerate(extracted.get("requirements", [])):
        req = Requirement(
            sourcing_request_id=sr.id,
            item=req_data["item"],
            quantity=req_data.get("quantity", 0),
            specifications=req_data.get("specifications", {}),
            constraints=req_data.get("constraints", {}),
            part_number=req_data.get("part_number"),
            revision=req_data.get("revision"),
            material=req_data.get("material") or (req_data.get("specifications") or {}).get("material"),
            process=req_data.get("process"),
            required_date=req_data.get("required_date"),
            drawing_reference=req_data.get("drawing_reference"),
            line_number=idx + 1,
            extraction_confidence=req_data.get("extraction_confidence", "medium"),
            provenance="ai_extracted",
        )
        db.add(req)
        requirements.append(req)

    # Drawing/package matching for uploaded filenames
    all_filenames = ([filename] if filename else []) + (extra_filenames or [])
    for match in _match_attachments_to_requirements(requirements, [f for f in all_filenames if f]):
        db.add(Attachment(
            sourcing_request_id=sr.id,
            requirement_id=UUID(match["requirement_id"]) if match["requirement_id"] else None,
            filename=match["filename"],
            file_type="drawing" if match["filename"].lower().endswith(".pdf") else "bom",
            match_status=match["status"],
            match_confidence=match["confidence"],
            match_reason=match["reason"],
        ))

    sr.status = SourcingStatus.REQUIREMENTS_EXTRACTED
    add_timeline_event(sr, "Requirements Extracted")
    await add_audit_event(db, sr.id, "bom_uploaded", f"BOM/RFQ ingested; {len(requirements)} line items extracted")
    await db.commit()
    await db.refresh(sr)
    return sr


async def update_requirement(
    db: AsyncSession,
    sr_id: UUID,
    req_id: UUID,
    item: str | None = None,
    quantity: int | None = None,
    specifications: dict | None = None,
    constraints: dict | None = None,
    part_number: str | None = None,
    revision: str | None = None,
    material: str | None = None,
    process: str | None = None,
    required_date: str | None = None,
    drawing_reference: str | None = None,
) -> Requirement:
    result = await db.execute(
        select(Requirement).where(Requirement.id == req_id, Requirement.sourcing_request_id == sr_id)
    )
    req = result.scalar_one_or_none()
    if not req:
        raise HTTPException(status_code=404, detail="Requirement not found for this sourcing request")
    if item is not None:
        req.item = item
    if quantity is not None:
        req.quantity = quantity
    if specifications is not None:
        req.specifications = specifications
    if constraints is not None:
        req.constraints = constraints
    if part_number is not None:
        req.part_number = part_number
    if revision is not None:
        req.revision = revision
    if material is not None:
        req.material = material
    if process is not None:
        req.process = process
    if required_date is not None:
        req.required_date = required_date
    if drawing_reference is not None:
        req.drawing_reference = drawing_reference
    req.provenance = "user_confirmed"
    await add_audit_event(db, sr_id, "requirement_edited", f"Requirement {req.part_number or req.item} confirmed/edited by buyer")
    await db.commit()
    await db.refresh(req)
    return req


# ---------------------------------------------------------------------------
# Suppliers
# ---------------------------------------------------------------------------

async def discover_suppliers_for_request(db: AsyncSession, sr_id: UUID) -> list[Supplier]:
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
            materials=s_data.get("materials", []),
            contact_person=s_data.get("contact_person"),
            contact_email=s_data.get("contact_email"),
            moq=s_data.get("moq"),
            typical_lead_time=s_data.get("typical_lead_time"),
            contact=s_data.get("contact", {}),
            relevance=s_data.get("relevance", ""),
            is_demo=s_data.get("is_demo", "demo"),
            selected=True,
        )
        db.add(supplier)
        suppliers.append(supplier)

    sr.status = SourcingStatus.SUPPLIERS_FOUND
    add_timeline_event(sr, "Suppliers Found")
    await add_audit_event(db, sr.id, "suppliers_added", f"{len(suppliers)} candidate suppliers suggested (AI/demo — not verified)")
    await db.commit()
    for s in suppliers:
        await db.refresh(s)
    return suppliers


async def update_supplier(
    db: AsyncSession,
    sr_id: UUID,
    supplier_id: UUID,
    approved: bool | None = None,
    selected: bool | None = None,
    buyer_notes: str | None = None,
    contact_person: str | None = None,
    contact_email: str | None = None,
    moq: int | None = None,
    typical_lead_time: str | None = None,
) -> Supplier:
    result = await db.execute(
        select(Supplier).where(Supplier.id == supplier_id, Supplier.sourcing_request_id == sr_id)
    )
    supplier = result.scalar_one_or_none()
    if not supplier:
        raise HTTPException(status_code=404, detail="Supplier not found for this sourcing request")
    if approved is not None:
        supplier.approved = approved
    if selected is not None:
        supplier.selected = selected
        await add_audit_event(db, sr_id, "supplier_selected" if selected else "supplier_removed", f"{supplier.name} {'selected for' if selected else 'removed from'} RFQ round")
    if buyer_notes is not None:
        supplier.buyer_notes = buyer_notes
    if contact_person is not None:
        supplier.contact_person = contact_person
    if contact_email is not None:
        supplier.contact_email = contact_email
    if moq is not None:
        supplier.moq = moq
    if typical_lead_time is not None:
        supplier.typical_lead_time = typical_lead_time
    await db.commit()
    await db.refresh(supplier)
    return supplier


# ---------------------------------------------------------------------------
# RFQ generation + outreach
# ---------------------------------------------------------------------------

async def generate_rfqs_for_request(db: AsyncSession, sr_id: UUID) -> list[RFQ]:
    sr = await get_sourcing_request(db, sr_id)
    if sr.status not in (SourcingStatus.SUPPLIERS_FOUND, SourcingStatus.RFQS_SENT):
        raise HTTPException(status_code=409, detail="Supplier discovery must complete before RFQ generation")

    # Explicit query: sr.suppliers may be a stale collection after the
    # discovery commit, and this also lets unselected suppliers be excluded.
    supplier_result = await db.execute(
        select(Supplier).where(Supplier.sourcing_request_id == sr_id, Supplier.selected == True)  # noqa: E712
    )
    suppliers = list(supplier_result.scalars().all())
    if not suppliers:
        raise HTTPException(status_code=400, detail="No selected suppliers. Select suppliers for this RFQ first.")
    existing = await db.execute(select(RFQ).where(RFQ.sourcing_request_id == sr_id))
    existing_rfqs = list(existing.scalars().all())
    if existing_rfqs:
        return existing_rfqs

    reqs_text = _format_requirements(sr.requirements)
    commercial_terms = (
        f"Currency: {sr.currency}. "
        + (f"Incoterms: {sr.incoterms}. " if sr.incoterms else "")
        + (f"Payment: {sr.payment_terms}. " if sr.payment_terms else "")
        + (f"Quote validity: {sr.quote_validity_days} days. " if sr.quote_validity_days else "")
        + (f"Required delivery: {sr.required_date}." if sr.required_date else "")
    )
    validity_days = sr.quote_validity_days or 14
    due = datetime.now(timezone.utc) + timedelta(days=validity_days)

    rfqs = []
    for supplier in suppliers:
        rfq_data = await ai.generate_rfq(supplier.name, sr.title, reqs_text, commercial_terms)
        rfq = RFQ(
            sourcing_request_id=sr.id,
            supplier_id=supplier.id,
            status="sent",  # simulated dispatch — no real email is transmitted
            subject=rfq_data.get("subject", f"RFQ — {sr.title}"),
            message_body=rfq_data.get("body", ""),
            sent_at=datetime.now(timezone.utc),
            response_due_date=due,
            last_communication_at=datetime.now(timezone.utc),
            response_channel="email_simulated",
            tracking_token=f"rfq-{sr.id.hex[:12]}-{supplier.id.hex[:8]}",
        )
        db.add(rfq)
        rfqs.append(rfq)

    sr.status = SourcingStatus.RFQS_SENT
    add_timeline_event(sr, "RFQs Generated (Simulated)")
    await add_audit_event(db, sr.id, "rfq_sent", f"RFQs dispatched (simulated) to {len(rfqs)} suppliers; responses due {due.date().isoformat()}")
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
            "response_due_date": rfq.response_due_date.isoformat() if rfq.response_due_date else None,
            "follow_up_count": rfq.follow_up_count,
        }
        for rfq in rfqs
    ]


async def get_outreach_tracker(db: AsyncSession, sr_id: UUID) -> dict:
    sr = await get_sourcing_request(db, sr_id)
    result = await db.execute(
        select(RFQ).where(RFQ.sourcing_request_id == sr_id).options(
            selectinload(RFQ.supplier),
            selectinload(RFQ.responses).selectinload(SupplierResponse.quote).selectinload(Quote.line_items),
        )
    )
    rfqs = list(result.scalars().all())
    now = datetime.now(timezone.utc)
    email_mode = "demo" if rfqs else "not_configured"
    inbox = f"rfq-{(sr.rfq_number or str(sr.id)[:8]).lower()}@emmet.example"
    rows = []
    summary: dict[str, int] = {}
    for rfq in rfqs:
        status = rfq_outreach_status(rfq, now)
        quote = rfq.responses[0].quote if rfq.responses and rfq.responses[0].quote else None
        quoted = missing = 0
        exceptions_open = 0
        if quote:
            for li in quote.line_items:
                if li.unit_price is not None and li.match_status != "unmatched":
                    quoted += 1
                else:
                    missing += 1
            exceptions_open = sum(1 for li in quote.line_items for e in li.exceptions if e.status == "awaiting_review")
        summary[status] = summary.get(status, 0) + 1
        rows.append({
            "rfq_id": str(rfq.id),
            "supplier_id": str(rfq.supplier_id),
            "supplier_name": rfq.supplier.name,
            "supplier_location": rfq.supplier.location,
            "supplier_approved": rfq.supplier.approved,
            "is_demo": rfq.supplier.is_demo,
            "status": status,
            "sent_at": rfq.sent_at,
            "response_due_date": rfq.response_due_date,
            "days_overdue": overdue_days(rfq, now),
            "follow_up_count": rfq.follow_up_count,
            "quoted_lines": quoted,
            "missing_lines": missing,
            "exceptions_open": exceptions_open,
            "last_communication_at": rfq.last_communication_at,
            "response_channel": rfq.response_channel,
            "contact_email": rfq.supplier.contact_email,
            "inbox_address": inbox,
        })
    return {
        "sourcing_request_id": str(sr_id),
        "rfq_number": sr.rfq_number,
        "inbox_address": inbox,
        "email_mode": email_mode,
        "rows": rows,
        "summary": summary,
    }


async def draft_follow_up_for_rfq(db: AsyncSession, sr_id: UUID, rfq_id: UUID) -> dict:
    result = await db.execute(
        select(RFQ).where(RFQ.id == rfq_id, RFQ.sourcing_request_id == sr_id).options(selectinload(RFQ.supplier))
    )
    rfq = result.scalar_one_or_none()
    if not rfq:
        raise HTTPException(status_code=404, detail="RFQ not found for this sourcing request")
    days = overdue_days(rfq)
    draft = await ai.draft_follow_up(rfq.supplier.name, rfq.subject or "RFQ", days)
    rfq.follow_up_count += 1
    rfq.last_communication_at = datetime.now(timezone.utc)
    await add_audit_event(db, sr_id, "follow_up_sent", f"Follow-up drafted for {rfq.supplier.name} ({days} days overdue)")
    await db.commit()
    return {
        "rfq_id": str(rfq.id),
        "supplier_name": rfq.supplier.name,
        "subject": draft.get("subject", ""),
        "body": draft.get("body", ""),
        "days_overdue": days,
    }


# ---------------------------------------------------------------------------
# Quote ingestion
# ---------------------------------------------------------------------------

def _best_match(requirements: list[Requirement], line: dict) -> tuple:
    """Try matching a parsed quote line against BOM requirements."""
    candidates = [
        line.get("supplier_part_name") or "",
        line.get("display_name") or "",
    ]
    raw_text = line.get("raw_text") or ""
    best = (None, "unmatched", 0, "none")
    for req in requirements:
        for candidate in candidates:
            if not candidate:
                continue
            m = match_line_item(req, candidate, line.get("drawing_reference"))
            if m.status != "unmatched" and m.confidence > best[2]:
                best = (req, m.status, m.confidence, m.method)
        # substring part-number match on the whole line text
        pn = (req.part_number or "").upper()
        if pn and len(pn) >= 4 and pn in raw_text.upper():
            if best[2] < 92:
                best = (req, "matched", 92, "part_number")
    return best


async def ingest_supplier_response(
    db: AsyncSession,
    rfq_id: UUID,
    response_text: str,
    document_name: str | None = None,
    ingestion_mode: str = "manual",
) -> SupplierResponse:
    """Ingest a supplier response: extract commercial envelope + line items,
    match lines to the BOM, run technical checks, open exceptions."""
    result = await db.execute(
        select(RFQ).where(RFQ.id == rfq_id).options(
            selectinload(RFQ.sourcing_request).selectinload(SourcingRequest.requirements),
            selectinload(RFQ.responses),
        )
    )
    rfq = result.scalar_one_or_none()
    if not rfq:
        raise HTTPException(status_code=404, detail="RFQ not found")
    existing_resp = await db.execute(select(SupplierResponse).where(SupplierResponse.rfq_id == rfq_id))
    if existing_resp.scalars().first():
        raise HTTPException(status_code=409, detail="A response has already been submitted for this RFQ")

    sr = rfq.sourcing_request
    reqs_text = _format_requirements(sr.requirements)

    quote_data = await ai.extract_quote(reqs_text, response_text)
    quote_data = validate_quote(quote_data)

    def _dt(value):
        if isinstance(value, datetime):
            return value
        if isinstance(value, str):
            try:
                return datetime.fromisoformat(value.replace("Z", "+00:00"))
            except ValueError:
                return None
        return None

    header_currency = (quote_data.get("currency") or sr.currency or "USD")[:10]

    def _json_safe(value):
        if isinstance(value, datetime):
            return value.isoformat()
        if isinstance(value, dict):
            return {k: _json_safe(v) for k, v in value.items()}
        if isinstance(value, list):
            return [_json_safe(v) for v in value]
        return value

    sr_response = SupplierResponse(
        rfq_id=rfq_id,
        raw_document=response_text,
        raw_document_name=document_name,
        status="extracted",
        extracted_data=_json_safe({"header": {k: v for k, v in quote_data.items() if k != "line_items"},
                                   "line_count": len(quote_data.get("line_items", []))}),
    )
    db.add(sr_response)
    await db.flush()

    parsed_lines = quote_data.get("line_items", [])
    # Backwards-compatible fallback: unstructured responses with prices but no lines
    if not parsed_lines:
        prices = re.findall(r"\$\s*([\d,]+\.?\d*)", response_text)
        if prices:
            parsed_lines = [{
                "supplier_part_name": "Quoted items (unstructured response)",
                "quantity": None,
                "unit_price": float(prices[0].replace(",", "")),
                "lead_time": None,
                "moq": None,
                "price_breaks": [],
                "quoted_specs": {},
                "extraction_confidence": "low",
                "source_snippet": None,
                "supplier_note": None,
            }]

    def _f(value):
        try:
            return Decimal(str(value)) if value is not None else None
        except (TypeError, ValueError, ArithmeticError):
            return None

    quote = Quote(
        supplier_response_id=sr_response.id,
        quote_number=quote_data.get("quote_number"),
        quote_date=_dt(quote_data.get("quote_date")),
        valid_until=_dt(quote_data.get("valid_until")),
        currency=header_currency,
        incoterms=quote_data.get("incoterms"),
        payment_terms=quote_data.get("payment_terms"),
        nre=_f(quote_data.get("nre")),
        tooling=_f(quote_data.get("tooling")),
        setup_fee=_f(quote_data.get("setup_fee")),
        freight=_f(quote_data.get("freight")),
        moq=quote_data.get("moq"),
        mpq=quote_data.get("mpq"),
        lead_time=quote_data.get("lead_time"),
        ncnr=quote_data.get("ncnr"),
        ingestion_mode=ingestion_mode,
        notes=quote_data.get("notes", []),
        spec_compliance={},
    )
    db.add(quote)
    await db.flush()

    requirements = sr.requirements
    line_items: list[QuoteLineItem] = []
    spec_compliance: dict[str, str] = {}
    matched_req_ids: set = set()

    for line in parsed_lines:
        req, match_status, confidence, method = _best_match(requirements, line)
        quoted_specs = line.get("quoted_specs") or {}
        technical_status = None
        deviations: list = []
        if req is not None:
            check = check_technical_compliance(req, quoted_specs, line.get("supplier_note") or "")
            technical_status = check.status
            deviations = check.deviations
            spec_compliance[req.item] = technical_status
            matched_req_ids.add(req.id)
        li = QuoteLineItem(
            quote_id=quote.id,
            requirement_id=req.id if req else None,
            supplier_part_name=line.get("supplier_part_name") or line.get("display_name"),
            match_status=match_status,
            match_confidence=confidence if confidence else None,
            match_method=method if method != "none" else None,
            quantity=line.get("quantity"),
            unit_price=_f(line.get("unit_price")),
            currency=(line.get("currency") or header_currency)[:10],
            lead_time=line.get("lead_time"),
            moq=line.get("moq"),
            extraction_confidence=line.get("extraction_confidence") or "medium",
            needs_review=(line.get("extraction_confidence") in ("low", None)) or match_status == "possible" or technical_status in ("fail", "warning"),
            confirmed=False,
            source_snippet=line.get("source_snippet"),
            technical_status=technical_status,
            deviations=deviations,
            price_breaks=line.get("price_breaks") or [],
        )
        db.add(li)
        line_items.append(li)

    for req in requirements:
        if req.id not in matched_req_ids:
            spec_compliance[req.item] = "not_specified"

    # Auto-open technical exceptions for deviations
    exception_count = 0
    for li in line_items:
        for dev in li.deviations or []:
            if dev.get("status") == "fail" or li.technical_status == "fail":
                severity = "fail"
            else:
                severity = "warning"
            exception_count += 1
            db.add(TechnicalException(
                sourcing_request_id=sr.id,
                quote_line_item_id=li.id,
                requirement_id=li.requirement_id,
                exception_number=f"EX-{100 + exception_count}",
                field=dev.get("field"),
                required_value=str(dev.get("required", "")),
                quoted_value=str(dev.get("quoted", "")) if dev.get("quoted") is not None else "Not provided",
                supplier_note=(li.source_snippet or "") if not dev.get("note") else dev.get("note"),
                severity=severity,
                status="awaiting_review",
            ))

    # Header-level legacy fields for backwards compatibility
    priced = [li for li in line_items if li.unit_price is not None]
    if priced:
        quote.unit_price = priced[0].unit_price
        total = sum(float(li.unit_price) * (li.quantity or 0) for li in priced if li.quantity)
        quote.total_price = Decimal(str(round(total, 2))) if total else None
    if not quote.lead_time:
        first_lead = next((li.lead_time for li in line_items if li.lead_time), None)
        quote.lead_time = first_lead or quote_data.get("lead_time")
    quote.spec_compliance = spec_compliance

    rfq.status = "responded"
    rfq.last_communication_at = datetime.now(timezone.utc)
    rfq.response_channel = rfq.response_channel or ingestion_mode

    all_rfq_result = await db.execute(select(RFQ).where(RFQ.sourcing_request_id == sr.id))
    all_rfqs = list(all_rfq_result.scalars().all())
    responded_ids = set()
    resp_result = await db.execute(select(SupplierResponse).where(SupplierResponse.rfq_id.in_([r.id for r in all_rfqs])))
    for resp in resp_result.scalars().all():
        responded_ids.add(resp.rfq_id)
    if all(r.id in responded_ids for r in all_rfqs):
        sr.status = SourcingStatus.RESPONSES_RECEIVED
        add_timeline_event(sr, "Responses Received")

    sup_result = await db.execute(select(Supplier).where(Supplier.id == rfq.supplier_id))
    supplier_obj = sup_result.scalar_one_or_none()
    supplier_name_for_log = supplier_obj.name if supplier_obj else "supplier"
    add_timeline_event(sr, f"Quote Ingested — {supplier_name_for_log}")
    await add_audit_event(
        db, sr.id, "quote_received",
        f"Quote from {supplier_name_for_log}: {len(priced)}/{len(parsed_lines)} lines priced, {exception_count} exception(s) opened",
        payload={"document": document_name},
    )
    await db.commit()
    await db.refresh(sr_response)
    return sr_response


async def confirm_quote_line(
    db: AsyncSession,
    sr_id: UUID,
    line_id: UUID,
    requirement_id: UUID | None = None,
    unit_price: float | None = None,
    quantity: int | None = None,
    match_status: str | None = None,
) -> QuoteLineItem:
    """Buyer confirms/corrects an extracted line: AI extracted → buyer confirmed."""
    result = await db.execute(
        select(QuoteLineItem).where(QuoteLineItem.id == line_id).options(
            selectinload(QuoteLineItem.quote).selectinload(Quote.supplier_response).selectinload(SupplierResponse.rfq),
            selectinload(QuoteLineItem.exceptions),
        )
    )
    li = result.scalar_one_or_none()
    if not li or li.quote.supplier_response.rfq.sourcing_request_id != sr_id:
        raise HTTPException(status_code=404, detail="Quote line not found for this sourcing request")
    if requirement_id is not None:
        owned = await db.execute(
            select(Requirement).where(Requirement.id == requirement_id, Requirement.sourcing_request_id == sr_id)
        )
        if not owned.scalar_one_or_none():
            raise HTTPException(status_code=404, detail="Requirement not found for this sourcing request")
        li.requirement_id = requirement_id
        li.match_status = "matched"
        li.match_method = "manual"
        li.match_confidence = 100
    elif match_status is not None:
        li.match_status = match_status
    if unit_price is not None:
        li.unit_price = Decimal(str(unit_price))
    if quantity is not None:
        li.quantity = quantity
    li.confirmed = True
    li.needs_review = False
    await add_audit_event(db, sr_id, "field_corrected", f"Quote line '{li.supplier_part_name}' confirmed by buyer")
    await db.commit()
    await db.refresh(li)
    return li


async def decide_exception(
    db: AsyncSession,
    sr_id: UUID,
    exception_id: UUID,
    decision: str,
    reviewer: str | None = None,
    comment: str | None = None,
) -> TechnicalException:
    if decision not in ("approved", "rejected", "clarification_requested"):
        raise HTTPException(status_code=400, detail="Decision must be approved, rejected, or clarification_requested")
    result = await db.execute(
        select(TechnicalException).where(
            TechnicalException.id == exception_id,
            TechnicalException.sourcing_request_id == sr_id,
        )
    )
    exc = result.scalar_one_or_none()
    if not exc:
        raise HTTPException(status_code=404, detail="Exception not found for this sourcing request")
    exc.status = decision
    exc.reviewer = reviewer or "buyer"
    exc.decision_comment = comment
    exc.decided_at = datetime.now(timezone.utc)
    await add_audit_event(db, sr_id, f"exception_{decision}", f"Exception {exc.exception_number} ({exc.field}): {decision}")
    await db.commit()
    await db.refresh(exc)
    return exc


# ---------------------------------------------------------------------------
# Quotes + bid leveling
# ---------------------------------------------------------------------------

async def get_quotes_for_request(db: AsyncSession, sr_id: UUID) -> list[dict]:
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
                lines_result = await db.execute(
                    select(QuoteLineItem).where(QuoteLineItem.quote_id == quote.id)
                )
                lines = list(lines_result.scalars().all())
                quotes.append({
                    "supplier_id": str(rfq.supplier_id),
                    "supplier_name": rfq.supplier.name,
                    "supplier_location": rfq.supplier.location,
                    "is_demo": rfq.supplier.is_demo,
                    "quote_id": str(quote.id),
                    "unit_price": float(quote.unit_price) if quote.unit_price else None,
                    "total_price": float(quote.total_price) if quote.total_price else None,
                    "moq": quote.moq,
                    "lead_time": quote.lead_time,
                    "payment_terms": quote.payment_terms,
                    "shipping": quote.shipping,
                    "currency": quote.currency,
                    "incoterms": quote.incoterms,
                    "valid_until": quote.valid_until.isoformat() if quote.valid_until else None,
                    "quote_number": quote.quote_number,
                    "nre": float(quote.nre) if quote.nre else None,
                    "tooling": float(quote.tooling) if quote.tooling else None,
                    "setup_fee": float(quote.setup_fee) if quote.setup_fee else None,
                    "freight": float(quote.freight) if quote.freight else None,
                    "spec_compliance": quote.spec_compliance or {},
                    "notes": quote.notes or [],
                    "lines": [
                        {
                            "id": str(li.id),
                            "supplier_part_name": li.supplier_part_name,
                            "requirement_id": str(li.requirement_id) if li.requirement_id else None,
                            "match_status": li.match_status,
                            "match_confidence": li.match_confidence,
                            "quantity": li.quantity,
                            "unit_price": float(li.unit_price) if li.unit_price else None,
                            "currency": li.currency,
                            "lead_time": li.lead_time,
                            "moq": li.moq,
                            "extraction_confidence": li.extraction_confidence,
                            "needs_review": li.needs_review,
                            "confirmed": li.confirmed,
                            "source_snippet": li.source_snippet,
                            "technical_status": li.technical_status,
                            "deviations": li.deviations or [],
                            "price_breaks": li.price_breaks or [],
                        }
                        for li in lines
                    ],
                })
    return quotes


def _technical_score_for(lines: list[QuoteLineItem]) -> int:
    score = 100
    for li in lines:
        if li.technical_status == "fail":
            score -= 35
        elif li.technical_status == "warning":
            score -= 15
        elif li.technical_status == "insufficient_info":
            score -= 10
    return max(0, score)


async def compute_bid_leveling(db: AsyncSession, sr_id: UUID, weights: dict | None = None) -> dict:
    sr = await get_sourcing_request(db, sr_id)
    quotes = await get_quotes_for_request(db, sr_id)
    if not quotes:
        raise HTTPException(status_code=400, detail="No quotes available for bid leveling")

    base_currency = (sr.currency or "USD").upper()
    now = datetime.now(timezone.utc)
    lines_by_quote: dict[str, list[QuoteLineItem]] = {}
    for q in quotes:
        result = await db.execute(
            select(QuoteLineItem).where(QuoteLineItem.quote_id == UUID(q["quote_id"]))
        )
        lines_by_quote[q["quote_id"]] = list(result.scalars().all())

    rows = []
    for q in quotes:
        lines = lines_by_quote[q["quote_id"]]
        quote_obj = await db.execute(select(Quote).where(Quote.id == UUID(q["quote_id"])))
        quote_rec = quote_obj.scalar_one()

        supplier_result = await db.execute(select(Supplier).where(Supplier.id == UUID(q["supplier_id"])))
        supplier = supplier_result.scalar_one()

        total_units = 0
        lines_base = 0.0
        priced_lines = 0
        missing_lines = 0
        applied_breaks = []
        warnings: list[str] = []
        bom_lines = len(sr.requirements)
        matched_priced_reqs = {li.requirement_id for li in lines if li.requirement_id and li.unit_price is not None}
        missing_lines = bom_lines - len(matched_priced_reqs)

        for li in lines:
            if li.unit_price is None:
                continue
            priced_lines += 1
            req = next((r for r in sr.requirements if r.id == li.requirement_id), None)
            qty = (req.quantity if req else None) or li.quantity or 0
            total_units += qty
            nc = normalize_cost(li, base_currency, qty, quote_rec)
            if nc.line_total_base is not None:
                lines_base += nc.line_total_base
            if nc.applied_price_break:
                applied_breaks.append(nc.applied_price_break)
            warnings.extend(nc.warnings)

        fx_rate = DEMO_FX_RATES.get((quote_rec.currency or base_currency).upper(), 1.0)
        fees = sum(float(quote_rec.attr or 0) for attr in () ) if False else (
            (float(quote_rec.nre or 0) + float(quote_rec.tooling or 0) + float(quote_rec.setup_fee or 0)) / fx_rate
        )
        freight = float(quote_rec.freight or 0) / fx_rate
        incoterms = (quote_rec.incoterms or "").upper().strip()

        has_coverage = priced_lines > 0 and missing_lines == 0
        if freight:
            normalized_total = lines_base + fees + freight
            is_estimate = False
        else:
            factor = INCOTERM_FACTORS.get(incoterms, 1.0)
            normalized_total = (lines_base + fees) * factor
            is_estimate = factor != 1.0 or not has_coverage
            if factor != 1.0:
                warnings.append(f"Freight not quoted — landed cost estimated via {incoterms or 'default'} incoterm factor")
        if not has_coverage:
            warnings.append(f"Incomplete quote: {missing_lines} BOM line(s) not priced — normalized cost is not directly comparable")

        normalized_unit = normalized_total / total_units if total_units else None

        exceptions_open = 0
        for li in lines:
            for dev in li.deviations or []:
                if li.technical_status in ("fail", "warning"):
                    exceptions_open += 1
        exc_result = await db.execute(
            select(TechnicalException).where(
                TechnicalException.sourcing_request_id == sr_id,
                TechnicalException.status == "awaiting_review",
                TechnicalException.quote_line_item_id.in_([li.id for li in lines]) if lines else select(None).where(False),
            )
        )
        exceptions_open = len(list(exc_result.scalars().all()))

        expiry = quote_expiry_days(quote_rec.valid_until, now)
        lead_candidates = [_parse_lead_days(quote_rec.lead_time)] + [_parse_lead_days(li.lead_time) for li in lines]
        lead_days = next((d for d in lead_candidates if d), None)

        missing_fields = []
        for attr, label in (("payment_terms", "payment terms"), ("incoterms", "incoterms"), ("valid_until", "quote validity"), ("freight", "freight")):
            if getattr(quote_rec, attr, None) in (None, ""):
                missing_fields.append(label)

        risk_score = 100
        risk_score -= 12 * len(missing_fields)
        risk_score -= 15 if not has_coverage else 0
        risk_score -= 10 if (expiry is not None and expiry < 0) else (5 if expiry is not None and expiry <= 7 else 0)
        risk_score -= 5 if quote_rec.ncnr else 0
        risk_score += 5 if supplier.approved else 0
        risk_score = max(0, min(100, risk_score))

        rows.append({
            "supplier_id": q["supplier_id"],
            "supplier_name": q["supplier_name"],
            "supplier_location": q.get("supplier_location"),
            "is_demo": q.get("is_demo", "built"),
            "currency": quote_rec.currency,
            "fx_rate": fx_rate,
            "fx_is_demo": (quote_rec.currency or base_currency).upper() != base_currency,
            "unit_price": q["unit_price"],
            "total_price": q["total_price"],
            "normalized_unit_cost": round(normalized_unit, 4) if normalized_unit is not None else None,
            "normalized_total_cost": round(normalized_total, 2) if total_units else None,
            "normalized_cost_is_estimate": is_estimate,
            "nre": float(quote_rec.nre) if quote_rec.nre else None,
            "tooling": float(quote_rec.tooling) if quote_rec.tooling else None,
            "setup_fee": float(quote_rec.setup_fee) if quote_rec.setup_fee else None,
            "freight": float(quote_rec.freight) if quote_rec.freight else None,
            "moq": quote_rec.moq,
            "lead_time": quote_rec.lead_time,
            "lead_time_days": lead_days,
            "incoterms": quote_rec.incoterms,
            "payment_terms": quote_rec.payment_terms,
            "quote_validity_days": expiry,
            "quote_expired": expiry is not None and expiry < 0,
            "technical_status": _aggregate_technical(lines),
            "exceptions_open": exceptions_open,
            "lines_quoted": priced_lines,
            "lines_missing": max(0, missing_lines),
            "completeness": {
                "lines_total": bom_lines,
                "lines_quoted": priced_lines,
                "lines_missing": max(0, missing_lines),
                "complete": has_coverage,
            },
            "missing_fields": missing_fields,
            "best_price": False,
            "best_normalized": False,
            "best_lead_time": False,
            "applied_price_breaks": applied_breaks,
            "warnings": sorted(set(warnings)),
            "supplier_approved": supplier.approved,
            "risk_score": risk_score,
            "technical_score": _technical_score_for(lines),
            "composite_score": None,
            "rank": None,
        })

    prices = [r["unit_price"] for r in rows if r["unit_price"] is not None]
    min_price = min(prices) if prices else None
    leads = [r["lead_time_days"] for r in rows if r["lead_time_days"] is not None]
    min_lead = min(leads) if leads else None
    normalized = [r["normalized_unit_cost"] for r in rows if r["normalized_unit_cost"] is not None]
    min_normalized = min(normalized) if normalized else None
    for r in rows:
        if r["unit_price"] is not None and r["unit_price"] == min_price:
            r["best_price"] = True
        if r["lead_time_days"] is not None and r["lead_time_days"] == min_lead:
            r["best_lead_time"] = True
        if r["normalized_unit_cost"] is not None and r["normalized_unit_cost"] == min_normalized:
            r["best_normalized"] = True

    ranked = rank_suppliers(
        [
            {
                "supplier_id": r["supplier_id"],
                "supplier_name": r["supplier_name"],
                "normalized_cost": r["normalized_unit_cost"],
                "lead_time_days": r["lead_time_days"],
                "technical_score": r["technical_score"],
                "risk_score": r["risk_score"],
            }
            for r in rows
        ],
        weights,
    )
    rank_by_supplier = {s["supplier_id"]: (s["rank"], s["composite_score"]) for s in ranked}
    for r in rows:
        r["rank"], r["composite_score"] = rank_by_supplier.get(r["supplier_id"], (None, None))

    if sr.status in (SourcingStatus.RESPONSES_RECEIVED, SourcingStatus.RFQS_SENT, SourcingStatus.QUOTES_NORMALIZED):
        sr.status = SourcingStatus.BIDS_LEVELED
        add_timeline_event(sr, "Bids Leveled")
        await db.commit()

    return {
        "sourcing_request_id": str(sr_id),
        "base_currency": base_currency,
        "fx_rates_are_demo": True,
        "rows": rows,
        "column_names": [
            "normalized_unit_cost", "unit_price", "currency", "fx_rate", "nre", "tooling", "setup_fee", "freight",
            "moq", "lead_time", "incoterms", "payment_terms", "quote_validity_days", "technical_status",
        ],
    }


def _aggregate_technical(lines: list[QuoteLineItem]) -> str | None:
    statuses = [li.technical_status for li in lines if li.technical_status]
    if not statuses:
        return None
    if "fail" in statuses:
        return "fail"
    if "warning" in statuses:
        return "warning"
    if all(s == "pass" for s in statuses):
        return "pass"
    return "insufficient_info"


async def get_price_break_analysis(db: AsyncSession, sr_id: UUID, supplier_id: UUID, requirement_id: UUID | None = None) -> list[dict]:
    sr = await get_sourcing_request(db, sr_id)
    result = await db.execute(
        select(QuoteLineItem).where(QuoteLineItem.requirement_id.isnot(None)).options(
            selectinload(QuoteLineItem.quote).selectinload(Quote.supplier_response).selectinload(SupplierResponse.rfq)
        )
    )
    lines = [
        li for li in result.scalars().all()
        if li.quote.supplier_response.rfq.sourcing_request_id == sr_id
    ]
    supplier_name = None
    sup_result = await db.execute(select(Supplier).where(Supplier.id == supplier_id))
    supplier = sup_result.scalar_one_or_none()
    supplier_name = supplier.name if supplier else None

    analyses = []
    for li in lines:
        if supplier_name and li.quote.supplier_response.rfq.supplier_id != supplier_id:
            continue
        if requirement_id and li.requirement_id != requirement_id:
            continue
        if not li.price_breaks:
            continue
        req = next((r for r in sr.requirements if r.id == li.requirement_id), None)
        analyses.append({
            "supplier_id": str(li.quote.supplier_response.rfq.supplier_id),
            "supplier_name": supplier_name,
            "requirement_id": str(li.requirement_id) if li.requirement_id else None,
            "part_number": req.part_number if req else None,
            **price_break_analysis(li, req.quantity if req else (li.quantity or 0)),
        })
    return analyses


# ---------------------------------------------------------------------------
# Recommendation / approval / PO
# ---------------------------------------------------------------------------

def _build_deterministic_reasoning(ranked: list[dict], rows_by_supplier: dict) -> str:
    if not ranked:
        return "No quotes available to rank."
    top = ranked[0]
    row = rows_by_supplier.get(top["supplier_id"], {})
    parts = [f"{top['supplier_name']} ranks first with composite score {top['composite_score']}."]
    if row.get("normalized_unit_cost") is not None:
        parts.append(f"Normalized unit cost {row['normalized_unit_cost']:.4f} {row.get('currency', '')} ({'estimate' if row.get('normalized_cost_is_estimate') else 'complete landed basis'}).")
    if row.get("lead_time_days") is not None:
        parts.append(f"Lead time {row['lead_time_days']} days.")
    if row.get("exceptions_open"):
        parts.append(f"{row['exceptions_open']} technical exception(s) remain open — review before award.")
    else:
        parts.append("No unresolved technical exceptions on priced lines.")
    if row.get("lines_missing"):
        parts.append(f"Warning: {row['lines_missing']} BOM line(s) are not priced by this supplier.")
    return " ".join(parts)


async def generate_recommendation(db: AsyncSession, sr_id: UUID, weights: dict | None = None) -> Recommendation:
    sr = await get_sourcing_request(db, sr_id)
    if sr.status not in (SourcingStatus.RESPONSES_RECEIVED, SourcingStatus.QUOTES_NORMALIZED, SourcingStatus.BIDS_LEVELED, SourcingStatus.RECOMMENDATION_READY):
        raise HTTPException(status_code=409, detail="Quotes must be available before recommendation")

    existing_recommendation = await db.execute(
        select(Recommendation).where(Recommendation.sourcing_request_id == sr_id)
    )
    prior_recommendation = existing_recommendation.scalars().first()
    if prior_recommendation:
        return prior_recommendation

    matrix = await compute_bid_leveling(db, sr_id, weights)
    rows = matrix["rows"]
    if not rows:
        raise HTTPException(status_code=400, detail="No quotes available for recommendation")
    rows_by_supplier = {r["supplier_id"]: r for r in rows}
    ranked = sorted(
        [r for r in rows if r.get("composite_score") is not None],
        key=lambda r: r["composite_score"],
        reverse=True,
    )
    if not ranked:
        ranked = rows  # all scores None — fall back to row order
    top = ranked[0]

    supplier_result = await db.execute(
        select(Supplier).where(Supplier.id == UUID(top["supplier_id"]), Supplier.sourcing_request_id == sr_id)
    )
    supplier = supplier_result.scalar_one_or_none()
    if not supplier:
        raise HTTPException(status_code=400, detail="Recommended supplier not found for this sourcing request")

    # AI explains the deterministic ranking; code owns the numbers.
    from app.ai.factory import get_ai_service
    provider = get_ai_service()
    ranking_payload = json.dumps([
        {k: v for k, v in r.items() if k in (
            "supplier_name", "normalized_unit_cost", "lead_time_days", "technical_score",
            "risk_score", "composite_score", "rank", "lines_quoted", "lines_missing",
            "exceptions_open", "quote_expired", "missing_fields", "best_normalized",
        )}
        for r in sorted(rows, key=lambda x: (x.get("rank") or 99))
    ], indent=2, default=str)

    reasoning = _build_deterministic_reasoning(ranked, rows_by_supplier)
    risks = []
    for r in rows:
        if r.get("exceptions_open"):
            risks.append({"supplier": r["supplier_name"], "risk": f"{r['exceptions_open']} unresolved technical exception(s)", "severity": "high" if r["technical_status"] == "fail" else "medium"})
        if r.get("lines_missing"):
            risks.append({"supplier": r["supplier_name"], "risk": f"{r['lines_missing']} BOM line(s) not quoted", "severity": "medium"})
        if r.get("quote_expired"):
            risks.append({"supplier": r["supplier_name"], "risk": "Quote has expired", "severity": "high"})
        elif r.get("quote_validity_days") is not None and 0 <= r["quote_validity_days"] <= 7:
            risks.append({"supplier": r["supplier_name"], "risk": f"Quote expires in {r['quote_validity_days']} days", "severity": "low"})
        if r.get("missing_fields"):
            risks.append({"supplier": r["supplier_name"], "risk": f"Missing commercial fields: {', '.join(r['missing_fields'])}", "severity": "low"})

    if type(provider).__name__ == "GeminiAIService":
        try:
            reqs_text = _format_requirements(sr.requirements)
            rec_data = await ai.generate_recommendation(sr.title, reqs_text, ranking_payload)
            rec_data = validate_recommendation(rec_data)
            if rec_data.get("reasoning"):
                reasoning = rec_data["reasoning"]
            if rec_data.get("risks"):
                risks = rec_data["risks"]
        except (RuntimeError, ValueError):
            pass  # keep deterministic reasoning when AI is unavailable

    recommendation = Recommendation(
        sourcing_request_id=sr.id,
        supplier_id=supplier.id,
        reasoning=reasoning,
        risks=risks,
        status="recommended",
    )
    db.add(recommendation)

    sr.status = SourcingStatus.RECOMMENDATION_READY
    add_timeline_event(sr, "Recommendation Ready")
    await add_audit_event(db, sr.id, "recommendation_generated", f"Recommendation generated: {supplier.name} (deterministic ranking + AI explanation)")
    await db.commit()
    await db.refresh(recommendation)
    return recommendation


async def approve_recommendation(
    db: AsyncSession,
    sr_id: UUID,
    recommendation_id: UUID,
    rationale: str | None = None,
    approver: str | None = None,
) -> Recommendation:
    """Approve a recommendation and record the authoritative Award.

    Returns the approved Recommendation; the Award is retrievable via
    get_latest_award for response composition.
    """
    result = await db.execute(
        select(Recommendation)
        .where(Recommendation.id == recommendation_id, Recommendation.sourcing_request_id == sr_id)
        .options(selectinload(Recommendation.supplier))
    )
    rec = result.scalar_one_or_none()
    if not rec:
        raise HTTPException(status_code=404, detail="Recommendation not found for this sourcing request")
    if rec.status == "approved":
        return rec
    if rec.status != "recommended":
        raise HTTPException(status_code=409, detail="Recommendation is not in an approvable state")

    sr = await get_sourcing_request(db, sr_id)

    # Build awarded lines from the supplier's confirmed quote lines
    lines_result = await db.execute(
        select(QuoteLineItem)
        .join(Quote, QuoteLineItem.quote_id == Quote.id)
        .join(SupplierResponse, Quote.supplier_response_id == SupplierResponse.id)
        .join(RFQ, SupplierResponse.rfq_id == RFQ.id)
        .where(RFQ.sourcing_request_id == sr_id, RFQ.supplier_id == rec.supplier_id)
        .options(selectinload(QuoteLineItem.requirement), selectinload(QuoteLineItem.exceptions))
    )
    awarded_lines = []
    total_units = 0
    total_cost = 0.0
    open_exceptions = []
    all_priced_lines = []
    for li in lines_result.scalars().all():
        if li.unit_price is None:
            continue
        req = li.requirement if li.requirement_id else None
        qty = (req.quantity if req else None) or li.quantity or 0
        line_total = float(li.unit_price) * qty
        all_priced_lines.append({
            "li": li, "req": req, "qty": qty, "line_total": line_total,
        })
        if li.requirement_id is None:
            continue
        awarded_lines.append({
            "requirement_id": str(li.requirement_id),
            "part_number": req.part_number if req else None,
            "item": req.item if req else li.supplier_part_name,
            "quantity": qty,
            "unit_price": float(li.unit_price),
            "currency": li.currency,
            "line_total": round(line_total, 2),
            "confirmed": li.confirmed,
            "needs_review": li.needs_review,
        })
        total_units += qty
        total_cost += line_total
        for exc in li.exceptions:
            if exc.status == "awaiting_review":
                open_exceptions.append({
                    "exception_number": exc.exception_number,
                    "field": exc.field,
                    "required": exc.required_value,
                    "quoted": exc.quoted_value,
                })

    # Aggregate fallback: when no quoted line could be matched to the BOM
    # (e.g. unstructured pasted responses), award the supplier's priced lines
    # as a blanket line so the decision and PO remain traceable but honestly
    # flagged as unallocated.
    if not awarded_lines and all_priced_lines:
        for entry in all_priced_lines:
            li = entry["li"]
            awarded_lines.append({
                "requirement_id": None,
                "part_number": None,
                "item": li.supplier_part_name or "As quoted (not matched to BOM lines)",
                "quantity": entry["qty"],
                "unit_price": float(li.unit_price),
                "currency": li.currency,
                "line_total": round(entry["line_total"], 2),
                "confirmed": li.confirmed,
                "needs_review": True,
            })
            total_cost += entry["line_total"]
            for exc in li.exceptions:
                if exc.status == "awaiting_review":
                    open_exceptions.append({
                        "exception_number": exc.exception_number,
                        "field": exc.field,
                        "required": exc.required_value,
                        "quoted": exc.quoted_value,
                    })

    quote_result = await db.execute(
        select(Quote)
        .join(SupplierResponse, Quote.supplier_response_id == SupplierResponse.id)
        .join(RFQ, SupplierResponse.rfq_id == RFQ.id)
        .where(RFQ.sourcing_request_id == sr_id, RFQ.supplier_id == rec.supplier_id)
    )
    quote_rec = quote_result.scalar_one_or_none()
    currency = (quote_rec.currency if quote_rec and quote_rec.currency else sr.currency or "USD")

    award = Award(
        sourcing_request_id=sr.id,
        recommendation_id=rec.id,
        supplier_id=rec.supplier_id,
        awarded_lines=awarded_lines,
        normalized_total_cost=Decimal(str(round(total_cost, 2))) if total_cost else None,
        currency=currency,
        rationale=rationale or rec.reasoning,
        approver=approver or "buyer",
        approved_at=datetime.now(timezone.utc),
        exceptions_snapshot=open_exceptions,
    )
    db.add(award)

    rec.status = "approved"
    sr.status = SourcingStatus.APPROVED
    add_timeline_event(sr, "Supplier Approved")
    await add_audit_event(
        db, sr.id, "award_approved",
        f"Award approved: {rec.supplier.name}; {len(awarded_lines)} lines; {currency} {total_cost:,.2f}",
        actor=approver or "buyer",
        payload={"open_exceptions": len(open_exceptions)},
    )
    await db.commit()
    await db.refresh(rec)
    return rec


async def get_latest_award(db: AsyncSession, recommendation_id: UUID) -> Award | None:
    result = await db.execute(
        select(Award).where(Award.recommendation_id == recommendation_id).order_by(Award.approved_at.desc())
    )
    return result.scalars().first()


async def generate_draft_po(db: AsyncSession, sr_id: UUID, recommendation_id: UUID) -> PurchaseOrder:
    """Generate a draft purchase order deterministically from the approved award."""
    sr = await get_sourcing_request(db, sr_id)

    result = await db.execute(
        select(Recommendation)
        .where(Recommendation.id == recommendation_id, Recommendation.sourcing_request_id == sr_id)
        .options(selectinload(Recommendation.supplier))
    )
    rec = result.scalar_one_or_none()
    if not rec or not rec.supplier:
        raise HTTPException(status_code=404, detail="Recommendation not found for this sourcing request")
    if rec.status != "approved":
        raise HTTPException(status_code=409, detail="Recommendation must be approved before drafting a purchase order")

    existing_po = await db.execute(
        select(PurchaseOrder).where(PurchaseOrder.sourcing_request_id == sr.id, PurchaseOrder.supplier_id == rec.supplier_id)
    )
    prior_po = existing_po.scalar_one_or_none()
    if prior_po:
        return prior_po

    award_result = await db.execute(select(Award).where(Award.recommendation_id == rec.id).order_by(Award.approved_at.desc()))
    award = award_result.scalars().first()
    if not award or not award.awarded_lines:
        raise HTTPException(status_code=409, detail="No approved award found — approve the recommendation first")

    items = []
    subtotal = 0.0
    lead_times = set()
    for line in award.awarded_lines:
        total = round(float(line.get("unit_price", 0)) * int(line.get("quantity", 0)), 2)
        items.append({
            "item": line.get("item", ""),
            "part_number": line.get("part_number"),
            "quantity": int(line.get("quantity", 0)),
            "unit_price": float(line.get("unit_price", 0)),
            "total": total,
        })
        subtotal += total
    if quote_lead := await _supplier_lead_time(db, sr_id, rec.supplier_id):
        lead_times.add(quote_lead)

    terms_parts = [p for p in (sr.payment_terms, sr.incoterms) if p]
    po = PurchaseOrder(
        sourcing_request_id=sr.id,
        supplier_id=rec.supplier_id,
        items=items,
        subtotal=Decimal(str(round(subtotal, 2))),
        delivery=f"Lead time per awarded quote: {', '.join(sorted(lead_times))}" if lead_times else "Per awarded quote",
        terms="; ".join(terms_parts) if terms_parts else "Per awarded commercial terms",
        status="draft",
    )
    db.add(po)
    sr.status = SourcingStatus.PO_DRAFTED
    add_timeline_event(sr, "PO Drafted")
    await add_audit_event(db, sr.id, "po_generated", f"Draft PO generated for {rec.supplier.name}: {len(items)} lines, subtotal {subtotal:,.2f} {award.currency or ''}")
    await db.commit()
    await db.refresh(po)
    return po


async def _supplier_lead_time(db: AsyncSession, sr_id: UUID, supplier_id: UUID) -> str | None:
    result = await db.execute(
        select(Quote)
        .join(SupplierResponse, Quote.supplier_response_id == SupplierResponse.id)
        .join(RFQ, SupplierResponse.rfq_id == RFQ.id)
        .where(RFQ.sourcing_request_id == sr_id, RFQ.supplier_id == supplier_id)
    )
    quote = result.scalars().first()
    return quote.lead_time if quote else None


async def export_po_csv(db: AsyncSession, sr_id: UUID, po_id: UUID) -> str:
    """Export a draft PO as CSV for downstream ERP consumption."""
    result = await db.execute(
        select(PurchaseOrder).where(PurchaseOrder.id == po_id, PurchaseOrder.sourcing_request_id == sr_id).options(selectinload(PurchaseOrder.supplier))
    )
    po = result.scalar_one_or_none()
    if not po:
        raise HTTPException(status_code=404, detail="Purchase order not found for this sourcing request")
    sr = await get_sourcing_request(db, sr_id)
    rows = ["po_number,supplier,part_number,item,quantity,unit_price,currency,total,delivery,terms"]
    po_number = f"PO-{str(po.id)[:8].upper()}"
    for item in po.items or []:
        rows.append(",".join([
            po_number,
            (po.supplier.name if po.supplier else "").replace(",", " "),
            str(item.get("part_number") or ""),
            str(item.get("item", "")).replace(",", " "),
            str(item.get("quantity", "")),
            str(item.get("unit_price", "")),
            sr.currency or "USD",
            str(item.get("total", "")),
            str(po.delivery or "").replace(",", " "),
            str(po.terms or "").replace(",", " "),
        ]))
    return "\n".join(rows)


async def complete_sourcing(db: AsyncSession, sr_id: UUID) -> SourcingRequest:
    sr = await get_sourcing_request(db, sr_id)
    sr.status = SourcingStatus.COMPLETED
    add_timeline_event(sr, "Sourcing Completed")
    await db.commit()
    return sr


def _format_requirements(requirements) -> str:
    if not requirements:
        return "No requirements specified."
    lines = []
    for r in requirements:
        specs = json.dumps(r.specifications or {}, indent=2)
        constraints = json.dumps(r.constraints or {}, indent=2)
        pn = f" [{r.part_number} rev {r.revision}]" if r.part_number else ""
        dwg = f" (drawing {r.drawing_reference})" if r.drawing_reference else ""
        lines.append(f"- {r.item}{pn}{dwg}: Qty {r.quantity}\n  Specs: {specs}\n  Constraints: {constraints}")
    return "\n".join(lines)
