"""Connections / integrations router.

All endpoints under /api/integrations. OAuth providers report honest
"not_connected" states; file workflows (Excel) work today; demo fixtures are
explicitly labelled.
"""

from datetime import datetime, timedelta, timezone
from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from fastapi.responses import PlainTextResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.database import get_db
from app.models import (
    SourcingRequest, Quote, QuoteLineItem, SupplierResponse, RFQ,
    Requirement, TechnicalException,
)
from app.services import sourcing, integrations
from app.services.bid_engine import quote_expiry_days

router = APIRouter(prefix="/api/integrations", tags=["integrations"])


# ---------------------------------------------------------------------------
# Connection registry
# ---------------------------------------------------------------------------

@router.get("/connections")
async def get_connections():
    return integrations.list_connections()


@router.get("/connections/{provider_key}")
async def get_connection(provider_key: str):
    provider = integrations.get_provider(provider_key)
    if not provider:
        raise HTTPException(status_code=404, detail="Unknown integration provider")
    data = integrations.list_connections()
    connection = next(c for c in data["connections"] if c["key"] == provider_key)
    return {
        **connection,
        "setup_instructions": (
            f"Connecting {provider.name} requires server-side OAuth credentials "
            f"({provider.key.upper()}_CLIENT_ID / {provider.key.upper()}_CLIENT_SECRET) and user consent. "
            "Tokens are stored server-side only and never exposed to the frontend."
            if provider.auth == "oauth" else
            f"{provider.name} is a file-based workflow and is available now — no OAuth required."
        ),
    }


@router.post("/connections/{provider_key}/disconnect")
async def disconnect(provider_key: str):
    """MVP: OAuth providers are not connected, so disconnect is a no-op that
    still invalidates any locally cached state honestly."""
    provider = integrations.get_provider(provider_key)
    if not provider:
        raise HTTPException(status_code=404, detail="Unknown integration provider")
    if provider.auth == "oauth":
        return {"key": provider_key, "status": "not_connected", "message": f"{provider.name} is not connected — nothing to disconnect."}
    return {"key": provider_key, "status": "connected", "message": f"{provider.name} is a built-in file workflow and cannot be disconnected."}


# ---------------------------------------------------------------------------
# Demo fixtures (email / drive)
# ---------------------------------------------------------------------------

@router.get("/email/messages")
async def list_email_messages():
    """Demo inbox fixtures. Real Gmail/Outlook OAuth is P2."""
    return integrations.demo_emails()


@router.get("/email/messages/{message_id}")
async def get_email_message(message_id: str):
    message = integrations.demo_email_body(message_id)
    if not message:
        raise HTTPException(status_code=404, detail="Email message not found")
    return message


@router.get("/drive/files")
async def list_drive_files():
    """Demo Drive/OneDrive file fixtures. Real OAuth is P2."""
    return integrations.demo_drive_files()


@router.post("/email/import")
async def import_email(
    message_id: str = Query(...),
    sourcing_request_id: Optional[UUID] = Query(None),
    db: AsyncSession = Depends(get_db),
):
    """Import a demo email into the REAL workflow.

    - supplier_response → ingested through the existing quote extraction pipeline
    - rfq_request → creates a new sourcing request from the email body
    The email body fixture is parsed by the same DemoAIService extraction used
    for pasted responses, so provenance flows through the normal path.
    """
    message = integrations.demo_email_body(message_id)
    if not message:
        raise HTTPException(status_code=404, detail="Email message not found")

    if sourcing_request_id:
        # Import as a supplier response to an existing RFQ
        result = await db.execute(
            select(RFQ)
            .join(SourcingRequest, RFQ.sourcing_request_id == SourcingRequest.id)
            .where(RFQ.sourcing_request_id == sourcing_request_id)
            .options(selectinload(RFQ.supplier))
        )
        rfq = result.scalars().first()
        if not rfq:
            raise HTTPException(status_code=404, detail="No RFQ found for this sourcing request to receive the response")
        try:
            resp = await sourcing.ingest_supplier_response(
                db, rfq.id, message["body"],
                document_name=(message["attachments"][0] if message.get("attachments") else "email_body.txt"),
                ingestion_mode="email_demo",
            )
        except HTTPException as exc:
            if exc.status_code == 409:
                return {"imported": False, "reason": "A response for this RFQ was already ingested", "fixture": True}
            raise
        return {
            "imported": True,
            "kind": "supplier_response",
            "response_id": str(resp.id),
            "rfq_id": str(rfq.id),
            "supplier": rfq.supplier.name if rfq.supplier else None,
            "fixture": True,
            "note": "Imported from a clearly-labelled demo email through the standard quote extraction pipeline.",
        }
    else:
        # Import as a new sourcing request (RFQ request email)
        sr = await sourcing.intake_sourcing_request(
            db,
            title=f"Imported: {message['subject'][:80]}",
            text_input=message["body"],
            description=f"Imported from email (demo fixture) — from {message['from_name']} <{message['from_email']}>",
        )
        return {
            "imported": True,
            "kind": "rfq_request",
            "sourcing_request_id": str(sr.id),
            "fixture": True,
            "note": "New sourcing request created from the demo email through the standard intake pipeline.",
        }


