from pydantic import BaseModel
from typing import Optional
from uuid import UUID
from decimal import Decimal


class QuoteBase(BaseModel):
    unit_price: Optional[Decimal] = None
    total_price: Optional[Decimal] = None
    moq: Optional[int] = None
    lead_time: Optional[str] = None
    payment_terms: Optional[str] = None
    shipping: Optional[str] = None
    spec_compliance: Optional[dict] = {}
    notes: Optional[list] = []


class QuoteCreate(QuoteBase):
    supplier_response_id: UUID


class QuoteResponse(QuoteBase):
    id: UUID
    supplier_response_id: UUID

    class Config:
        from_attributes = True


class BidLevelingRow(BaseModel):
    supplier_id: UUID
    supplier_name: str
    unit_price: Optional[Decimal] = None
    total_price: Optional[Decimal] = None
    moq: Optional[int] = None
    lead_time: Optional[str] = None
    payment_terms: Optional[str] = None
    shipping: Optional[str] = None
    spec_compliance: Optional[dict] = {}
    best_price: bool = False
    best_lead_time: bool = False


class BidLevelingMatrix(BaseModel):
    sourcing_request_id: UUID
    rows: list[BidLevelingRow]
    column_names: list[str]
