from pydantic import BaseModel
from typing import Optional, Any
from uuid import UUID
from datetime import datetime

from app.schemas.supplier import SupplierResponse
from app.schemas.requirement import RequirementResponse
from app.schemas.recommendation import RecommendationResponse
from app.schemas.purchase_order import PurchaseOrderResponse


class RFQPackage(BaseModel):
    rfq_number: Optional[str] = None
    requester: Optional[str] = None
    buyer: Optional[str] = None
    project: Optional[str] = None
    currency: str = "USD"
    incoterms: Optional[str] = None
    payment_terms: Optional[str] = None
    quote_validity_days: Optional[int] = None
    notes: Optional[str] = None


class SourcingRequestBase(BaseModel):
    title: str
    description: Optional[str] = None
    required_date: Optional[str] = None


class SourcingRequestCreate(SourcingRequestBase):
    pass


class SourcingRequestUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    status: Optional[str] = None
    required_date: Optional[str] = None
    rfq_number: Optional[str] = None
    requester: Optional[str] = None
    buyer: Optional[str] = None
    project: Optional[str] = None
    currency: Optional[str] = None
    incoterms: Optional[str] = None
    payment_terms: Optional[str] = None
    quote_validity_days: Optional[int] = None
    notes: Optional[str] = None


class SourcingRequestResponse(SourcingRequestBase):
    id: UUID
    status: str
    created_at: datetime
    updated_at: datetime
    ai_timeline: Optional[str] = "[]"
    rfq_number: Optional[str] = None
    requester: Optional[str] = None
    buyer: Optional[str] = None
    project: Optional[str] = None
    currency: str = "USD"
    incoterms: Optional[str] = None
    payment_terms: Optional[str] = None
    quote_validity_days: Optional[int] = None
    notes: Optional[str] = None

    class Config:
        from_attributes = True


class AttachmentResponse(BaseModel):
    id: UUID
    filename: str
    file_type: Optional[str] = None
    match_status: str
    match_confidence: Optional[int] = None
    match_reason: Optional[str] = None
    requirement_id: Optional[UUID] = None
    uploaded_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class TechnicalExceptionResponse(BaseModel):
    id: UUID
    exception_number: Optional[str] = None
    field: Optional[str] = None
    required_value: Optional[str] = None
    quoted_value: Optional[str] = None
    supplier_note: Optional[str] = None
    severity: str
    status: str
    reviewer: Optional[str] = None
    decision_comment: Optional[str] = None
    decided_at: Optional[datetime] = None
    created_at: Optional[datetime] = None
    quote_line_item_id: Optional[UUID] = None
    requirement_id: Optional[UUID] = None
    supplier_name: Optional[str] = None
    part_number: Optional[str] = None

    class Config:
        from_attributes = True


class AwardResponse(BaseModel):
    id: UUID
    supplier_id: UUID
    supplier_name: Optional[str] = None
    awarded_lines: Optional[list] = []
    normalized_total_cost: Optional[float] = None
    currency: Optional[str] = None
    rationale: Optional[str] = None
    approver: Optional[str] = None
    approved_at: Optional[datetime] = None
    exceptions_snapshot: Optional[list] = []

    class Config:
        from_attributes = True


class AuditEventResponse(BaseModel):
    id: UUID
    event_type: str
    description: Optional[str] = None
    actor: Optional[str] = None
    payload: Optional[dict] = None
    created_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class SourcingRequestDetail(SourcingRequestResponse):
    requirements: list[RequirementResponse] = []
    suppliers: list[SupplierResponse] = []
    recommendations: list[RecommendationResponse] = []
    purchase_orders: list[PurchaseOrderResponse] = []
    attachments: list[AttachmentResponse] = []
    exceptions: list[TechnicalExceptionResponse] = []
    awards: list[AwardResponse] = []
    audit_events: list[AuditEventResponse] = []