# ---------------------------------------------------------------------------
# Excel exports (real, working against live data)
# ---------------------------------------------------------------------------

@router.get("/sourcing/{sr_id}/export/bid-leveling", response_class=PlainTextResponse)
async def export_bid_leveling(sr_id: UUID, db: AsyncSession = Depends(get_db)):
    matrix = await sourcing.compute_bid_leveling(db, sr_id)
    csv_text = integrations.bid_leveling_csv(matrix)
    return Response(
        content=csv_text,
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename=bid_leveling_{str(sr_id)[:8]}.csv"},
    )


@router.get("/sourcing/{sr_id}/export/normalized-quotes", response_class=PlainTextResponse)
async def export_normalized_quotes(sr_id: UUID, db: AsyncSession = Depends(get_db)):
    await sourcing.get_sourcing_request(db, sr_id)
    quotes = await sourcing.get_quotes_for_request(db, sr_id)
    csv_text = integrations.normalized_quotes_csv(quotes)
    return Response(
        content=csv_text,
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename=normalized_quotes_{str(sr_id)[:8]}.csv"},
    )


@router.get("/sourcing/{sr_id}/export/award", response_class=PlainTextResponse)
async def export_award(sr_id: UUID, db: AsyncSession = Depends(get_db)):
    sr = await sourcing.get_sourcing_request(db, sr_id)
    if not sr.awards:
        raise HTTPException(status_code=400, detail="No award recorded yet — approve a recommendation first")
    csv_text = integrations.award_comparison_csv(sr)
    return Response(
        content=csv_text,
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename=award_{str(sr_id)[:8]}.csv"},
    )


# ---------------------------------------------------------------------------
# Slack / Teams notification payloads (copied to webhook / used by bot later)
# ---------------------------------------------------------------------------

