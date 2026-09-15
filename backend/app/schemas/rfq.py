from pydantic import BaseModel
from typing import Optional, Any
from uuid import UUID
from datetime import datetime


class RFQBase(BaseModel):
    sourcing_request_id: UUID
    supplier_id: UUID
    subject: Optional[str] = None
    message_body: Optional[str] = None


class RFQCreate(RFQBase):
    pass


class RFQResponse(RFQBase):
    id: UUID
    status: str
    sent_at: Optional[datetime] = None
    created_at: datetime
    response_due_date: Optional[datetime] = None
    last_communication_at: Optional[datetime] = None
    follow_up_count: int = 0
    response_channel: Optional[str] = None

    class Config:
        from_attributes = True


class RFQPreview(BaseModel):
    supplier_name: str
    subject: str
    body: str


class FollowUpDraft(BaseModel):
    rfq_id: UUID
    supplier_name: str
    subject: str
    body: str
    days_overdue: int


class RFQOutreachRow(BaseModel):
    rfq_id: UUID
    supplier_id: UUID
    supplier_name: str
    supplier_location: Optional[str] = None
    supplier_approved: Optional[bool] = None
    is_demo: str = "built"
    status: str
    sent_at: Optional[datetime] = None
    response_due_date: Optional[datetime] = None
    days_overdue: int = 0
    follow_up_count: int = 0
    quoted_lines: int = 0
    missing_lines: int = 0
    exceptions_open: int = 0
    last_communication_at: Optional[datetime] = None
    response_channel: Optional[str] = None
    contact_email: Optional[str] = None
    inbox_address: Optional[str] = None


class OutreachTracker(BaseModel):
    sourcing_request_id: UUID
    rfq_number: Optional[str] = None
    inbox_address: Optional[str] = None
    email_mode: str = "not_configured"  # connected / demo / not_configured
    rows: list[RFQOutreachRow]
    summary: dict[str, int] = {}


class AwardCreate(BaseModel):
    recommendation_id: Optional[UUID] = None
    rationale: Optional[str] = None
    approver: Optional[str] = None


class ExceptionDecision(BaseModel):
    decision: str  # approved / rejected / clarification_requested
    reviewer: Optional[str] = None
    comment: Optional[str] = None
