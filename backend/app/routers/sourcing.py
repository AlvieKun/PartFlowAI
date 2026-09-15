from uuid import UUID
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, UploadFile, File, Form, HTTPException, Response
from fastapi.responses import PlainTextResponse
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Optional, List
from sqlalchemy import select

from app.database import get_db
from app.schemas.sourcing_request import (
    SourcingRequestResponse,
    SourcingRequestDetail,
    SourcingRequestUpdate,
)
from app.schemas.requirement import RequirementUpdate, RequirementResponse
from app.schemas.purchase_order import PurchaseOrderResponse
from app.schemas.rfq import (
    RFQResponse,
    RFQOutreachRow,
    OutreachTracker,
    FollowUpDraft,
    AwardCreate,
    ExceptionDecision,
)
from app.schemas.quote import (
    BidLevelingMatrix,
    RecommendationWeights,
    QuoteLineItemResponse,
    LineItemConfirm,
)
from pydantic import BaseModel
from app.services import sourcing

from app.models import SourcingRequest, RFQ, Recommendation

router = APIRouter(prefix="/api/sourcing", tags=["sourcing"])


class DashboardResponse(BaseModel):
    active: int
    awaiting_responses: int
    ready_for_review: int
    completed: int
    alerts: list[dict] = []


class ActionResponse(BaseModel):
    id: UUID
    status: str
    reasoning: Optional[str] = None
    risks: Optional[list] = None


# ---------------------------------------------------------------------------
# Dashboard / listing / intake
# ---------------------------------------------------------------------------

@router.get("/dashboard", response_model=DashboardResponse)
async def get_dashboard(db: AsyncSession = Depends(get_db)):
    stats = await sourcing.get_dashboard_stats(db)
    return stats


@router.get("/", response_model=list[SourcingRequestResponse])
async def list_requests(db: AsyncSession = Depends(get_db)):
    requests = await sourcing.list_sourcing_requests(db)
    return [SourcingRequestResponse.model_validate(r) for r in requests]


@router.post("/")
async def create_request(
    title: str = Form(...),
    description: Optional[str] = Form(None),
    required_date: Optional[str] = Form(None),
    file: Optional[UploadFile] = File(None),
    text_input: Optional[str] = Form(None),
    drawings: Optional[List[UploadFile]] = File(None),
    db: AsyncSession = Depends(get_db),
):
    """Create a new sourcing request, optionally with BOM upload and drawing package."""
    file_content = None
    filename = None
    if file:
        content = await file.read()
        file_content = content.decode("utf-8", errors="ignore")
        filename = file.filename

    extra_filenames: list[str] = []
    if drawings:
        for d in drawings:
            await d.read()  # content is not persisted in the MVP; filenames drive matching
            extra_filenames.append(d.filename)

    try:
        sr = await sourcing.intake_sourcing_request(
            db,
            title=title,
            description=description,
            text_input=text_input,
            required_date=required_date,
            file_content=file_content,
            filename=filename,
            extra_filenames=extra_filenames,
        )
    except HTTPException:
        await db.rollback()
        raise
    except (RuntimeError, ValueError) as exc:
        await db.rollback()
        raise HTTPException(status_code=502, detail="AI processing failed; no intake data was saved") from exc
    return SourcingRequestResponse.model_validate(sr)


@router.post("/intake", response_model=SourcingRequestResponse)
async def intake_request(
    title: Optional[str] = Form(None),
    description: Optional[str] = Form(None),
    text_input: Optional[str] = Form(None),
    required_date: Optional[str] = Form(None),
    file: Optional[UploadFile] = File(None),
    drawings: Optional[List[UploadFile]] = File(None),
    db: AsyncSession = Depends(get_db),
):
    """Intake endpoint: upload RFQ/BOM + drawing package, or provide text description."""
    file_content = None
    filename = None
    if file:
        content = await file.read()
        file_content = content.decode("utf-8", errors="ignore")
        filename = file.filename

    extra_filenames: list[str] = []
    if drawings:
        for d in drawings:
            await d.read()
            extra_filenames.append(d.filename)

    try:
        sr = await sourcing.intake_sourcing_request(
            db,
            title=title,
            description=description,
            text_input=text_input,
            required_date=required_date,
            file_content=file_content,
            filename=filename,
            extra_filenames=extra_filenames,
        )
    except HTTPException:
        await db.rollback()
        raise
    except (RuntimeError, ValueError) as exc:
        await db.rollback()
        raise HTTPException(status_code=502, detail="AI processing failed; no intake data was saved") from exc
    return SourcingRequestResponse.model_validate(sr)


