import re
from app.ai.base import AIService


class DemoAIService(AIService):
    """Deterministic demo AI service.

    Used when no GEMINI_API_KEY is configured. Returns realistic
    sample data so the UI and workflow can be fully demonstrated.
    Every output is clearly deterministic and labelled as demo data.
    """

    async def extract_requirements(self, text: str) -> dict:
        # Parse basic quantities and items from text
        items = self._parse_items_from_text(text)
        if not items:
            items = [
                {
                    "item": "Aluminium Brackets",
                    "quantity": 500,
                    "specifications": {
                        "material": "Aluminium 6061-T6",
                        "dimensions": "50×30×10mm",
                        "tolerances": "±0.1mm",
                        "finish": "Anodized black",
                    },
                    "constraints": {
                        "required_date": "October 15, 2024",
                        "certifications": ["ISO 9001"],
                    },
                },
                {
                    "item": "Steel Mounting Plates",
                    "quantity": 1000,
                    "specifications": {
                        "material": "Stainless Steel 304",
                        "dimensions": "80×40×5mm",
                        "tolerances": "±0.2mm",
                    },
                    "constraints": {
                        "required_date": "October 20, 2024",
                        "certifications": ["ISO 9001"],
                    },
                },
                {
                    "item": "Titanium Fasteners M6",
                    "quantity": 2000,
                    "specifications": {
                        "material": "Titanium Grade 5",
                        "type": "Socket head cap screw M6×20",
                    },
                    "constraints": {
                        "required_date": "October 25, 2024",
                    },
                },
            ]

        title = "Sourcing Request — Industrial Components"
        # Try to extract a title hint from the text
        first_line = text.strip().split("\n")[0][:80]
        if len(first_line) > 5:
            title = first_line

        return {
            "title": title,
            "requirements": items,
            "summary": f"Demo sourcing request with {len(items)} items extracted from provided text.",
        }

    async def discover_suppliers(self, requirements_text: str) -> dict:
        return {
            "suppliers": [
                {
                    "name": "Apex Precision Manufacturing",
                    "location": "Shenzhen, China",
                    "capabilities": ["CNC machining", "sheet metal", "injection molding"],
                    "certifications": ["ISO 9001", "AS9100"],
                    "contact": {"website": "https://apex-precision.example.com"},
                    "relevance": "Full-service precision manufacturer with aerospace certifications",
                    "is_demo": "demo",
                },
                {
                    "name": "Nordic Steel Works",
                    "location": "Gothenburg, Sweden",
                    "capabilities": ["CNC machining", "laser cutting", "welding"],
                    "certifications": ["ISO 9001", "ISO 14001"],
                    "contact": {"website": "https://nordic-steel.example.com"},
                    "relevance": "Specializes in stainless steel and titanium components",
                    "is_demo": "demo",
                },
                {
                    "name": "Pacific Component Solutions",
                    "location": "Taipei, Taiwan",
                    "capabilities": ["stamping", "CNC machining", "surface treatment"],
                    "certifications": ["ISO 9001"],
                    "contact": {"website": "https://pacific-cs.example.com"},
                    "relevance": "Competitive pricing with fast turnaround for medium volumes",
                    "is_demo": "demo",
                },
                {
                    "name": "Midwest Metalworks",
                    "location": "Detroit, MI, USA",
                    "capabilities": ["CNC machining", "EDM", "surface grinding"],
                    "certifications": ["ISO 9001", "ITAR"],
                    "contact": {"website": "https://midwest-metal.example.com"},
                    "relevance": "US-based with ITAR compliance, strong quality track record",
                    "is_demo": "demo",
                },
            ]
        }

    async def generate_rfq(self, supplier_name: str, title: str, requirements_text: str) -> dict:
        return {
            "subject": f"RFQ — {title}",
            "body": (
                f"Dear {supplier_name},\n\n"
                f"We are requesting a quotation for the following components related to \"{title}\":\n\n"
                f"{requirements_text}\n\n"
                "Please provide:\n"
                "- Unit pricing for each item at the requested quantities\n"
                "- Minimum Order Quantity (MOQ)\n"
                "- Lead time from order confirmation\n"
                "- Payment terms\n"
                "- Shipping terms (FOB / CIF / DDP)\n"
                "- Specification compliance confirmation\n\n"
                "We look forward to your response.\n\n"
                "Best regards,\nPartFlow AI Sourcing"
            ),
        }

    async def extract_quote(self, requirements_text: str, response_text: str) -> dict:
        # Try to extract numbers from the response text
        prices = re.findall(r'\$(\d+\.?\d*)', response_text)
        unit_price = float(prices[0]) if prices else None
        total_price = float(prices[1]) if len(prices) > 1 else None

        return {
            "unit_prices": [{"item": "Quoted items", "price": unit_price, "currency": "USD"}] if unit_price else [],
            "total_price": total_price,
            "moq": 500,
            "lead_time": "14 days",
            "payment_terms": "Net 30",
            "shipping": "Included (FOB origin)",
            "spec_compliance": {
                "material": "compliant",
                "dimensions": "compliant",
                "tolerances": "partial",
                "finish": "not_specified",
            },
            "notes": [
                "Tolerance capability confirmed but specific method not detailed",
                "Surface finish options available upon request",
            ],
            "missing_info": [
                "Specific tolerance methodology",
                "Surface finish specification",
            ],
        }

    async def generate_recommendation(self, title: str, requirements_text: str, quotes_text: str) -> dict:
        return {
            "recommended_supplier_name": "Nordic Steel Works",
            "reasoning": (
                "Nordic Steel Works offers the best overall value for this sourcing request. "
                "They meet all specified requirements, including ISO 9001 and ISO 14001 certifications. "
                "Their lead time of 12 days comfortably meets the required delivery dates. "
                "While their unit price is slightly higher than the lowest bidder, their quality track record "
                "and environmental certifications provide strong assurance of specification compliance."
            ),
            "key_factors": [
                "Full specification compliance confirmed",
                "ISO 9001 and ISO 14001 certifications",
                "Lead time of 12 days meets all required dates",
                "Strong quality track record in precision machining",
                "Environmental sustainability practices",
            ],
            "risks": [
                {
                    "supplier": "Pacific Component Solutions",
                    "risk": "No ISO 14001 environmental certification",
                    "severity": "low",
                },
                {
                    "supplier": "Apex Precision Manufacturing",
                    "risk": "Longer lead time (18 days) may not meet October 15 deadline for first batch",
                    "severity": "medium",
                },
            ],
            "alternatives": [
                {
                    "supplier": "Midwest Metalworks",
                    "reason": "US-based with ITAR compliance if domestic sourcing is preferred",
                    "tradeoff": "15% higher unit cost compared to recommended supplier",
                },
            ],
        }

    async def generate_purchase_order(self, supplier_name: str, requirements_text: str, quote_text: str) -> dict:
        return {
            "items": [
                {
                    "item": "Aluminium Brackets 6061-T6",
                    "quantity": 500,
                    "unit_price": 12.80,
                    "total": 6400.00,
                },
                {
                    "item": "Steel Mounting Plates 304",
                    "quantity": 1000,
                    "unit_price": 8.50,
                    "total": 8500.00,
                },
                {
                    "item": "Titanium Fasteners M6×20",
                    "quantity": 2000,
                    "unit_price": 3.20,
                    "total": 6400.00,
                },
            ],
            "subtotal": 21300.00,
            "delivery": "12 business days from order confirmation",
            "terms": "Net 30",
            "notes": [
                "All items to be manufactured per provided specifications",
                "Certificate of Conformance required with delivery",
            ],
        }

    def _parse_items_from_text(self, text: str) -> list[dict]:
        """Best-effort extraction of items from free text."""
        items = []
        lines = text.split("\n")
        for line in lines:
            line = line.strip()
            if not line:
                continue
            # Look for quantity patterns
            qty_match = re.search(r'(\d[\d,]*)\s*(pcs?|units?|pieces?|qty|quantity)', line, re.IGNORECASE)
            if qty_match:
                qty = int(qty_match.group(1).replace(",", ""))
                # Extract item name (everything before the quantity)
                name_part = line[:qty_match.start()].strip("•-–— \t")
                if not name_part:
                    name_part = line[qty_match.end():].strip("•-–— \t")
                if name_part:
                    items.append({
                        "item": name_part[:100],
                        "quantity": qty,
                        "specifications": {
                            "material": "As specified",
                            "tolerances": "Per drawing",
                        },
                        "constraints": {},
                    })
        return items
