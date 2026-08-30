import pytest
from fastapi import HTTPException

from app.services.sourcing import (
    validate_requirements,
    validate_suppliers,
    validate_quote,
    validate_recommendation,
    validate_purchase_order,
    intake_sourcing_request,
    discover_suppliers_for_request,
    generate_rfqs_for_request,
    generate_recommendation,
)
from app.database import async_session
from app.models import SourcingRequest
from sqlalchemy import select


def test_validators_reject_non_object_ai_payloads():
    for validator in (validate_requirements, validate_suppliers, validate_quote, validate_recommendation, validate_purchase_order):
        with pytest.raises(ValueError):
            validator([])


def test_quote_and_po_normalization_is_deterministic():
    quote = validate_quote({})
    po = validate_purchase_order({"items": [{"item": "Bracket", "quantity": 2, "unit_price": 3.5, "total": 7}]})
    assert quote["unit_prices"] == []
    assert po["items"][0]["total"] == 7


@pytest.mark.asyncio
async def test_out_of_order_mutations_are_rejected():
    async with async_session() as db:
        sr = await intake_sourcing_request(db, title="Hardening test", text_input="100 machined brackets")
        with pytest.raises(HTTPException) as discovery_error:
            await generate_rfqs_for_request(db, sr.id)
        assert discovery_error.value.status_code == 409
        with pytest.raises(HTTPException) as recommendation_error:
            await generate_recommendation(db, sr.id)
        assert recommendation_error.value.status_code == 409


@pytest.mark.asyncio
async def test_empty_intake_is_rejected():
    async with async_session() as db:
        with pytest.raises(HTTPException) as error:
            await intake_sourcing_request(db, title="Empty", text_input=" ")
        assert error.value.status_code == 400
        stored = await db.execute(select(SourcingRequest).where(SourcingRequest.title == "Empty"))
        assert stored.scalar_one_or_none() is None