@router.get("/{sr_id}", response_model=SourcingRequestDetail)
async def get_request(sr_id: UUID, db: AsyncSession = Depends(get_db)):
    sr = await sourcing.get_sourcing_request(db, sr_id)
    return SourcingRequestDetail.model_validate(sr)


@router.patch("/{sr_id}")
async def update_request(sr_id: UUID, update: SourcingRequestUpdate, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(SourcingRequest).where(SourcingRequest.id == sr_id))
    sr = result.scalar_one_or_none()
    if not sr:
        raise HTTPException(status_code=404, detail="Sourcing request not found")
    fields = ("title", "description", "required_date", "rfq_number", "requester", "buyer",
              "project", "currency", "incoterms", "payment_terms", "quote_validity_days", "notes")
    for field in fields:
        value = getattr(update, field)
        if value is not None:
            setattr(sr, field, value)
    await db.commit()
    return SourcingRequestResponse.model_validate(sr)


# ---------------------------------------------------------------------------
# Requirements
# ---------------------------------------------------------------------------

@router.post("/{sr_id}/requirements/{req_id}/update", response_model=RequirementResponse)
async def update_requirement(
    sr_id: UUID,
    req_id: UUID,
    update: RequirementUpdate,
    db: AsyncSession = Depends(get_db),
):
    req = await sourcing.update_requirement(
        db, sr_id, req_id,
        item=update.item,
        quantity=update.quantity,
        specifications=update.specifications,
        constraints=update.constraints,
        part_number=update.part_number,
        revision=update.revision,
        material=update.material,
        process=update.process,
        required_date=update.required_date,
        drawing_reference=update.drawing_reference,
    )
    return RequirementResponse.model_validate(req)


# ---------------------------------------------------------------------------
# Suppliers
# ---------------------------------------------------------------------------

class SupplierSelectionUpdate(BaseModel):
    approved: Optional[bool] = None
    selected: Optional[bool] = None
    buyer_notes: Optional[str] = None
    contact_person: Optional[str] = None
    contact_email: Optional[str] = None
    moq: Optional[int] = None
    typical_lead_time: Optional[str] = None


@router.post("/{sr_id}/discover-suppliers", response_model=list[dict])
async def discover_suppliers(sr_id: UUID, db: AsyncSession = Depends(get_db)):
    try:
        suppliers = await sourcing.discover_suppliers_for_request(db, sr_id)
    except (RuntimeError, ValueError) as exc:
        await db.rollback()
        raise HTTPException(status_code=502, detail="Supplier discovery failed; no supplier data was saved") from exc
    return [
        {
            "id": str(s.id), "name": s.name, "location": s.location, "is_demo": s.is_demo,
            "contact_person": s.contact_person, "contact_email": s.contact_email,
            "capabilities": s.capabilities or [], "certifications": s.certifications or [],
            "moq": s.moq, "typical_lead_time": s.typical_lead_time,
            "relevance": s.relevance, "selected": s.selected, "approved": s.approved,
        }
        for s in suppliers
    ]


@router.post("/{sr_id}/suppliers/{supplier_id}/update")
async def update_supplier(sr_id: UUID, supplier_id: UUID, update: SupplierSelectionUpdate, db: AsyncSession = Depends(get_db)):
    supplier = await sourcing.update_supplier(
        db, sr_id, supplier_id,
        approved=update.approved,
        selected=update.selected,
        buyer_notes=update.buyer_notes,
        contact_person=update.contact_person,
        contact_email=update.contact_email,
        moq=update.moq,
        typical_lead_time=update.typical_lead_time,
    )
    return {
        "id": str(supplier.id), "name": supplier.name, "selected": supplier.selected,
        "approved": supplier.approved, "buyer_notes": supplier.buyer_notes,
    }


