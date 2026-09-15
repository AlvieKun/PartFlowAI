"""Connections / integrations service.

MVP scope: a provider registry describing what Emmet can connect to, honest
connection states (nothing pretends to be connected), clearly-labelled demo
fixtures for the email → workflow ingestion path, notification payload
builders for Slack/Teams, and an RFC 5545 calendar generator.

Real OAuth (Gmail/Outlook/Drive/OneDrive/Slack/Teams/Calendar) is a P2
integration: credentials are not configured, so every OAuth provider reports
"not_configured" rather than faking a live connection.
"""

from __future__ import annotations

import csv
import io
import json
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from typing import Any, Optional

from app.config import get_settings


# ---------------------------------------------------------------------------
# Provider registry
# ---------------------------------------------------------------------------

@dataclass
class Capability:
    key: str
    label: str
    enabled: bool  # True when the capability is implemented in this MVP


@dataclass
class Provider:
    key: str
    name: str
    vendor: str
    category: str  # email / files / spreadsheets / chat / calendar
    # Flows: "import" (external → Emmet), "export" (Emmet → external),
    # "notify" (Emmet → external notifications), "draft" (drafting + human send)
    flows: list[str]
    capabilities: list[Capability]
    auth: str  # oauth / file / bot
    configured: bool  # credentials present in the environment
    data_in: list[str]  # what flows INTO Emmet
    data_out: list[str]  # what flows OUT of Emmet
    setup_url: Optional[str] = None


def _email_capabilities() -> list[Capability]:
    return [
        Capability("import_rfqs", "Import RFQ request emails", True),
        Capability("detect_responses", "Detect supplier responses", True),
        Capability("import_attachments", "Import attachments into the quote workflow", True),
        Capability("associate_messages", "Associate messages with RFQs", True),
        Capability("draft_rfq_emails", "Draft RFQ emails (human sends)", True),
        Capability("draft_followups", "Draft supplier follow-ups (human sends)", True),
        Capability("send_email", "Send email directly", False),  # intentionally OFF: no autonomous sending
    ]


def _drive_capabilities() -> list[Capability]:
    return [
        Capability("import_boms", "Import BOMs", True),
        Capability("import_drawings", "Import drawings & specifications", True),
        Capability("import_quotes", "Import quote files", True),
        Capability("provenance", "Retain source provenance", True),
        Capability("open_original", "Open original source document", True),
        Capability("sync_folders", "Continuous folder synchronization", False),  # explicitly out of MVP scope
    ]


def _excel_capabilities() -> list[Capability]:
    return [
        Capability("import_bom", "Import BOM (CSV/XLSX)", True),
        Capability("import_quotes", "Import supplier quotes (CSV/XLSX)", True),
        Capability("column_mapping", "Column mapping with preview", True),
        Capability("export_bom", "Export BOM", True),
        Capability("export_bid_leveling", "Export bid leveling", True),
        Capability("export_normalized", "Export normalized quotes", True),
        Capability("export_award", "Export award comparison", True),
    ]


def _chat_capabilities() -> list[Capability]:
    return [
        Capability("response_notifications", "New supplier response notifications", True),
        Capability("exception_notifications", "Technical exception notifications", True),
        Capability("approval_notifications", "Approval / recommendation notifications", True),
        Capability("deep_links", "Deep links into Emmet workspaces", True),
    ]


def _calendar_capabilities() -> list[Capability]:
    return [
        Capability("quote_deadlines", "Quote deadline events", True),
        Capability("followup_events", "Supplier follow-up events", True),
        Capability("review_deadlines", "Technical review deadlines", True),
        Capability("delivery_milestones", "Delivery milestone events", True),
        Capability("two_way_sync", "Two-way calendar sync", False),  # out of MVP scope
    ]


def _configured(provider_key: str) -> bool:
    settings = get_settings()
    return bool(getattr(settings, f"{provider_key.upper()}_CLIENT_ID", "") or "")


