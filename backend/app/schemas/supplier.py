from pydantic import BaseModel
from typing import Optional
from uuid import UUID


class SupplierBase(BaseModel):
    name: str
    location: Optional[str] = None
    capabilities: Optional[list] = []
    certifications: Optional[list] = []
    contact: Optional[dict] = {}
    is_demo: str = "built"


class SupplierCreate(SupplierBase):
    pass


class SupplierUpdate(BaseModel):
    contact_person: Optional[str] = None
    contact_email: Optional[str] = None
    materials: Optional[list] = None
    moq: Optional[int] = None
    typical_lead_time: Optional[str] = None
    approved: Optional[bool] = None
    buyer_notes: Optional[str] = None
    selected: Optional[bool] = None


class SupplierResponse(SupplierBase):
    id: UUID
    contact_person: Optional[str] = None
    contact_email: Optional[str] = None
    materials: Optional[list] = []
    moq: Optional[int] = None
    typical_lead_time: Optional[str] = None
    approved: Optional[bool] = None
    buyer_notes: Optional[str] = None
    relevance: Optional[str] = None
    selected: bool = True

    class Config:
        from_attributes = True


class SupplierBrief(BaseModel):
    id: UUID
    name: str
    location: Optional[str] = None
    is_demo: str = "built"

    class Config:
        from_attributes = True
