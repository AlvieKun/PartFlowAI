import uuid
from datetime import datetime, timezone
from sqlalchemy import Column, String, DateTime, Text, Enum as SAEnum, Integer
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

    # RFQ package / commercial context (MVP: single commercial envelope per request)
    rfq_number = Column(String(50), nullable=True)
    requester = Column(String(200), nullable=True)
    buyer = Column(String(200), nullable=True)
    project = Column(String(200), nullable=True)
    currency = Column(String(10), nullable=False, default="USD")
    incoterms = Column(String(50), nullable=True)
    payment_terms = Column(String(100), nullable=True)
    quote_validity_days = Column(Integer, nullable=True)
    notes = Column(Text, nullable=True)

    requirements = relationship("Requirement", back_populates="sourcing_request", cascade="all, delete-orphan")
    suppliers = relationship("Supplier", back_populates="sourcing_request", cascade="all, delete-orphan")
    rfqs = relationship("RFQ", back_populates="sourcing_request", cascade="all, delete-orphan")
    recommendations = relationship("Recommendation", back_populates="sourcing_request", cascade="all, delete-orphan")
    purchase_orders = relationship("PurchaseOrder", back_populates="sourcing_request", cascade="all, delete-orphan")
    attachments = relationship("Attachment", back_populates="sourcing_request", cascade="all, delete-orphan")
    exceptions = relationship("TechnicalException", back_populates="sourcing_request", cascade="all, delete-orphan")
    awards = relationship("Award", back_populates="sourcing_request", cascade="all, delete-orphan")
    audit_events = relationship("AuditEvent", back_populates="sourcing_request", cascade="all, delete-orphan")