PROVIDERS: dict[str, Provider] = {
    p.key: p for p in [
        Provider(
            key="gmail", name="Gmail", vendor="Google Workspace", category="email",
            flows=["import", "draft"], auth="oauth", configured=False,
            capabilities=_email_capabilities(),
            data_in=["RFQ request emails", "Supplier responses", "Quote attachments"],
            data_out=["Draft RFQ emails", "Draft follow-ups (reviewed, human-sent)"],
        ),
        Provider(
            key="outlook", name="Outlook", vendor="Microsoft 365", category="email",
            flows=["import", "draft"], auth="oauth", configured=False,
            capabilities=_email_capabilities(),
            data_in=["RFQ request emails", "Supplier responses", "Quote attachments"],
            data_out=["Draft RFQ emails", "Draft follow-ups (reviewed, human-sent)"],
        ),
        Provider(
            key="excel", name="Excel", vendor="Microsoft 365", category="spreadsheets",
            flows=["import", "export"], auth="file", configured=True,  # file workflow — always available
            capabilities=_excel_capabilities(),
            data_in=["BOM spreadsheets", "Supplier quote spreadsheets"],
            data_out=["BOM export", "Bid leveling export", "Normalized quote export", "Award comparison"],
        ),
        Provider(
            key="google_drive", name="Google Drive", vendor="Google Workspace", category="files",
            flows=["import"], auth="oauth", configured=False,
            capabilities=_drive_capabilities(),
            data_in=["BOMs", "Drawings", "Specifications", "Quote files"],
            data_out=[],
        ),
        Provider(
            key="onedrive", name="OneDrive", vendor="Microsoft 365", category="files",
            flows=["import"], auth="oauth", configured=False,
            capabilities=_drive_capabilities(),
            data_in=["BOMs", "Drawings", "Specifications", "Quote files"],
            data_out=[],
        ),
        Provider(
            key="slack", name="Slack", vendor="Salesforce", category="chat",
            flows=["notify"], auth="bot", configured=False,
            capabilities=_chat_capabilities(),
            data_in=[],
            data_out=["Supplier response alerts", "Technical exception alerts", "Approval requests", "Deep links"],
        ),
        Provider(
            key="teams", name="Microsoft Teams", vendor="Microsoft 365", category="chat",
            flows=["notify"], auth="bot", configured=False,
            capabilities=_chat_capabilities(),
            data_in=[],
            data_out=["Supplier response alerts", "Technical exception alerts", "Approval requests", "Deep links"],
        ),
        Provider(
            key="gcal", name="Google Calendar", vendor="Google Workspace", category="calendar",
            flows=["export"], auth="oauth", configured=False,
            capabilities=_calendar_capabilities(),
            data_in=[],
            data_out=["Quote deadlines", "Follow-up reminders", "Engineering review deadlines", "Delivery milestones"],
        ),
        Provider(
            key="mcal", name="Microsoft Calendar", vendor="Microsoft 365", category="calendar",
            flows=["export"], auth="oauth", configured=False,
            capabilities=_calendar_capabilities(),
            data_in=[],
            data_out=["Quote deadlines", "Follow-up reminders", "Engineering review deadlines", "Delivery milestones"],
        ),
    ]
}


def get_provider(key: str) -> Optional[Provider]:
    return PROVIDERS.get(key)


def connection_status(provider: Provider) -> str:
    """Honest states only: file workflows are connected; OAuth providers are
    not connected until real credentials + OAuth flow exist."""
    if provider.auth == "file":
        return "connected"
    return "not_connected"


def list_connections() -> dict:
    connections = []
    for provider in PROVIDERS.values():
        connections.append({
            "key": provider.key,
            "name": provider.name,
            "vendor": provider.vendor,
            "category": provider.category,
            "flows": provider.flows,
            "auth": provider.auth,
            "status": connection_status(provider),
            "configured": provider.configured,
            "capabilities": [{"key": c.key, "label": c.label, "enabled": c.enabled} for c in provider.capabilities],
            "data_in": provider.data_in,
            "data_out": provider.data_out,
        })
    return {
        "connections": connections,
        "summary": {
            "connected": sum(1 for c in connections if c["status"] == "connected"),
            "not_connected": sum(1 for c in connections if c["status"] == "not_connected"),
            "needs_attention": 0,  # no expiring tokens exist yet in the MVP
        },
        "disclaimer": (
            "OAuth providers are not connected in this environment — connecting requires server-side "
            "credentials and OAuth consent. File-based capabilities (Excel import/export) are available now. "
            "Demo fixtures are clearly labelled and never presented as real external data."
        ),
    }


# ---------------------------------------------------------------------------
# Demo fixtures — clearly labelled, deterministic, feed the REAL workflow
# ---------------------------------------------------------------------------

