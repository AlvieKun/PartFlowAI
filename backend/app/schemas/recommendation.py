from pydantic import BaseModel
from typing import Optional
from uuid import UUID
from datetime import datetime


class RecommendationBase(BaseModel):
    sourcing_request_id: UUID
    supplier_id: UUID
    reasoning: Optional[str] = None
    risks: Optional[list] = []


class RecommendationCreate(RecommendationBase):
    pass


class RecommendationActionResponse(BaseModel):
    id: UUID
    status: str
    reasoning: Optional[str] = None
    risks: Optional[list] = None


class RecommendationResponse(RecommendationBase):
    id: UUID
    status: str
    created_at: datetime

    class Config:
        from_attributes = True
