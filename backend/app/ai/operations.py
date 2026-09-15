"""High-level AI operations that delegate to the configured AIService.

All business logic should call functions here (or get the service via factory).
Never call Gemini or demo service directly from business logic.
"""

from typing import Optional

from app.ai.factory import get_ai_service


async def extract_requirements(text: str) -> dict:
    """Extract structured BOM lines from RFQ/BOM text."""
    ai = get_ai_service()
    return await ai.extract_requirements(text)


async def discover_suppliers(requirements_text: str) -> dict:
    """Discover relevant suppliers for the given requirements."""
    ai = get_ai_service()
    return await ai.discover_suppliers(requirements_text)


async def generate_rfq(supplier_name: str, title: str, requirements_text: str, commercial_terms: Optional[str] = None) -> dict:
    """Generate an RFQ message for a specific supplier."""
    ai = get_ai_service()
    return await ai.generate_rfq(supplier_name, title, requirements_text, commercial_terms)


async def extract_quote(requirements_text: str, response_text: str) -> dict:
    """Extract structured quote data from a supplier response."""
    ai = get_ai_service()
    return await ai.extract_quote(requirements_text, response_text)


async def draft_follow_up(supplier_name: str, rfq_subject: str, days_overdue: int, requirements_text: str = "") -> dict:
    """Draft a follow-up email for an overdue supplier response."""
    ai = get_ai_service()
    return await ai.draft_follow_up(supplier_name, rfq_subject, days_overdue, requirements_text)


async def generate_recommendation(title: str, requirements_text: str, quotes_text: str) -> dict:
    """Generate an explainable supplier recommendation based on bid leveling."""
    ai = get_ai_service()
    return await ai.generate_recommendation(title, requirements_text, quotes_text)


async def generate_purchase_order(supplier_name: str, requirements_text: str, quote_text: str) -> dict:
    """Generate a draft purchase order."""
    ai = get_ai_service()
    return await ai.generate_purchase_order(supplier_name, requirements_text, quote_text)
