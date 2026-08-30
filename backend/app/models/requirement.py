import uuid
from sqlalchemy import Column, String, Integer, Text, ForeignKey, JSON
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from app.database import Base


class Requirement(Base):
    __tablename__ = "requirements"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    sourcing_request_id = Column(
        UUID(as_uuid=True), ForeignKey("sourcing_requests.id", ondelete="CASCADE"), nullable=False
    )
    item = Column(String(500), nullable=False)
    quantity = Column(Integer, nullable=False)
    specifications = Column(JSON, nullable=True, default=dict)
    constraints = Column(JSON, nullable=True, default=dict)

    sourcing_request = relationship("SourcingRequest", back_populates="requirements")
