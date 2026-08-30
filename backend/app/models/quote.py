import uuid
from sqlalchemy import Column, String, Numeric, Integer, ForeignKey, JSON
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from app.database import Base


class Quote(Base):
    __tablename__ = "quotes"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    supplier_response_id = Column(
        UUID(as_uuid=True), ForeignKey("supplier_responses.id", ondelete="CASCADE"), nullable=False
    )
    unit_price = Column(Numeric(12, 2), nullable=True)
    total_price = Column(Numeric(12, 2), nullable=True)
    moq = Column(Integer, nullable=True)
    lead_time = Column(String(100), nullable=True)
    payment_terms = Column(String(100), nullable=True)
    shipping = Column(String(200), nullable=True)
    spec_compliance = Column(JSON, nullable=True, default=dict)  # {item: "compliant"|"partial"|"non_compliant"|"not_specified"}
    notes = Column(JSON, nullable=True, default=list)

    supplier_response = relationship("SupplierResponse", back_populates="quote")
