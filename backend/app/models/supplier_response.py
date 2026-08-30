import uuid
from datetime import datetime, timezone
from sqlalchemy import Column, String, DateTime, Text, ForeignKey, JSON
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from app.database import Base


class SupplierResponse(Base):
    __tablename__ = "supplier_responses"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    rfq_id = Column(
        UUID(as_uuid=True), ForeignKey("rfqs.id", ondelete="CASCADE"), nullable=False
    )
    raw_document = Column(Text, nullable=True)
    raw_document_name = Column(String(500), nullable=True)
    status = Column(String(50), nullable=False, default="received")
    received_at = Column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )
    extracted_data = Column(JSON, nullable=True, default=dict)

    rfq = relationship("RFQ", back_populates="responses")
    quote = relationship("Quote", back_populates="supplier_response", uselist=False, cascade="all, delete-orphan")
