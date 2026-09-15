from pydantic import BaseModel
from typing import Optional, Any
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
    quote_number: Optional[str] = None
    valid_until: Optional[str] = None
    currency: Optional[str] = None
    incoterms: Optional[str] = None
    nre: Optional[Decimal] = None
    tooling: Optional[Decimal] = None
    setup_fee: Optional[Decimal] = None
    freight: Optional[Decimal] = None
    ncnr: Optional[bool] = None

    class Config:
        from_attributes = True


class QuoteLineItemResponse(BaseModel):
    id: UUID
    quote_id: UUID
    requirement_id: Optional[UUID] = None
    supplier_part_name: Optional[str] = None
    match_status: str
    match_confidence: Optional[int] = None
    match_method: Optional[str] = None
    quantity: Optional[int] = None
    unit_price: Optional[Decimal] = None
    currency: Optional[str] = None
    lead_time: Optional[str] = None
    moq: Optional[int] = None
    extraction_confidence: Optional[str] = None
    needs_review: bool = False
    confirmed: bool = False
    source_snippet: Optional[str] = None
    technical_status: Optional[str] = None
    deviations: Optional[list] = []
    price_breaks: Optional[list] = []

    class Config:
        from_attributes = True


class LineItemConfirm(BaseModel):
    requirement_id: Optional[UUID] = None
    unit_price: Optional[Decimal] = None
    quantity: Optional[int] = None
    match_status: Optional[str] = None  # matched / possible / unmatched


class BidLevelingRow(BaseModel):
    supplier_id: UUID
    supplier_name: str
    supplier_location: Optional[str] = None
    is_demo: str = "built"
    # Commercial
    currency: Optional[str] = None
    fx_rate: Optional[float] = None
    fx_is_demo: bool = False
    unit_price: Optional[float] = None
    total_price: Optional[float] = None
    normalized_unit_cost: Optional[float] = None
    normalized_total_cost: Optional[float] = None
    normalized_cost_is_estimate: bool = True
    nre: Optional[float] = None
    tooling: Optional[float] = None
    setup_fee: Optional[float] = None
    freight: Optional[float] = None
    moq: Optional[int] = None
    lead_time: Optional[str] = None
    lead_time_days: Optional[int] = None
    incoterms: Optional[str] = None
    payment_terms: Optional[str] = None
    quote_validity_days: Optional[int] = None
    quote_expired: bool = False
    # Technical / risk
    technical_status: Optional[str] = None
    exceptions_open: int = 0
    lines_quoted: int = 0
    lines_missing: int = 0
    completeness: Optional[dict] = None
    missing_fields: Optional[list] = []
    best_price: bool = False
    best_normalized: bool = False
    best_lead_time: bool = False
    applied_price_breaks: Optional[list] = []
    warnings: Optional[list] = []
    supplier_approved: Optional[bool] = None
    risk_score: Optional[int] = None
    technical_score: Optional[int] = None
    composite_score: Optional[float] = None
    rank: Optional[int] = None


class BidLevelingMatrix(BaseModel):
    sourcing_request_id: UUID
    base_currency: str = "USD"
    fx_rates_are_demo: bool = True
    rows: list[BidLevelingRow]
    column_names: list[str]


class PriceBreakAnalysis(BaseModel):
    supplier_id: UUID
    supplier_name: str
    requirement_id: Optional[UUID] = None
    part_number: Optional[str] = None
    current_quantity: int
    applicable_unit_price: Optional[float] = None
    applied_tier: Optional[dict] = None
    next_tier: Optional[dict] = None
    extra_units_for_next_tier: Optional[int] = None
    extra_cost_for_next_tier: Optional[float] = None
    unit_savings_at_next_tier: Optional[float] = None


class RecommendationWeights(BaseModel):
    cost: float = 0.4
    lead_time: float = 0.2
    technical: float = 0.25
    supplier_risk: float = 0.15
