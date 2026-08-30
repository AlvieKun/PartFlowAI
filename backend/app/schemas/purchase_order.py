from pydantic import BaseModel
from typing import Optional
from datetime import datetime
from uuid import UUID
from decimal import Decimal

from app.schemas.supplier import SupplierBrief


class PurchaseOrderBase(BaseModel):
    sourcing_request_id: UUID
    supplier_id: UUID
    items: Optional[list] = []
    subtotal: Optional[Decimal] = None
    delivery: Optional[str] = None
    terms: Optional[str] = None


class PurchaseOrderCreate(PurchaseOrderBase):
    pass


class PurchaseOrderResponse(PurchaseOrderBase):
    id: UUID
    status: str
    created_at: datetime

    class Config:
        from_attributes = True


class PurchaseOrderDetail(PurchaseOrderResponse):
    supplier: Optional[SupplierBrief] = None
