from pydantic import BaseModel
from typing import Optional
from uuid import UUID
from datetime import datetime


class RequirementBase(BaseModel):
    item: str
    quantity: int
    specifications: Optional[dict] = {}
    constraints: Optional[dict] = {}


class RequirementCreate(RequirementBase):
    sourcing_request_id: UUID


class RequirementUpdate(BaseModel):
    item: Optional[str] = None
    quantity: Optional[int] = None
    specifications: Optional[dict] = None
    constraints: Optional[dict] = None
    part_number: Optional[str] = None
    revision: Optional[str] = None
    material: Optional[str] = None
    process: Optional[str] = None
    required_date: Optional[str] = None
    drawing_reference: Optional[str] = None
    provenance: Optional[str] = None  # buyer edit flips this to user_confirmed


class RequirementResponse(RequirementBase):
    id: UUID
    sourcing_request_id: UUID
    part_number: Optional[str] = None
    revision: Optional[str] = None
    material: Optional[str] = None
    process: Optional[str] = None
    required_date: Optional[str] = None
    drawing_reference: Optional[str] = None
    line_number: Optional[int] = None
    extraction_confidence: Optional[str] = None
    provenance: Optional[str] = None

    class Config:
        from_attributes = True