# ---------------------------------------------------------------------------
# RFQ generation + outreach
# ---------------------------------------------------------------------------

@router.post("/{sr_id}/generate-rfqs", response_model=list[RFQResponse])
async def generate_rfqs(sr_id: UUID, db: AsyncSession = Depends(get_db)):
    try:
        rfqs = await sourcing.generate_rfqs_for_request(db, sr_id)
    except (RuntimeError, ValueError) as exc:
        await db.rollback()
        raise HTTPException(status_code=502, detail="RFQ generation failed; no RFQ data was saved") from exc
    return rfqs


@router.get("/{sr_id}/rfqs")
async def get_rfqs(sr_id: UUID, db: AsyncSession = Depends(get_db)):
    await sourcing.get_sourcing_request(db, sr_id)
    return await sourcing.get_rfqs_for_request(db, sr_id)


@router.get("/{sr_id}/outreach", response_model=OutreachTracker)
async def get_outreach(sr_id: UUID, db: AsyncSession = Depends(get_db)):
    return await sourcing.get_outreach_tracker(db, sr_id)


@router.post("/{sr_id}/rfqs/{rfq_id}/follow-up", response_model=FollowUpDraft)
async def follow_up(sr_id: UUID, rfq_id: UUID, db: AsyncSession = Depends(get_db)):
    try:
        return await sourcing.draft_follow_up_for_rfq(db, sr_id, rfq_id)
    except (RuntimeError, ValueError) as exc:
        await db.rollback()
        raise HTTPException(status_code=502, detail="Follow-up drafting failed") from exc


# ---------------------------------------------------------------------------
# Responses / quotes
# ---------------------------------------------------------------------------

@router.post("/{sr_id}/rfqs/{rfq_id}/respond")
async def submit_response(
    sr_id: UUID,
    rfq_id: UUID,
    response_text: str = Form(...),
    document_name: Optional[str] = Form(None),
    ingestion_mode: str = Form("manual"),
    db: AsyncSession = Depends(get_db),
):
    ownership = await db.execute(select(RFQ).where(RFQ.id == rfq_id, RFQ.sourcing_request_id == sr_id))
    if not ownership.scalar_one_or_none():
        raise HTTPException(status_code=404, detail="RFQ not found for this sourcing request")
    if not response_text.strip():
        raise HTTPException(status_code=400, detail="Supplier response cannot be empty")
    try:
        resp = await sourcing.ingest_supplier_response(
            db, rfq_id, response_text, document_name, ingestion_mode
        )
    except HTTPException:
        await db.rollback()
        raise
    except (RuntimeError, ValueError) as exc:
        await db.rollback()
        raise HTTPException(status_code=502, detail="Quote extraction failed; no response or quote was saved") from exc
    return {"id": str(resp.id), "status": resp.status}


@router.get("/{sr_id}/quotes")
async def get_quotes(sr_id: UUID, db: AsyncSession = Depends(get_db)):
    await sourcing.get_sourcing_request(db, sr_id)
    return await sourcing.get_quotes_for_request(db, sr_id)


@router.post("/{sr_id}/quote-lines/{line_id}/confirm", response_model=QuoteLineItemResponse)
async def confirm_quote_line(sr_id: UUID, line_id: UUID, confirm: LineItemConfirm, db: AsyncSession = Depends(get_db)):
    li = await sourcing.confirm_quote_line(
        db, sr_id, line_id,
        requirement_id=confirm.requirement_id,
        unit_price=float(confirm.unit_price) if confirm.unit_price is not None else None,
        quantity=confirm.quantity,
        match_status=confirm.match_status,
    )
    return QuoteLineItemResponse.model_validate(li)


@router.get("/{sr_id}/bid-leveling", response_model=BidLevelingMatrix)
async def get_bid_leveling(sr_id: UUID, weights: str | None = None, db: AsyncSession = Depends(get_db)):
    import json as _json
    parsed_weights = None
    if weights:
        try:
            parsed_weights = RecommendationWeights(**_json.loads(weights)).model_dump()
        except Exception:
            raise HTTPException(status_code=400, detail="weights must be a JSON object of cost/lead_time/technical/supplier_risk")
    await sourcing.get_sourcing_request(db, sr_id)
    return await sourcing.compute_bid_leveling(db, sr_id, parsed_weights)


