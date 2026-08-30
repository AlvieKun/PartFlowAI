"""create initial PartFlow schema

Revision ID: 0001_initial_schema
Revises:
Create Date: 2026-08-29
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = "0001_initial_schema"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    sourcing_status = sa.Enum(
        "draft", "requirements_extracted", "suppliers_found", "rfqs_sent",
        "responses_received", "quotes_normalized", "bids_leveled",
        "recommendation_ready", "approved", "po_drafted", "completed",
        name="sourcing_status",
    )
    uuid_type = postgresql.UUID(as_uuid=True)
    json_type = postgresql.JSONB()

    op.create_table(
        "sourcing_requests",
        sa.Column("id", uuid_type, primary_key=True),
        sa.Column("title", sa.String(500), nullable=False),
        sa.Column("description", sa.Text()),
        sa.Column("status", sa.String(50), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True)),
        sa.Column("updated_at", sa.DateTime(timezone=True)),
        sa.Column("required_date", sa.String(100)),
        sa.Column("ai_timeline", sa.Text()),
    )
    op.create_table(
        "suppliers",
        sa.Column("id", uuid_type, primary_key=True),
        sa.Column("sourcing_request_id", uuid_type, sa.ForeignKey("sourcing_requests.id", ondelete="CASCADE")),
        sa.Column("name", sa.String(500), nullable=False),
        sa.Column("location", sa.String(200)),
        sa.Column("capabilities", json_type),
        sa.Column("certifications", json_type),
        sa.Column("contact", json_type),
        sa.Column("is_demo", sa.String(10), nullable=False, server_default="built"),
    )
    op.create_table(
        "requirements",
        sa.Column("id", uuid_type, primary_key=True),
        sa.Column("sourcing_request_id", uuid_type, sa.ForeignKey("sourcing_requests.id", ondelete="CASCADE"), nullable=False),
        sa.Column("item", sa.String(500), nullable=False), sa.Column("quantity", sa.Integer(), nullable=False),
        sa.Column("specifications", json_type), sa.Column("constraints", json_type),
    )
    op.create_table(
        "rfqs",
        sa.Column("id", uuid_type, primary_key=True),
        sa.Column("sourcing_request_id", uuid_type, sa.ForeignKey("sourcing_requests.id", ondelete="CASCADE"), nullable=False),
        sa.Column("supplier_id", uuid_type, sa.ForeignKey("suppliers.id", ondelete="CASCADE"), nullable=False),
        sa.Column("status", sa.String(50), nullable=False), sa.Column("subject", sa.String(500)),
        sa.Column("message_body", sa.Text()), sa.Column("sent_at", sa.DateTime(timezone=True)),
        sa.Column("created_at", sa.DateTime(timezone=True)),
    )
    op.create_table(
        "supplier_responses",
        sa.Column("id", uuid_type, primary_key=True),
        sa.Column("rfq_id", uuid_type, sa.ForeignKey("rfqs.id", ondelete="CASCADE"), nullable=False),
        sa.Column("raw_document", sa.Text()), sa.Column("raw_document_name", sa.String(500)),
        sa.Column("status", sa.String(50), nullable=False), sa.Column("received_at", sa.DateTime(timezone=True)),
        sa.Column("extracted_data", json_type),
    )
    op.create_table(
        "quotes",
        sa.Column("id", uuid_type, primary_key=True),
        sa.Column("supplier_response_id", uuid_type, sa.ForeignKey("supplier_responses.id", ondelete="CASCADE"), nullable=False),
        sa.Column("unit_price", sa.Numeric(12, 2)), sa.Column("total_price", sa.Numeric(12, 2)),
        sa.Column("moq", sa.Integer()), sa.Column("lead_time", sa.String(100)),
        sa.Column("payment_terms", sa.String(100)), sa.Column("shipping", sa.String(200)),
        sa.Column("spec_compliance", json_type), sa.Column("notes", json_type),
    )
    op.create_table(
        "recommendations",
        sa.Column("id", uuid_type, primary_key=True),
        sa.Column("sourcing_request_id", uuid_type, sa.ForeignKey("sourcing_requests.id", ondelete="CASCADE"), nullable=False),
        sa.Column("supplier_id", uuid_type, sa.ForeignKey("suppliers.id", ondelete="CASCADE"), nullable=False),
        sa.Column("reasoning", sa.Text()), sa.Column("risks", json_type),
        sa.Column("status", sa.String(50), nullable=False), sa.Column("created_at", sa.DateTime(timezone=True)),
    )
    op.create_table(
        "purchase_orders",
        sa.Column("id", uuid_type, primary_key=True),
        sa.Column("sourcing_request_id", uuid_type, sa.ForeignKey("sourcing_requests.id", ondelete="CASCADE"), nullable=False),
        sa.Column("supplier_id", uuid_type, sa.ForeignKey("suppliers.id", ondelete="CASCADE"), nullable=False),
        sa.Column("items", json_type), sa.Column("subtotal", sa.Numeric(12, 2)),
        sa.Column("delivery", sa.String(200)), sa.Column("terms", sa.String(200)),
        sa.Column("status", sa.String(50), nullable=False), sa.Column("created_at", sa.DateTime(timezone=True)),
    )


def downgrade() -> None:
    for table in ("purchase_orders", "recommendations", "quotes", "supplier_responses", "rfqs", "requirements", "suppliers", "sourcing_requests"):
        op.drop_table(table)
    sa.Enum(name="sourcing_status").drop(op.get_bind(), checkfirst=True)
