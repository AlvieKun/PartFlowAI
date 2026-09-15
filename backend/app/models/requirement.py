import uuid
from sqlalchemy import Column, String, Integer, Text, ForeignKey, JSON
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from app.database import Base


class Requirement(Base):
    """A BOM line item within a sourcing request.

    `item`/`quantity`/`specifications`/`constraints` retain the original schema
    so existing rows and code keep working; part_number/revision/material etc.
    are first-class columns for line-item bid leveling and drawing matching.
    """

    __tablename__ = "requirements"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    sourcing_request_id = Column(
        UUID(as_uuid=True), ForeignKey("sourcing_requests.id", ondelete="CASCADE"), nullable=False
    )
    item = Column(String(500), nullable=False)
    quantity = Column(Integer, nullable=False)
    specifications = Column(JSON, nullable=True, default=dict)
    constraints = Column(JSON, nullable=True, default=dict)

    # BOM line-item fields (nullable for legacy rows)
    part_number = Column(String(100), nullable=True)
    revision = Column(String(20), nullable=True)
    material = Column(String(200), nullable=True)
    process = Column(String(200), nullable=True)
    required_date = Column(String(100), nullable=True)
    drawing_reference = Column(String(500), nullable=True)
    line_number = Column(Integer, nullable=True)
    extraction_confidence = Column(String(20), nullable=True)  # high/medium/low
    provenance = Column(String(20), nullable=True, default="ai_extracted")  # ai_extracted/user_confirmed

    sourcing_request = relationship("SourcingRequest", back_populates="requirements")