@router.get("/{sr_id}/price-breaks", response_model=list[dict])
async def price_breaks(sr_id: UUID, supplier_id: Optional[UUID] = None, requirement_id: Optional[UUID] = None, db: AsyncSession = Depends(get_db)):
    await sourcing.get_sourcing_request(db, sr_id)
    return await sourcing.get_price_break_analysis(db, sr_id, supplier_id, requirement_id)


# ---------------------------------------------------------------------------
# Exceptions
# ---------------------------------------------------------------------------

@router.get("/{sr_id}/exceptions")
async def get_exceptions(sr_id: UUID, db: AsyncSession = Depends(get_db)):
    from app.models import TechnicalException
    from sqlalchemy.orm import selectinload
    result = await db.execute(
        select(TechnicalException)
        .where(TechnicalException.sourcing_request_id == sr_id)
        .options(selectinload(TechnicalException.quote_line_item))
    )
    exceptions = []
    for exc in result.scalars().all():
        supplier_name = None
        part_number = None
        if exc.quote_line_item and exc.quote_line_item.requirement_id:
            from app.models import Requirement
            req_result = await db.execute(select(Requirement).where(Requirement.id == exc.quote_line_item.requirement_id))
            req = req_result.scalar_one_or_none()
            part_number = req.part_number if req else None
        exceptions.append({
            "id": str(exc.id),
            "exception_number": exc.exception_number,
            "field": exc.field,
            "required_value": exc.required_value,
            "quoted_value": exc.quoted_value,
            "supplier_note": exc.supplier_note,
            "severity": exc.severity,
            "status": exc.status,
            "reviewer": exc.reviewer,
            "decision_comment": exc.decision_comment,
            "decided_at": exc.decided_at.isoformat() if exc.decided_at else None,
            "created_at": exc.created_at.isoformat() if exc.created_at else None,
            "quote_line_item_id": str(exc.quote_line_item_id) if exc.quote_line_item_id else None,
            "requirement_id": str(exc.requirement_id) if exc.requirement_id else None,
            "part_number": part_number,
        })
    return exceptions


@router.post("/{sr_id}/exceptions/{exception_id}/decide")
async def decide_exception(sr_id: UUID, exception_id: UUID, decision: ExceptionDecision, db: AsyncSession = Depends(get_db)):
    exc = await sourcing.decide_exception(db, sr_id, exception_id, decision.decision, decision.reviewer, decision.comment)
    return {"id": str(exc.id), "status": exc.status, "reviewer": exc.reviewer, "decided_at": exc.decided_at.isoformat() if exc.decided_at else None}


# ---------------------------------------------------------------------------
# Recommendation / award / PO
# ---------------------------------------------------------------------------

@router.post("/{sr_id}/recommend", response_model=ActionResponse)
async def create_recommendation(sr_id: UUID, weights: RecommendationWeights | None = None, db: AsyncSession = Depends(get_db)):
    try:
        rec = await sourcing.generate_recommendation(db, sr_id, weights.model_dump() if weights else None)
    except (RuntimeError, ValueError) as exc:
        await db.rollback()
        raise HTTPException(status_code=502, detail="Recommendation generation failed; no recommendation was saved") from exc
    return {"id": str(rec.id), "status": rec.status, "reasoning": rec.reasoning, "risks": rec.risks}


@router.get("/{sr_id}/recommendations")
async def get_recommendations(sr_id: UUID, db: AsyncSession = Depends(get_db)):
    from app.models import Recommendation
    from sqlalchemy.orm import selectinload
    result = await db.execute(
        select(Recommendation)
        .where(Recommendation.sourcing_request_id == sr_id)
        .options(selectinload(Recommendation.supplier))
    )
    recs = list(result.scalars().all())
    return [
        {
            "id": str(r.id),
            "supplier_id": str(r.supplier_id),
            "supplier_name": r.supplier.name if r.supplier else None,
            "reasoning": r.reasoning,
            "risks": r.risks,
            "status": r.status,
        }
        for r in recs
    ]


