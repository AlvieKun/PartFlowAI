import uuid
from sqlalchemy import Column, String, Text, JSON, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from app.database import Base


class Supplier(Base):
    __tablename__ = "suppliers"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    sourcing_request_id = Column(
        UUID(as_uuid=True), ForeignKey("sourcing_requests.id", ondelete="CASCADE"), nullable=True
    )
    name = Column(String(500), nullable=False)
    location = Column(String(200), nullable=True)
    capabilities = Column(JSON, nullable=True, default=list)
    certifications = Column(JSON, nullable=True, default=list)
    contact = Column(JSON, nullable=True, default=dict)
    is_demo = Column(String(10), nullable=False, default="built")  # built, demo, coming_later

    sourcing_request = relationship("SourcingRequest", back_populates="suppliers")