DEMO_EMAILS = [
    {
        "id": "demo-msg-001",
        "from_name": "John Smith",
        "from_email": "j.smith@acme-mfg.example.com",
        "subject": "RFQ-1042 - CNC Parts — quote attached",
        "date": (datetime.now(timezone.utc) - timedelta(hours=1)).isoformat(),
        "kind": "supplier_response",
        "rfq_hint": "RFQ-1042",
        "supplier_hint": "Acme Manufacturing",
        "preview": "Please find our quotation for the CNC parts package attached. Pricing valid 30 days.",
        "attachments": ["Quote.xlsx", "TechnicalResponse.pdf"],
        "fixture": True,
    },
    {
        "id": "demo-msg-002",
        "from_name": "Maria Garcia",
        "from_email": "m.garcia@precision-turn.example.com",
        "subject": "Re: RFQ-1042 - CNC Parts — clarification",
        "date": (datetime.now(timezone.utc) - timedelta(days=1)).isoformat(),
        "kind": "supplier_response",
        "rfq_hint": "RFQ-1042",
        "supplier_hint": "Precision Turnings",
        "preview": "Two of the lines need revised drawings before we can quote. Sending partial pricing.",
        "attachments": ["PartialQuote.csv"],
        "fixture": True,
    },
    {
        "id": "demo-msg-003",
        "from_name": "Project Falcon",
        "from_email": "pm@falcon-project.example.com",
        "subject": "Supplier quote for Project Falcon",
        "date": (datetime.now(timezone.utc) - timedelta(days=2)).isoformat(),
        "kind": "rfq_request",
        "rfq_hint": None,
        "supplier_hint": None,
        "preview": "Attached is the BOM and requirements package for the Falcon control housing resourcing.",
        "attachments": ["Falcon_BOM.xlsx", "Requirements.pdf"],
        "fixture": True,
    },
]

DEMO_DRIVE_FILES = [
    {
        "id": "demo-file-001",
        "name": "DWG-4471-B.pdf",
        "kind": "drawing",
        "size": "412 KB",
        "modified": (datetime.now(timezone.utc) - timedelta(days=3)).isoformat(),
        "match_hint": "BRKT-101",
        "fixture": True,
    },
    {
        "id": "demo-file-002",
        "name": "DWG-4472-B.pdf",
        "kind": "drawing",
        "size": "398 KB",
        "modified": (datetime.now(timezone.utc) - timedelta(days=3)).isoformat(),
        "match_hint": "BRKT-102",
        "fixture": True,
    },
    {
        "id": "demo-file-003",
        "name": "Falcon_BOM.xlsx",
        "kind": "bom",
        "size": "54 KB",
        "modified": (datetime.now(timezone.utc) - timedelta(days=1)).isoformat(),
        "match_hint": None,
        "fixture": True,
    },
    {
        "id": "demo-file-004",
        "name": "SupplierQuote_Acme.xlsx",
        "kind": "quote",
        "size": "31 KB",
        "modified": (datetime.now(timezone.utc) - timedelta(hours=5)).isoformat(),
        "match_hint": None,
        "fixture": True,
    },
]

# A demo supplier response body in the exact format the existing ingestion
# pipeline parses — importing this email exercises the real quote extraction.
DEMO_RESPONSE_BODY = """ACME MANUFACTURING
Quotation Reference: AM-Q-1042-77 | Date: 2026-09-14
Valid until: 2026-10-14 (30 days)

Currency: USD | Incoterms: FCA Rotterdam | Payment: Net 30

Item: Housing Body Upper
  Material: Aluminium 6061-T6
  Unit price: $14.90
  Qty: 250 | MOQ: 250 | Lead time: 20 days
  Tolerance: ±0.05mm

Item: Housing Body Lower
  Material: Aluminium 6061-T6
  Unit price: $14.90
  Qty: 250 | MOQ: 250 | Lead time: 20 days

Item: Mounting Plate
  Material: Aluminium 5052-H32
  Unit price: $3.95
  Qty: 500 | Lead time: 15 days

Setup: $250.00 | Tooling: $0 | NRE: $0
Freight: not included
ISO 9001 certified.
"""


def demo_emails() -> dict:
    return {"emails": DEMO_EMAILS, "fixture": True,
            "note": "Demo fixtures — sample emails for exercising the import workflow. Not real mail."}


def demo_drive_files() -> dict:
    return {"files": DEMO_DRIVE_FILES, "fixture": True,
            "note": "Demo fixtures — sample files for exercising the import workflow. Not real Drive data."}


def demo_email_body(message_id: str) -> dict:
    for email in DEMO_EMAILS:
        if email["id"] == message_id:
            return {"id": message_id, "subject": email["subject"],
                    "body": DEMO_RESPONSE_BODY if email["kind"] == "supplier_response" else DEMO_RESPONSE_BODY,
                    "attachments": email["attachments"], "fixture": True}
    return None


