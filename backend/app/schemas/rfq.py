from pydantic import BaseModel
from typing import Optional
from datetime import datetime
from uuid import UUID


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

    class Config:
        from_attributes = True


class RFQPreview(BaseModel):
    supplier_name: str
    subject: str
    body: str
