import uuid
from datetime import datetime, timezone
from sqlalchemy import Column, String, DateTime, Text, ForeignKey, JSON, Numeric
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from app.database import Base


class PurchaseOrder(Base):
    __tablename__ = "purchase_orders"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    sourcing_request_id = Column(
        UUID(as_uuid=True), ForeignKey("sourcing_requests.id", ondelete="CASCADE"), nullable=False
    )
    supplier_id = Column(
        UUID(as_uuid=True), ForeignKey("suppliers.id", ondelete="CASCADE"), nullable=False
    )
    items = Column(JSON, nullable=True, default=list)
    subtotal = Column(Numeric(12, 2), nullable=True)
    delivery = Column(String(200), nullable=True)
    terms = Column(String(200), nullable=True)
    status = Column(String(50), nullable=False, default="draft")
    created_at = Column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )

    sourcing_request = relationship("SourcingRequest", back_populates="purchase_orders")
    supplier = relationship("Supplier")