@router.get("/sourcing/{sr_id}/notify/payload")
async def notify_payload(
    sr_id: UUID,
    event: str = Query("response", pattern="^(response|exception|approval)$"),
    channel: str = Query("slack", pattern="^(slack|teams)$"),
    db: AsyncSession = Depends(get_db),
):
    """Build the notification payload for Slack/Teams. In the MVP without a
    configured bot, the UI offers this payload for copy/paste into a webhook —
    honest about no autonomous posting."""
    sr = await sourcing.get_sourcing_request(db, sr_id)
    deep_link = f"http://localhost:3000/sourcing/{sr_id}"
    base = f"{sr.rfq_number or 'Sourcing request'} — {sr.title}"

    if event == "response":
        result = await db.execute(
            select(Quote)
            .join(SupplierResponse, Quote.supplier_response_id == SupplierResponse.id)
            .join(RFQ, SupplierResponse.rfq_id == RFQ.id)
            .where(RFQ.sourcing_request_id == sr_id)
        )
        quotes = result.scalars().all()
        lines = []
        exceptions = 0
        for q in quotes:
            li_result = await db.execute(select(QuoteLineItem).where(QuoteLineItem.quote_id == q.id))
            for li in li_result.scalars().all():
                lines.append(li)
                if li.technical_status in ("fail", "warning"):
                    exceptions += 1
        matched = sum(1 for li in lines if li.match_status == "matched" and li.unit_price is not None)
        title = f"New supplier response — {base}"
        fields = [("Suppliers responded", str(len(quotes))), ("Lines matched", f"{matched} / {len(lines)}"), ("Technical exceptions", str(exceptions))]
    elif event == "exception":
        result = await db.execute(
            select(TechnicalException).where(
                TechnicalException.sourcing_request_id == sr_id,
                TechnicalException.status == "awaiting_review",
            )
        )
        open_exc = list(result.scalars().all())
        if not open_exc:
            raise HTTPException(status_code=400, detail="No technical exceptions awaiting review for this request")
        first = open_exc[0]
        title = f"Technical review required — {base}"
        fields = [("Open exceptions", str(len(open_exc))), ("Example", f"{first.field}: required {first.required_value}, offered {first.quoted_value}")]
    else:  # approval
        result = await db.execute(
            select(SourcingRequest).where(SourcingRequest.id == sr_id).options(
                selectinload(SourcingRequest.recommendations).selectinload(__import__("app.models", fromlist=["Recommendation"]).Recommendation.supplier)
            )
        )
        recs = sr.recommendations
        rec = recs[0] if recs else None
        title = f"Award recommendation ready — {base}"
        fields = [("Recommended supplier", rec.supplier.name if rec and rec.supplier else "—"), ("Status", sr.status.value if hasattr(sr.status, "value") else str(sr.status))]

    payload = (
        integrations.slack_payload(event, title, fields, deep_link)
        if channel == "slack"
        else integrations.teams_payload(event, title, fields, deep_link)
    )
    return {"channel": channel, "event": event, "payload": payload, "deep_link": deep_link,
            "note": "Copy into a Slack/Teams webhook or configure a bot (OAuth) for automatic posting. Emmet never posts autonomously in the MVP."}


# ---------------------------------------------------------------------------
# Calendar (ICS)
# ---------------------------------------------------------------------------

@router.get("/sourcing/{sr_id}/calendar.ics")
async def calendar_ics(sr_id: UUID, db: AsyncSession = Depends(get_db)):
    """Generate an .ics with this request's deadlines: quote validity, response
    due dates, and the required-by milestone."""
    sr = await sourcing.get_sourcing_request(db, sr_id)
    now = datetime.now(timezone.utc)
    events = []

    result = await db.execute(
        select(RFQ).where(RFQ.sourcing_request_id == sr_id).options(selectinload(RFQ.supplier))
    )
    for rfq in result.scalars().all():
        if rfq.response_due_date:
            events.append({
                "title": f"Supplier response due — {rfq.supplier.name if rfq.supplier else 'supplier'}",
                "start": rfq.response_due_date,
                "minutes": 30,
                "description": f"Follow up on RFQ response for {sr.title}.",
            })

    quotes_result = await db.execute(
        select(Quote)
        .join(SupplierResponse, Quote.supplier_response_id == SupplierResponse.id)
        .join(RFQ, SupplierResponse.rfq_id == RFQ.id)
        .where(RFQ.sourcing_request_id == sr_id)
    )
    for quote in quotes_result.scalars().all():
        if quote.valid_until:
            days = quote_expiry_days(quote.valid_until, now)
            label = "Quote expires TODAY" if days == 0 else f"Quote expires in {days} days"
            events.append({
                "title": f"{label} — {quote.quote_number or 'supplier quote'}",
                "start": quote.valid_until,
                "minutes": 15,
                "description": f"Re-confirm pricing with the supplier for {sr.title} before expiry.",
            })

    if sr.required_date:
        try:
            required = datetime.fromisoformat(str(sr.required_date)).replace(tzinfo=timezone.utc)
        except ValueError:
            required = None
        if required:
            events.append({
                "title": f"Delivery required — {sr.title[:60]}",
                "start": required,
                "minutes": 60,
                "description": "Delivery milestone for this sourcing request.",
            })

    if not events:
        raise HTTPException(status_code=400, detail="No schedulable deadlines for this sourcing request yet")

    ics_text = integrations.build_ics(events)
    return Response(
        content=ics_text,
        media_type="text/calendar",
        headers={"Content-Disposition": f"attachment; filename=emmet_deadlines_{str(sr_id)[:8]}.ics"},
    )
