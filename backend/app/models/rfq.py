import uuid
from datetime import datetime, timezone
from sqlalchemy import Column, String, Integer, DateTime, Text, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from app.database import Base


class RFQ(Base):
    __tablename__ = "rfqs"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    sourcing_request_id = Column(
        UUID(as_uuid=True), ForeignKey("sourcing_requests.id", ondelete="CASCADE"), nullable=False
    )
    supplier_id = Column(
        UUID(as_uuid=True), ForeignKey("suppliers.id", ondelete="CASCADE"), nullable=False
    )
    status = Column(String(50), nullable=False, default="draft")
    subject = Column(String(500), nullable=True)
    message_body = Column(Text, nullable=True)
    sent_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )

    # Outreach / response tracking
    response_due_date = Column(DateTime(timezone=True), nullable=True)
    last_communication_at = Column(DateTime(timezone=True), nullable=True)
    follow_up_count = Column(Integer, nullable=False, default=0)
    opened_at = Column(DateTime(timezone=True), nullable=True)
    declined_at = Column(DateTime(timezone=True), nullable=True)
    response_channel = Column(String(50), nullable=True)  # email / token_link / manual
    tracking_token = Column(String(100), nullable=True, unique=True, index=True)

    sourcing_request = relationship("SourcingRequest", back_populates="rfqs")
    supplier = relationship("Supplier")
    responses = relationship("SupplierResponse", back_populates="rfq", cascade="all, delete-orphan")
