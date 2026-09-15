import uuid
from datetime import datetime, timezone
from sqlalchemy import Column, String, Numeric, Integer, ForeignKey, JSON, Boolean, DateTime, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from app.database import Base


class Quote(Base):
    __tablename__ = "quotes"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    supplier_response_id = Column(
        UUID(as_uuid=True), ForeignKey("supplier_responses.id", ondelete="CASCADE"), nullable=False
    )
    # Header-level legacy fields (kept so existing code keeps working)
    unit_price = Column(Numeric(12, 2), nullable=True)
    total_price = Column(Numeric(12, 2), nullable=True)
    moq = Column(Integer, nullable=True)
    lead_time = Column(String(100), nullable=True)
    payment_terms = Column(String(100), nullable=True)
    shipping = Column(String(200), nullable=True)
    spec_compliance = Column(JSON, nullable=True, default=dict)
    notes = Column(JSON, nullable=True, default=list)

    # Commercial envelope extracted from the quote document
    quote_number = Column(String(100), nullable=True)
    quote_date = Column(DateTime(timezone=True), nullable=True)
    valid_until = Column(DateTime(timezone=True), nullable=True)
    currency = Column(String(10), nullable=True)
    incoterms = Column(String(50), nullable=True)
    nre = Column(Numeric(12, 2), nullable=True)
    tooling = Column(Numeric(12, 2), nullable=True)
    setup_fee = Column(Numeric(12, 2), nullable=True)
    freight = Column(Numeric(12, 2), nullable=True)
    mpq = Column(Integer, nullable=True)
    ncnr = Column(Boolean, nullable=True)  # Non-Cancelable Non-Returnable flagged?
    ingestion_mode = Column(String(20), nullable=True, default="manual")  # manual/demo/email
    line_items = relationship("QuoteLineItem", back_populates="quote", cascade="all, delete-orphan")
    supplier_response = relationship("SupplierResponse", back_populates="quote")


class QuoteLineItem(Base):
    """One supplier-quoted line matched to a BOM requirement.

    Commercial values carry provenance so the buyer can audit every extracted
    number back to the source response. `confirmed_*` fields hold the final
    buyer-confirmed value; `unit_price` remains the raw extracted value.
    """

    __tablename__ = "quote_line_items"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    quote_id = Column(
        UUID(as_uuid=True), ForeignKey("quotes.id", ondelete="CASCADE"), nullable=False
    )
    requirement_id = Column(
        UUID(as_uuid=True), ForeignKey("requirements.id", ondelete="SET NULL"), nullable=True
    )
    # Supplier's own identifier for this line
    supplier_part_name = Column(String(500), nullable=True)
    match_status = Column(String(20), nullable=False, default="unmatched")  # matched / possible / unmatched
    match_confidence = Column(Integer, nullable=True)  # 0-100
    match_method = Column(String(30), nullable=True)  # part_number / drawing / semantic / manual
    quantity = Column(Integer, nullable=True)
    unit_price = Column(Numeric(14, 4), nullable=True)
    currency = Column(String(10), nullable=True)
    lead_time = Column(String(100), nullable=True)
    moq = Column(Integer, nullable=True)
    # Extracted vs confirmed provenance chain
    extraction_confidence = Column(String(20), nullable=True)  # high/medium/low
    needs_review = Column(Boolean, nullable=False, default=False)
    confirmed = Column(Boolean, nullable=False, default=False)
    source_snippet = Column(Text, nullable=True)  # evidence: exact source text fragment
    # Technical comparison payload per line
    technical_status = Column(String(20), nullable=True)  # pass / warning / fail / insufficient_info
    deviations = Column(JSON, nullable=True, default=list)  # [{field, required, quoted, note}]
    price_breaks = Column(JSON, nullable=True, default=list)  # [{qty, unit_price}]
    exceptions = relationship("TechnicalException", back_populates="quote_line_item")
    requirement = relationship("Requirement")
    quote = relationship("Quote", back_populates="line_items")


