from pydantic import BaseModel
from typing import Optional
from uuid import UUID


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


class RequirementResponse(RequirementBase):
    id: UUID
    sourcing_request_id: UUID

    class Config:
        from_attributes = True
