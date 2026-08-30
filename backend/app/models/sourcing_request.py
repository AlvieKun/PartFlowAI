import uuid
from datetime import datetime, timezone
from sqlalchemy import Column, String, DateTime, Text, Enum as SAEnum
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from app.database import Base
import enum


class SourcingStatus(str, enum.Enum):
    DRAFT = "draft"
    REQUIREMENTS_EXTRACTED = "requirements_extracted"
    SUPPLIERS_FOUND = "suppliers_found"
    RFQS_SENT = "rfqs_sent"
    RESPONSES_RECEIVED = "responses_received"
    QUOTES_NORMALIZED = "quotes_normalized"
    BIDS_LEVELED = "bids_leveled"
    RECOMMENDATION_READY = "recommendation_ready"
    APPROVED = "approved"
    PO_DRAFTED = "po_drafted"
    COMPLETED = "completed"


class SourcingRequest(Base):
    __tablename__ = "sourcing_requests"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    title = Column(String(500), nullable=False)
    description = Column(Text, nullable=True)
    status = Column(
        SAEnum(SourcingStatus, name="sourcing_status"),
        nullable=False,
        default=SourcingStatus.DRAFT,
    )
    created_at = Column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )
    updated_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )
    required_date = Column(String(100), nullable=True)
    ai_timeline = Column(Text, nullable=True, default="[]")  # JSON array of timeline events

    requirements = relationship("Requirement", back_populates="sourcing_request", cascade="all, delete-orphan")
    suppliers = relationship("Supplier", back_populates="sourcing_request", cascade="all, delete-orphan")
    rfqs = relationship("RFQ", back_populates="sourcing_request", cascade="all, delete-orphan")
    recommendations = relationship("Recommendation", back_populates="sourcing_request", cascade="all, delete-orphan")
    purchase_orders = relationship("PurchaseOrder", back_populates="sourcing_request", cascade="all, delete-orphan")