@router.post("/{sr_id}/approve/{rec_id}")
async def approve(sr_id: UUID, rec_id: UUID, award: AwardCreate | None = None, db: AsyncSession = Depends(get_db)):
    ownership = await db.execute(select(Recommendation).where(Recommendation.id == rec_id, Recommendation.sourcing_request_id == sr_id))
    if not ownership.scalar_one_or_none():
        raise HTTPException(status_code=404, detail="Recommendation not found for this sourcing request")
    try:
        rec = await sourcing.approve_recommendation(
            db, sr_id, rec_id,
            rationale=award.rationale if award else None,
            approver=award.approver if award else None,
        )
        awd = await sourcing.get_latest_award(db, rec_id)
    except (RuntimeError, ValueError) as exc:
        await db.rollback()
        raise HTTPException(status_code=502, detail="Award approval failed") from exc
    return {
        "id": str(rec.id),
        "status": rec.status,
        "award_id": str(awd.id) if awd else None,
        "awarded_lines": awd.awarded_lines if awd else None,
        "normalized_total_cost": float(awd.normalized_total_cost) if awd and awd.normalized_total_cost else None,
        "currency": awd.currency if awd else None,
        "exceptions_snapshot": awd.exceptions_snapshot if awd else None,
    }


@router.post("/{sr_id}/generate-po/{rec_id}", response_model=PurchaseOrderResponse)
async def generate_po(sr_id: UUID, rec_id: UUID, db: AsyncSession = Depends(get_db)):
    try:
        po = await sourcing.generate_draft_po(db, sr_id, rec_id)
    except (RuntimeError, ValueError) as exc:
        await db.rollback()
        raise HTTPException(status_code=502, detail="PO generation failed") from exc
    return {
        "id": str(po.id),
        "sourcing_request_id": str(po.sourcing_request_id),
        "supplier_id": str(po.supplier_id),
        "items": po.items,
        "subtotal": float(po.subtotal) if po.subtotal else None,
        "delivery": po.delivery,
        "terms": po.terms,
        "status": po.status,
        "created_at": po.created_at.isoformat() if po.created_at else datetime.now(timezone.utc).isoformat(),
    }


@router.get("/{sr_id}/purchase-orders")
async def get_purchase_orders(sr_id: UUID, db: AsyncSession = Depends(get_db)):
    from app.models import PurchaseOrder
    from sqlalchemy.orm import selectinload
    result = await db.execute(
        select(PurchaseOrder)
        .where(PurchaseOrder.sourcing_request_id == sr_id)
        .options(selectinload(PurchaseOrder.supplier))
    )
    pos = list(result.scalars().all())
    return [
        {
            "id": str(po.id),
            "supplier_name": po.supplier.name if po.supplier else None,
            "items": po.items,
            "subtotal": float(po.subtotal) if po.subtotal else None,
            "delivery": po.delivery,
            "terms": po.terms,
            "status": po.status,
        }
        for po in pos
    ]


@router.get("/{sr_id}/purchase-orders/{po_id}/export", response_class=PlainTextResponse)
async def export_po(sr_id: UUID, po_id: UUID, db: AsyncSession = Depends(get_db)):
    csv_text = await sourcing.export_po_csv(db, sr_id, po_id)
    return Response(
        content=csv_text,
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename=po_{str(po_id)[:8]}.csv"},
    )


# ---------------------------------------------------------------------------
# Audit trail
# ---------------------------------------------------------------------------

@router.get("/{sr_id}/audit")
async def get_audit(sr_id: UUID, db: AsyncSession = Depends(get_db)):
    from app.models import AuditEvent
    result = await db.execute(
        select(AuditEvent).where(AuditEvent.sourcing_request_id == sr_id).order_by(AuditEvent.created_at)
    )
    events = list(result.scalars().all())
    return [
        {
            "id": str(e.id),
            "event_type": e.event_type,
            "description": e.description,
            "actor": e.actor,
            "payload": e.payload,
            "created_at": e.created_at.isoformat() if e.created_at else None,
        }
        for e in events
    ]


@router.post("/{sr_id}/complete", response_model=SourcingRequestResponse)
async def complete(sr_id: UUID, db: AsyncSession = Depends(get_db)):
    sr = await sourcing.complete_sourcing(db, sr_id)
    return SourcingRequestResponse.model_validate(sr)
