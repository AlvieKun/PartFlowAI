from uuid import UUID
from fastapi import APIRouter, Depends, UploadFile, File, Form, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Optional

from app.database import get_db
from app.schemas.sourcing_request import (
    SourcingRequestResponse,
    SourcingRequestDetail,
    SourcingRequestUpdate,
)
from app.schemas.requirement import RequirementUpdate, RequirementResponse
from app.schemas.purchase_order import PurchaseOrderResponse
from app.schemas.rfq import RFQResponse
from app.schemas.quote import BidLevelingMatrix
from app.schemas.recommendation import RecommendationActionResponse
from pydantic import BaseModel
from app.services import sourcing

router = APIRouter(prefix="/api/sourcing", tags=["sourcing"])


class DashboardResponse(BaseModel):
    active: int
    awaiting_responses: int
    ready_for_review: int
    completed: int


class ActionResponse(BaseModel):
    id: UUID
    status: str
    reasoning: Optional[str] = None
    risks: Optional[list] = None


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
    db: AsyncSession = Depends(get_db),
):
    """Create a new sourcing request, optionally with file upload and AI extraction."""
    file_content = None
    filename = None
    if file:
        content = await file.read()
        file_content = content.decode("utf-8", errors="ignore")
        filename = file.filename

    try:
        sr = await sourcing.intake_sourcing_request(
            db,
            title=title,
            description=description,
            text_input=text_input,
            required_date=required_date,
            file_content=file_content,
            filename=filename,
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
    db: AsyncSession = Depends(get_db),
):
    """Intake endpoint: upload RFQ/BOM or provide text description."""
    file_content = None
    filename = None
    if file:
        content = await file.read()
        file_content = content.decode("utf-8", errors="ignore")
        filename = file.filename

    try:
        sr = await sourcing.intake_sourcing_request(
            db,
            title=title,
            description=description,
            text_input=text_input,
            required_date=required_date,
            file_content=file_content,
            filename=filename,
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
    from sqlalchemy import select
    from app.models import SourcingRequest
    result = await db.execute(select(SourcingRequest).where(SourcingRequest.id == sr_id))
    sr = result.scalar_one_or_none()
    if not sr:
        raise HTTPException(status_code=404, detail="Sourcing request not found")
    if update.title is not None:
        sr.title = update.title
    if update.description is not None:
        sr.description = update.description
    if update.required_date is not None:
        sr.required_date = update.required_date
    await db.commit()
    return SourcingRequestResponse.model_validate(sr)


@router.post("/{sr_id}/requirements/{req_id}/update")
async def update_requirement(
    sr_id: UUID,
    req_id: UUID,
    update: RequirementUpdate,
    db: AsyncSession = Depends(get_db),
):
    from sqlalchemy import select
    from app.models import Requirement
    ownership = await db.execute(select(Requirement).where(Requirement.id == req_id, Requirement.sourcing_request_id == sr_id))
    if not ownership.scalar_one_or_none():
        raise HTTPException(status_code=404, detail="Requirement not found for this sourcing request")
    req = await sourcing.update_requirement(
        db, req_id,
        item=update.item,
        quantity=update.quantity,
        specifications=update.specifications,
        constraints=update.constraints,
    )
    return RequirementResponse.model_validate(req)


@router.post("/{sr_id}/discover-suppliers", response_model=list[dict])
async def discover_suppliers(sr_id: UUID, db: AsyncSession = Depends(get_db)):
    try:
        suppliers = await sourcing.discover_suppliers_for_request(db, sr_id)
    except (RuntimeError, ValueError) as exc:
        await db.rollback()
        raise HTTPException(status_code=502, detail="Supplier discovery failed; no supplier data was saved") from exc
    return [{"id": str(s.id), "name": s.name, "location": s.location, "is_demo": s.is_demo} for s in suppliers]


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


@router.post("/{sr_id}/rfqs/{rfq_id}/respond")
async def submit_response(
    sr_id: UUID,
    rfq_id: UUID,
    response_text: str = Form(...),
    document_name: Optional[str] = Form(None),
    db: AsyncSession = Depends(get_db),
):
    from sqlalchemy import select
    from app.models import RFQ
    ownership = await db.execute(select(RFQ).where(RFQ.id == rfq_id, RFQ.sourcing_request_id == sr_id))
    if not ownership.scalar_one_or_none():
        raise HTTPException(status_code=404, detail="RFQ not found for this sourcing request")
    if not response_text.strip():
        raise HTTPException(status_code=400, detail="Supplier response cannot be empty")
    try:
        resp = await sourcing.ingest_supplier_response(
            db, rfq_id, response_text, document_name
        )
    except (RuntimeError, ValueError) as exc:
        await db.rollback()
        raise HTTPException(status_code=502, detail="Quote extraction failed; no response or quote was saved") from exc
    return {"id": str(resp.id), "status": resp.status}


@router.get("/{sr_id}/quotes")
async def get_quotes(sr_id: UUID, db: AsyncSession = Depends(get_db)):
    await sourcing.get_sourcing_request(db, sr_id)
    return await sourcing.get_quotes_for_request(db, sr_id)


@router.get("/{sr_id}/bid-leveling", response_model=BidLevelingMatrix)
async def get_bid_leveling(sr_id: UUID, db: AsyncSession = Depends(get_db)):
    await sourcing.get_sourcing_request(db, sr_id)
    return await sourcing.compute_bid_leveling(db, sr_id)


@router.post("/{sr_id}/recommend", response_model=ActionResponse)
async def create_recommendation(sr_id: UUID, db: AsyncSession = Depends(get_db)):
    try:
        rec = await sourcing.generate_recommendation(db, sr_id)
    except (RuntimeError, ValueError) as exc:
        await db.rollback()
        raise HTTPException(status_code=502, detail="Recommendation generation failed; no recommendation was saved") from exc
    return {"id": str(rec.id), "status": rec.status, "reasoning": rec.reasoning, "risks": rec.risks}


@router.get("/{sr_id}/recommendations")
async def get_recommendations(sr_id: UUID, db: AsyncSession = Depends(get_db)):
    from sqlalchemy import select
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


@router.post("/{sr_id}/approve/{rec_id}", response_model=ActionResponse)
async def approve(sr_id: UUID, rec_id: UUID, db: AsyncSession = Depends(get_db)):
    from sqlalchemy import select
    from app.models import Recommendation
    ownership = await db.execute(select(Recommendation).where(Recommendation.id == rec_id, Recommendation.sourcing_request_id == sr_id))
    if not ownership.scalar_one_or_none():
        raise HTTPException(status_code=404, detail="Recommendation not found for this sourcing request")
    rec = await sourcing.approve_recommendation(db, rec_id)
    return {"id": str(rec.id), "status": rec.status}


@router.post("/{sr_id}/generate-po/{rec_id}", response_model=PurchaseOrderResponse)
async def generate_po(sr_id: UUID, rec_id: UUID, db: AsyncSession = Depends(get_db)):
    po = await sourcing.generate_draft_po(db, sr_id, rec_id)
    return {
        "id": str(po.id),
        "supplier_id": str(po.supplier_id),
        "items": po.items,
        "subtotal": float(po.subtotal) if po.subtotal else None,
        "delivery": po.delivery,
        "terms": po.terms,
        "status": po.status,
    }


@router.get("/{sr_id}/purchase-orders")
async def get_purchase_orders(sr_id: UUID, db: AsyncSession = Depends(get_db)):
    from sqlalchemy import select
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


@router.post("/{sr_id}/complete", response_model=SourcingRequestResponse)
async def complete(sr_id: UUID, db: AsyncSession = Depends(get_db)):
    sr = await sourcing.complete_sourcing(db, sr_id)
    return SourcingRequestResponse.model_validate(sr)