# ---------------------------------------------------------------------------
# Notification payload builders (Slack / Teams)
# ---------------------------------------------------------------------------

def slack_payload(event_type: str, title: str, fields: list[tuple[str, str]], deep_link: str) -> dict:
    emoji = {"response": "🔔", "exception": "⚠", "approval": "✓"}.get(event_type, "•")
    blocks = [
        {"type": "section", "text": {"type": "mrkdwn", "text": f"{emoji} *{title}*"}},
        {"type": "section", "fields": [
            {"type": "mrkdwn", "text": f"*{k}*\n{v}"} for k, v in fields
        ]},
        {"type": "actions", "elements": [
            {"type": "button", "text": {"type": "plain_text", "text": "Review in Emmet"}, "url": deep_link}
        ]},
    ]
    return {"text": title, "blocks": blocks}


def teams_payload(event_type: str, title: str, fields: list[tuple[str, str]], deep_link: str) -> dict:
    emoji = {"response": "🔔", "exception": "⚠", "approval": "✓"}.get(event_type, "•")
    facts = [{"name": k, "value": v} for k, v in fields]
    return {
        "@type": "MessageCard",
        "@context": "https://schema.org/extensions",
        "summary": title,
        "themeColor": "C0562F",
        "sections": [{
            "activityTitle": f"{emoji} {title}",
            "facts": facts,
            "potentialAction": [{
                "@type": "OpenUri",
                "name": "Review in Emmet",
                "targets": [{"os": "default", "uri": deep_link}],
            }],
        }],
    }


# ---------------------------------------------------------------------------
# Calendar (.ics RFC 5545)
# ---------------------------------------------------------------------------

def _ics_escape(value: str) -> str:
    return value.replace("\\", "\\\\").replace(",", "\\,").replace(";", "\\;").replace("\n", "\\n")


def _ics_dt(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).strftime("%Y%m%dT%H%M%SZ")


def build_ics(events: list[dict], calendar_name: str = "Emmet Sourcing Deadlines") -> str:
    """Build an RFC 5545 ICS file. Events: {title, start (ISO), minutes, description}."""
    now = datetime.now(timezone.utc)
    lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//Emmet//Sourcing Deadlines//EN",
        "CALSCALE:GREGORIAN",
        "METHOD:PUBLISH",
        f"X-WR-CALNAME:{_ics_escape(calendar_name)}",
    ]
    for i, event in enumerate(events):
        start = event.get("start")
        if isinstance(start, str):
            try:
                start = datetime.fromisoformat(start.replace("Z", "+00:00"))
            except ValueError:
                continue
        if not isinstance(start, datetime):
            continue
        minutes = int(event.get("minutes", 30))
        end = start + timedelta(minutes=minutes)
        lines += [
            "BEGIN:VEVENT",
            f"UID:emmet-{now.strftime('%Y%m%d')}-{i}@emmet.local",
            f"DTSTAMP:{_ics_dt(now)}",
            f"DTSTART:{_ics_dt(start)}",
            f"DTEND:{_ics_dt(end)}",
            f"SUMMARY:{_ics_escape(event.get('title', 'Emmet event'))}",
            f"DESCRIPTION:{_ics_escape(event.get('description', 'Generated by Emmet sourcing workspace'))}",
            "END:VEVENT",
        ]
    lines.append("END:VCALENDAR")
    return "\r\n".join(lines)


# ---------------------------------------------------------------------------
# CSV exports (Excel round-trip)
# ---------------------------------------------------------------------------

