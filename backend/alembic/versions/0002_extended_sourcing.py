"""create extended sourcing schema

Adds BOM line fields, supplier ASL fields, RFQ outreach tracking, quote
commercial envelope, quote line items with provenance, technical exceptions,
awards, audit events, and attachments.

Revision ID: 0002_extended_sourcing
Revises: 0001_initial_schema
Create Date: 2026-09-14
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = "0002_extended_sourcing"
down_revision: Union[str, None] = "0001_initial_schema"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    uuid_type = postgresql.UUID(as_uuid=True)
    json_type = postgresql.JSONB()

    # --- sourcing_requests: RFQ package commercial fields ---
    op.add_column("sourcing_requests", sa.Column("rfq_number", sa.String(50)))
    op.add_column("sourcing_requests", sa.Column("requester", sa.String(200)))
    op.add_column("sourcing_requests", sa.Column("buyer", sa.String(200)))
    op.add_column("sourcing_requests", sa.Column("project", sa.String(200)))
    op.add_column("sourcing_requests", sa.Column("currency", sa.String(10), nullable=False, server_default="USD"))
    op.add_column("sourcing_requests", sa.Column("incoterms", sa.String(50)))
    op.add_column("sourcing_requests", sa.Column("payment_terms", sa.String(100)))
    op.add_column("sourcing_requests", sa.Column("quote_validity_days", sa.Integer()))
    op.add_column("sourcing_requests", sa.Column("notes", sa.Text()))

    # --- requirements: BOM line fields ---
    op.add_column("requirements", sa.Column("part_number", sa.String(100)))
    op.add_column("requirements", sa.Column("revision", sa.String(20)))
    op.add_column("requirements", sa.Column("material", sa.String(200)))
    op.add_column("requirements", sa.Column("process", sa.String(200)))
    op.add_column("requirements", sa.Column("required_date", sa.String(100)))
    op.add_column("requirements", sa.Column("drawing_reference", sa.String(500)))
    op.add_column("requirements", sa.Column("line_number", sa.Integer()))
    op.add_column("requirements", sa.Column("extraction_confidence", sa.String(20)))
    op.add_column("requirements", sa.Column("provenance", sa.String(20), server_default="ai_extracted"))

    # --- suppliers: ASL/profile fields ---
    op.add_column("suppliers", sa.Column("contact_person", sa.String(200)))
    op.add_column("suppliers", sa.Column("contact_email", sa.String(200)))
    op.add_column("suppliers", sa.Column("materials", json_type))
    op.add_column("suppliers", sa.Column("moq", sa.Integer()))
    op.add_column("suppliers", sa.Column("typical_lead_time", sa.String(100)))
    op.add_column("suppliers", sa.Column("approved", sa.Boolean()))
    op.add_column("suppliers", sa.Column("buyer_notes", sa.Text()))
    op.add_column("suppliers", sa.Column("relevance", sa.String(500)))
    op.add_column("suppliers", sa.Column("selected", sa.Boolean(), nullable=False, server_default=sa.true()))

    # --- rfqs: outreach tracking ---
    op.add_column("rfqs", sa.Column("response_due_date", sa.DateTime(timezone=True)))
    op.add_column("rfqs", sa.Column("last_communication_at", sa.DateTime(timezone=True)))
    op.add_column("rfqs", sa.Column("follow_up_count", sa.Integer(), nullable=False, server_default="0"))
    op.add_column("rfqs", sa.Column("opened_at", sa.DateTime(timezone=True)))
    op.add_column("rfqs", sa.Column("declined_at", sa.DateTime(timezone=True)))
    op.add_column("rfqs", sa.Column("response_channel", sa.String(50)))
    op.add_column("rfqs", sa.Column("tracking_token", sa.String(100)))
    op.create_unique_constraint("uq_rfqs_tracking_token", "rfqs", ["tracking_token"])
    op.create_index("ix_rfqs_tracking_token", "rfqs", ["tracking_token"])

    # --- quotes: commercial envelope ---
    op.add_column("quotes", sa.Column("quote_number", sa.String(100)))
    op.add_column("quotes", sa.Column("quote_date", sa.DateTime(timezone=True)))
    op.add_column("quotes", sa.Column("valid_until", sa.DateTime(timezone=True)))
    op.add_column("quotes", sa.Column("currency", sa.String(10)))
    op.add_column("quotes", sa.Column("incoterms", sa.String(50)))
    op.add_column("quotes", sa.Column("nre", sa.Numeric(12, 2)))
    op.add_column("quotes", sa.Column("tooling", sa.Numeric(12, 2)))
    op.add_column("quotes", sa.Column("setup_fee", sa.Numeric(12, 2)))
    op.add_column("quotes", sa.Column("freight", sa.Numeric(12, 2)))
    op.add_column("quotes", sa.Column("mpq", sa.Integer()))
    op.add_column("quotes", sa.Column("ncnr", sa.Boolean()))
    op.add_column("quotes", sa.Column("ingestion_mode", sa.String(20), server_default="manual"))

    # --- quote_line_items ---
    op.create_table(
        "quote_line_items",
        sa.Column("id", uuid_type, primary_key=True),
        sa.Column("quote_id", uuid_type, sa.ForeignKey("quotes.id", ondelete="CASCADE"), nullable=False),
        sa.Column("requirement_id", uuid_type, sa.ForeignKey("requirements.id", ondelete="SET NULL")),
        sa.Column("supplier_part_name", sa.String(500)),
        sa.Column("match_status", sa.String(20), nullable=False, server_default="unmatched"),
        sa.Column("match_confidence", sa.Integer()),
        sa.Column("match_method", sa.String(30)),
        sa.Column("quantity", sa.Integer()),
        sa.Column("unit_price", sa.Numeric(14, 4)),
        sa.Column("currency", sa.String(10)),
        sa.Column("lead_time", sa.String(100)),
        sa.Column("moq", sa.Integer()),
        sa.Column("extraction_confidence", sa.String(20)),
        sa.Column("needs_review", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("confirmed", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("source_snippet", sa.Text()),
        sa.Column("technical_status", sa.String(20)),
        sa.Column("deviations", json_type),
        sa.Column("price_breaks", json_type),
    )
    op.create_index("ix_quote_line_items_quote_id", "quote_line_items", ["quote_id"])
    op.create_index("ix_quote_line_items_requirement_id", "quote_line_items", ["requirement_id"])

    # --- technical_exceptions ---
    op.create_table(
        "technical_exceptions",
        sa.Column("id", uuid_type, primary_key=True),
        sa.Column("sourcing_request_id", uuid_type, sa.ForeignKey("sourcing_requests.id", ondelete="CASCADE"), nullable=False),
        sa.Column("quote_line_item_id", uuid_type, sa.ForeignKey("quote_line_items.id", ondelete="CASCADE")),
        sa.Column("requirement_id", uuid_type, sa.ForeignKey("requirements.id", ondelete="SET NULL")),
        sa.Column("exception_number", sa.String(20)),
        sa.Column("field", sa.String(100)),
        sa.Column("required_value", sa.String(500)),
        sa.Column("quoted_value", sa.String(500)),
        sa.Column("supplier_note", sa.Text()),
        sa.Column("severity", sa.String(20), nullable=False, server_default="warning"),
        sa.Column("status", sa.String(30), nullable=False, server_default="awaiting_review"),
        sa.Column("reviewer", sa.String(200)),
        sa.Column("decision_comment", sa.Text()),
        sa.Column("decided_at", sa.DateTime(timezone=True)),
        sa.Column("created_at", sa.DateTime(timezone=True)),
    )
    op.create_index("ix_technical_exceptions_sr", "technical_exceptions", ["sourcing_request_id"])

    # --- awards ---
    op.create_table(
        "awards",
        sa.Column("id", uuid_type, primary_key=True),
        sa.Column("sourcing_request_id", uuid_type, sa.ForeignKey("sourcing_requests.id", ondelete="CASCADE"), nullable=False),
        sa.Column("recommendation_id", uuid_type, sa.ForeignKey("recommendations.id", ondelete="SET NULL")),
        sa.Column("supplier_id", uuid_type, sa.ForeignKey("suppliers.id", ondelete="CASCADE"), nullable=False),
        sa.Column("awarded_lines", json_type),
        sa.Column("normalized_total_cost", sa.Numeric(14, 2)),
        sa.Column("currency", sa.String(10)),
        sa.Column("rationale", sa.Text()),
        sa.Column("approver", sa.String(200)),
        sa.Column("approved_at", sa.DateTime(timezone=True)),
        sa.Column("exceptions_snapshot", json_type),
    )

    # --- audit_events ---
    op.create_table(
        "audit_events",
        sa.Column("id", uuid_type, primary_key=True),
        sa.Column("sourcing_request_id", uuid_type, sa.ForeignKey("sourcing_requests.id", ondelete="CASCADE"), nullable=False),
        sa.Column("event_type", sa.String(50), nullable=False),
        sa.Column("description", sa.Text()),
        sa.Column("actor", sa.String(200), server_default="buyer"),
        sa.Column("payload", json_type),
        sa.Column("created_at", sa.DateTime(timezone=True)),
    )
    op.create_index("ix_audit_events_sr", "audit_events", ["sourcing_request_id"])

    # --- attachments ---
    op.create_table(
        "attachments",
        sa.Column("id", uuid_type, primary_key=True),
        sa.Column("sourcing_request_id", uuid_type, sa.ForeignKey("sourcing_requests.id", ondelete="CASCADE"), nullable=False),
        sa.Column("requirement_id", uuid_type, sa.ForeignKey("requirements.id", ondelete="SET NULL")),
        sa.Column("filename", sa.String(500), nullable=False),
        sa.Column("file_type", sa.String(20)),
        sa.Column("match_status", sa.String(20), nullable=False, server_default="unmatched"),
        sa.Column("match_confidence", sa.Integer()),
        sa.Column("match_reason", sa.String(500)),
        sa.Column("uploaded_at", sa.DateTime(timezone=True)),
    )


def downgrade() -> None:
    op.drop_table("attachments")
    op.drop_table("audit_events")
    op.drop_table("awards")
    op.drop_table("technical_exceptions")
    op.drop_table("quote_line_items")
    for col in ("ingestion_mode", "ncnr", "mpq", "freight", "setup_fee", "tooling", "nre", "incoterms", "currency", "valid_until", "quote_date", "quote_number"):
        op.drop_column("quotes", col)
    op.drop_index("ix_rfqs_tracking_token", table_name="rfqs")
    op.drop_constraint("uq_rfqs_tracking_token", "rfqs", type_="unique")
    for col in ("tracking_token", "response_channel", "declined_at", "opened_at", "follow_up_count", "last_communication_at", "response_due_date"):
        op.drop_column("rfqs", col)
    for col in ("selected", "relevance", "buyer_notes", "approved", "typical_lead_time", "moq", "materials", "contact_email", "contact_person"):
        op.drop_column("suppliers", col)
    for col in ("provenance", "extraction_confidence", "line_number", "drawing_reference", "required_date", "process", "material", "revision", "part_number"):
        op.drop_column("requirements", col)
    for col in ("notes", "quote_validity_days", "payment_terms", "incoterms", "currency", "project", "buyer", "requester", "rfq_number"):
        op.drop_column("sourcing_requests", col)
