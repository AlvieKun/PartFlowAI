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


class SupplierResponse(SupplierBase):
    id: UUID

    class Config:
        from_attributes = True


class SupplierBrief(BaseModel):
    id: UUID
    name: str
    location: Optional[str] = None
    is_demo: str = "built"

    class Config:
        from_attributes = True
