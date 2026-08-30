from abc import ABC, abstractmethod


class AIService(ABC):
    """Abstract interface for AI-powered operations.

    The rest of the application communicates with AIService, never
    with a specific provider directly. This keeps Gemini (or any future
    provider) cleanly decoupled from business logic.
    """

    @abstractmethod
    async def extract_requirements(self, text: str) -> dict:
        """Extract structured requirements from RFQ/BOM text.

        Returns:
            {
                "title": str,
                "requirements": [
                    {
                        "item": str,
                        "quantity": int,
                        "specifications": dict,
                        "constraints": dict,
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
                        "contact": dict,
                        "relevance": str,
                        "is_demo": "built" | "demo" | "coming_later",
                    }
                ]
            }
        """
        ...

    @abstractmethod
    async def generate_rfq(self, supplier_name: str, title: str, requirements_text: str) -> dict:
        """Generate a professional RFQ message for a supplier.

        Returns:
            {
                "subject": str,
                "body": str,
            }
        """
        ...

    @abstractmethod
    async def extract_quote(self, requirements_text: str, response_text: str) -> dict:
        """Extract structured quote data from a supplier response.

        Returns:
            {
                "unit_prices": [{"item": str, "price": float, "currency": str}],
                "total_price": float | None,
                "moq": int | None,
                "lead_time": str | None,
                "payment_terms": str | None,
                "shipping": str | None,
                "spec_compliance": {item: "compliant"|"partial"|"non_compliant"|"not_specified"},
                "notes": list[str],
                "missing_info": list[str],
            }
        """
        ...

    @abstractmethod
    async def generate_recommendation(self, title: str, requirements_text: str, quotes_text: str) -> dict:
        """Generate a supplier recommendation based on bid leveling.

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