class TechnicalException(Base):
    """Engineering exception review for a quoted deviation."""

    __tablename__ = "technical_exceptions"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    sourcing_request_id = Column(
        UUID(as_uuid=True), ForeignKey("sourcing_requests.id", ondelete="CASCADE"), nullable=False
    )
    quote_line_item_id = Column(
        UUID(as_uuid=True), ForeignKey("quote_line_items.id", ondelete="CASCADE"), nullable=True
    )
    requirement_id = Column(
        UUID(as_uuid=True), ForeignKey("requirements.id", ondelete="SET NULL"), nullable=True
    )
    exception_number = Column(String(20), nullable=True)  # EX-104 style
    field = Column(String(100), nullable=True)  # material / tolerance / finish ...
    required_value = Column(String(500), nullable=True)
    quoted_value = Column(String(500), nullable=True)
    supplier_note = Column(Text, nullable=True)
    severity = Column(String(20), nullable=False, default="warning")  # warning / fail
    status = Column(String(30), nullable=False, default="awaiting_review")  # awaiting_review / approved / rejected / clarification_requested
    reviewer = Column(String(200), nullable=True)
    decision_comment = Column(Text, nullable=True)
    decided_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))

    sourcing_request = relationship("SourcingRequest", back_populates="exceptions")
    quote_line_item = relationship("QuoteLineItem", back_populates="exceptions")


class Award(Base):
    """The authoritative human-approved sourcing decision."""

    __tablename__ = "awards"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    sourcing_request_id = Column(
        UUID(as_uuid=True), ForeignKey("sourcing_requests.id", ondelete="CASCADE"), nullable=False
    )
    recommendation_id = Column(
        UUID(as_uuid=True), ForeignKey("recommendations.id", ondelete="SET NULL"), nullable=True
    )
    supplier_id = Column(
        UUID(as_uuid=True), ForeignKey("suppliers.id", ondelete="CASCADE"), nullable=False
    )
    awarded_lines = Column(JSON, nullable=True, default=list)  # [{requirement_id, quantity, unit_price}]
    normalized_total_cost = Column(Numeric(14, 2), nullable=True)
    currency = Column(String(10), nullable=True)
    rationale = Column(Text, nullable=True)
    approver = Column(String(200), nullable=True)
    approved_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    exceptions_snapshot = Column(JSON, nullable=True, default=list)

    sourcing_request = relationship("SourcingRequest", back_populates="awards")
    supplier = relationship("Supplier")


class AuditEvent(Base):
    """Chronological audit trail of consequential actions on a sourcing request."""

    __tablename__ = "audit_events"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    sourcing_request_id = Column(
        UUID(as_uuid=True), ForeignKey("sourcing_requests.id", ondelete="CASCADE"), nullable=False
    )
    event_type = Column(String(50), nullable=False)  # bom_uploaded / quote_received / exception_approved ...
    description = Column(Text, nullable=True)
    actor = Column(String(200), nullable=True, default="buyer")
    payload = Column(JSON, nullable=True, default=dict)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))

    sourcing_request = relationship("SourcingRequest", back_populates="audit_events")


class Attachment(Base):
    """Uploaded drawing/specification/BOM files with BOM-line matching state."""

    __tablename__ = "attachments"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    sourcing_request_id = Column(
        UUID(as_uuid=True), ForeignKey("sourcing_requests.id", ondelete="CASCADE"), nullable=False
    )
    requirement_id = Column(
        UUID(as_uuid=True), ForeignKey("requirements.id", ondelete="SET NULL"), nullable=True
    )
    filename = Column(String(500), nullable=False)
    file_type = Column(String(20), nullable=True)  # pdf / drawing / bom / other
    match_status = Column(String(20), nullable=False, default="unmatched")  # matched / possible / unmatched
    match_confidence = Column(Integer, nullable=True)
    match_reason = Column(String(500), nullable=True)
    uploaded_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))

    sourcing_request = relationship("SourcingRequest", back_populates="attachments")
