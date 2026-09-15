from abc import ABC, abstractmethod
from typing import Optional


class AIService(ABC):
    """Abstract interface for AI-powered operations.

    The rest of the application communicates with AIService, never
    with a specific provider directly. This keeps Gemini (or any future
    provider) cleanly decoupled from business logic.

    AI assists with extraction and drafting. Deterministic sourcing
    arithmetic lives in app/services/bid_engine.py — never here.
    """

    @abstractmethod
    async def extract_requirements(self, text: str) -> dict:
        """Extract structured BOM lines from RFQ/BOM text.

        Returns:
            {
                "title": str,
                "rfq_number": str | None,
                "requester": str | None,
                "buyer": str | None,
                "project": str | None,
                "currency": str | None,
                "incoterms": str | None,
                "payment_terms": str | None,
                "quote_validity_days": int | None,
                "notes": str | None,
                "requirements": [
                    {
                        "item": str,
                        "part_number": str | None,
                        "revision": str | None,
                        "quantity": int,
                        "material": str | None,
                        "process": str | None,
                        "required_date": str | None,
                        "drawing_reference": str | None,
                        "specifications": dict,
                        "constraints": dict,
                        "extraction_confidence": "high"|"medium"|"low",
                    }
                ],
                "summary": str,
            }
        """
        ...

    @abstractmethod
    async def discover_suppliers(self, requirements_text: str) -> dict:
        """Discover relevant suppliers for given requirements.

        Returns:
            {
                "suppliers": [
                    {
                        "name": str,
                        "location": str,
                        "capabilities": list[str],
                        "certifications": list[str],
                        "materials": list[str],
                        "contact_person": str | None,
                        "contact_email": str | None,
                        "moq": int | None,
                        "typical_lead_time": str | None,
                        "relevance": str,
                        "is_demo": "built" | "demo" | "coming_later",
                    }
                ]
            }
        """
        ...

    @abstractmethod
    async def generate_rfq(self, supplier_name: str, title: str, requirements_text: str, commercial_terms: Optional[str] = None) -> dict:
        """Generate an RFQ message for a specific supplier.

        Returns:
            {"subject": str, "body": str}
        """
        ...

    @abstractmethod
    async def extract_quote(self, requirements_text: str, response_text: str) -> dict:
        """Extract structured quote data from a supplier response.

        Returns a commercial envelope plus per-line items:
            {
                "quote_number": str | None,
                "quote_date": str | None,
                "valid_until": str | None,
                "currency": str | None,
                "incoterms": str | None,
                "payment_terms": str | None,
                "nre": float | None, "tooling": float | None,
                "setup_fee": float | None, "freight": float | None,
                "moq": int | None, "mpq": int | None,
                "lead_time": str | None,
                "ncnr": bool | None,
                "line_items": [
                    {
                        "supplier_part_name": str,
                        "quantity": int | None,
                        "unit_price": float | None,
                        "currency": str | None,
                        "lead_time": str | None,
                        "moq": int | None,
                        "price_breaks": [{"qty": int, "unit_price": float}],
                        "quoted_specs": {"material": ..., "tolerances": ...},
                        "extraction_confidence": "high"|"medium"|"low",
                        "source_snippet": str,
                        "supplier_note": str,
                    }
                ],
                "notes": list[str],
                "missing_info": list[str],
            }
        """
        ...

    @abstractmethod
    async def draft_follow_up(self, supplier_name: str, rfq_subject: str, days_overdue: int, requirements_text: str = "") -> dict:
        """Draft a polite follow-up email for an overdue RFQ response.

        Returns:
            {"subject": str, "body": str}
        """
        ...

    @abstractmethod
    async def generate_recommendation(self, title: str, requirements_text: str, quotes_text: str) -> dict:
        """Generate an explainable supplier recommendation.

        Code computes the ranking (bid_engine.rank_suppliers); the AI explains it.
        Returns:
            {
                "recommended_supplier_name": str,
                "reasoning": str,
                "key_factors": list[str],
                "risks": [{"supplier": str, "risk": str, "severity": str}],
                "alternatives": [{"supplier": str, "reason": str, "tradeoff": str}],
            }
        """
        ...

    @abstractmethod
    async def generate_purchase_order(self, supplier_name: str, requirements_text: str, quote_text: str) -> dict:
        """Generate a draft purchase order.

        Returns:
            {
                "items": [{"item": str, "quantity": int, "unit_price": float, "total": float}],
                "subtotal": float,
                "delivery": str,
                "terms": str,
                "notes": list[str],
            }
        """
        ...
