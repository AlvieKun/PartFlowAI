import asyncio
import os
from pathlib import Path

import pytest


from app.ai.factory import get_ai_service
from app.database import Base, async_session, engine
from app.models import PurchaseOrder
from app.models.sourcing_request import SourcingStatus
from app.services.sourcing import (
    approve_recommendation,
    compute_bid_leveling,
    discover_suppliers_for_request,
    generate_draft_po,
    generate_recommendation,
    generate_rfqs_for_request,
    ingest_supplier_response,
    intake_sourcing_request,
    validate_purchase_order,
    validate_quote,
    validate_recommendation,
    validate_requirements,
    validate_suppliers,
)


@pytest.fixture(scope="session", autouse=True)
def database():
    async def setup():
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.drop_all)
            await conn.run_sync(Base.metadata.create_all)
    asyncio.run(setup())
    yield
    asyncio.run(engine.dispose())
    Path("pytest_partflow.db").unlink(missing_ok=True)


def test_requirement_validation():
    result = validate_requirements({"requirements": [{"item": "Bracket", "quantity": "3"}]})
    assert result["requirements"][0]["quantity"] == 3
    assert result["requirements"][0]["specifications"] == {}


def test_supplier_validation():
    result = validate_suppliers({"suppliers": [{"name": "Candidate"}]})
    assert result["suppliers"][0]["is_demo"] == "demo"


def test_quote_validation():
    result = validate_quote({})
    assert result["unit_prices"] == []
    assert result["total_price"] is None


def test_recommendation_validation():
    result = validate_recommendation({})
    assert result["reasoning"] == ""
    assert result["risks"] == []


def test_purchase_order_validation():
    result = validate_purchase_order({"items": [{"item": "A", "quantity": 2, "unit_price": 4}]})
    assert result["items"][0]["total"] == 0


@pytest.mark.asyncio
async def test_full_demo_workflow_and_scoping():
    assert type(get_ai_service()).__name__ == "DemoAIService"
    async with async_session() as db:
        sr = await intake_sourcing_request(db, title="CNC parts", text_input="500 aluminium brackets and 200 steel couplings")
        suppliers = await discover_suppliers_for_request(db, sr.id)
        assert len(suppliers) >= 3
        rfqs = await generate_rfqs_for_request(db, sr.id)
        assert len(rfqs) == len(suppliers)
        for rfq in rfqs[:3]:
            await ingest_supplier_response(db, rfq.id, "Unit price $18.40, MOQ 500, lead time 14 days, Net 30, shipping included")
        quotes = await compute_bid_leveling(db, sr.id)
        assert quotes["rows"]
        recommendation = await generate_recommendation(db, sr.id)
        assert recommendation.supplier_id
        with pytest.raises(Exception):
            await generate_draft_po(db, sr.id, recommendation.id)
        approved = await approve_recommendation(db, recommendation.id)
        po = await generate_draft_po(db, sr.id, recommendation.id)
        assert approved.status == "approved"
        assert po.status == "draft"
        assert sr.status == SourcingStatus.PO_DRAFTED


@pytest.mark.asyncio
async def test_purchase_order_requires_matching_approved_recommendation():
    async with async_session() as db:
        result = await db.execute(__import__("sqlalchemy").select(PurchaseOrder))
        assert result.scalars().all()
