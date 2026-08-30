from pydantic import BaseModel
from typing import Optional
from uuid import UUID
from datetime import datetime

from app.schemas.supplier import SupplierResponse
from app.schemas.requirement import RequirementResponse
from app.schemas.recommendation import RecommendationResponse
from app.schemas.purchase_order import PurchaseOrderResponse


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


class SourcingRequestResponse(SourcingRequestBase):
    id: UUID
    status: str
    created_at: datetime
    updated_at: datetime
    ai_timeline: Optional[str] = "[]"

    class Config:
        from_attributes = True


class SourcingRequestDetail(SourcingRequestResponse):
    requirements: list[RequirementResponse] = []
    suppliers: list[SupplierResponse] = []
    recommendations: list[RecommendationResponse] = []
    purchase_orders: list[PurchaseOrderResponse] = []