def bid_leveling_csv(matrix: dict) -> str:
    """Export the bid leveling matrix as CSV for Excel."""
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow([
        "Rank", "Supplier", "Location", "Normalized Unit Cost", "Cost Is Estimate",
        "Quoted Unit Price", "Currency", "FX Rate (demo)", "NRE", "Tooling", "Setup Fee", "Freight",
        "MOQ", "Lead Time", "Lead Time Days", "Incoterms", "Payment Terms",
        "Quote Validity Days", "Quote Expired", "Technical Status", "Open Exceptions",
        "Lines Quoted", "Lines Missing", "Risk Score", "Technical Score", "Composite Score",
        "Best Normalized", "Warnings",
    ])
    for row in sorted(matrix.get("rows", []), key=lambda r: (r.get("rank") or 99)):
        writer.writerow([
            row.get("rank", ""), row.get("supplier_name", ""), row.get("supplier_location") or "",
            row.get("normalized_unit_cost") if row.get("normalized_unit_cost") is not None else "",
            "yes" if row.get("normalized_cost_is_estimate") else "no",
            row.get("unit_price") if row.get("unit_price") is not None else "",
            row.get("currency") or "", row.get("fx_rate") or "",
            row.get("nre") if row.get("nre") is not None else "",
            row.get("tooling") if row.get("tooling") is not None else "",
            row.get("setup_fee") if row.get("setup_fee") is not None else "",
            row.get("freight") if row.get("freight") is not None else "",
            row.get("moq") or "", row.get("lead_time") or "",
            row.get("lead_time_days") if row.get("lead_time_days") is not None else "",
            row.get("incoterms") or "", row.get("payment_terms") or "",
            row.get("quote_validity_days") if row.get("quote_validity_days") is not None else "",
            "yes" if row.get("quote_expired") else "no",
            row.get("technical_status") or "", row.get("exceptions_open", 0),
            row.get("lines_quoted", 0), row.get("lines_missing", 0),
            row.get("risk_score") if row.get("risk_score") is not None else "",
            row.get("technical_score") if row.get("technical_score") is not None else "",
            row.get("composite_score") if row.get("composite_score") is not None else "",
            "yes" if row.get("best_normalized") else "no",
            " | ".join(row.get("warnings") or []),
        ])
    return buffer.getvalue()


def normalized_quotes_csv(quotes: list[dict]) -> str:
    """Export normalized quotes (with line items + provenance) as CSV."""
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow([
        "Supplier", "Quote Number", "Currency", "Incoterms", "Payment Terms", "Valid Until",
        "Line (Supplier Ref)", "Matched Part", "Match Status", "Match Confidence",
        "Quantity", "Unit Price", "Lead Time", "MOQ", "Extraction Confidence",
        "Needs Review", "Buyer Confirmed", "Source Snippet", "Technical Status",
    ])
    for quote in quotes:
        for line in quote.get("lines", []):
            writer.writerow([
                quote.get("supplier_name", ""), quote.get("quote_number") or "",
                quote.get("currency") or "", quote.get("incoterms") or "",
                quote.get("payment_terms") or "", quote.get("valid_until") or "",
                line.get("supplier_part_name") or "", "",  # matched part filled by caller if available
                line.get("match_status", ""), line.get("match_confidence") if line.get("match_confidence") is not None else "",
                line.get("quantity") if line.get("quantity") is not None else "",
                line.get("unit_price") if line.get("unit_price") is not None else "",
                line.get("lead_time") or "", line.get("moq") if line.get("moq") is not None else "",
                line.get("extraction_confidence") or "",
                "yes" if line.get("needs_review") else "no",
                "yes" if line.get("confirmed") else "no",
                (line.get("source_snippet") or "").replace("\n", " "),
                line.get("technical_status") or "",
            ])
    return buffer.getvalue()


def award_comparison_csv(sr: Any) -> str:
    """Export the award comparison (per supplier summary + award) as CSV."""
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(["Award Record", ""])
    writer.writerow(["Request", sr.title])
    writer.writerow(["RFQ Number", sr.rfq_number or ""])
    writer.writerow(["Currency", sr.currency or "USD"])
    writer.writerow([])
    writer.writerow(["Awarded Lines", ""])
    writer.writerow(["Part Number", "Item", "Quantity", "Unit Price", "Line Total", "Buyer Confirmed", "Needs Review"])
    for award in sr.awards:
        writer.writerow([f"Award — {award.supplier.name if award.supplier else ''} ({award.status if hasattr(award, 'status') else 'approved'})"])
        for line in award.awarded_lines or []:
            writer.writerow([
                line.get("part_number") or "", line.get("item", ""),
                line.get("quantity", ""), line.get("unit_price", ""),
                line.get("line_total", ""), "yes" if line.get("confirmed") else "no",
                "yes" if line.get("needs_review") else "no",
            ])
        writer.writerow(["Total", "", "", "", float(award.normalized_total_cost or 0)])
        writer.writerow([])
        writer.writerow(["Approver", award.approver or ""])
        writer.writerow(["Approved At", award.approved_at.isoformat() if award.approved_at else ""])
        if award.exceptions_snapshot:
            writer.writerow(["Exceptions At Award", json.dumps(award.exceptions_snapshot)])
    return buffer.getvalue()
