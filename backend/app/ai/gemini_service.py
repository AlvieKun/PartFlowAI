"""Google Gemini AI service — calls the REST API directly via httpx.

No SDK required. Uses the Gemini v1beta generateContent endpoint.
Includes retry with exponential backoff for transient errors.
"""

import json
import asyncio
import httpx
from app.ai.base import AIService
from app.config import get_settings


class GeminiAIService(AIService):
    """Google Gemini-powered AI service for sourcing operations.

    Communicates directly with the Gemini REST API via httpx.
    No google-generativeai SDK needed.
    """

    BASE_URL = "https://generativelanguage.googleapis.com/v1beta"
    MAX_RETRIES = 3
    BASE_DELAY = 4.0  # seconds — Gemini free tier: 20 RPM for gemini-2.5-flash
    _last_call_time: float = 0  # global rate-limiter cooldown

    def __init__(self):
        settings = get_settings()
        self.api_key = settings.GEMINI_API_KEY
        self.model = settings.GEMINI_MODEL
        self.client = httpx.AsyncClient(timeout=120.0)

    async def _call_gemini(self, system_instruction: str, user_message: str) -> dict:
        """Call Gemini REST API with retry and return parsed JSON."""
        import time
        # Rate-limit: ensure at least 3 seconds between consecutive calls
        now = time.time()
        elapsed = now - self._last_call_time
        if elapsed < 3.0:
            await asyncio.sleep(3.0 - elapsed)
        self._last_call_time = time.time()

        url = f"{self.BASE_URL}/models/{self.model}:generateContent"
        params = {"key": self.api_key}

        payload = {
            "contents": [
                {
                    "role": "user",
                    "parts": [{"text": user_message}],
                }
            ],
            "systemInstruction": {
                "parts": [{"text": system_instruction}]
            },
            "generationConfig": {
                "temperature": 0.3,
                "responseMimeType": "application/json",
            },
        }

        last_error = None
        for attempt in range(self.MAX_RETRIES):
            try:
                response = await self.client.post(url, json=payload, params=params)

                # Retry only transient errors. A short capped backoff prevents a
                # rate-limited request from hanging the workflow for many minutes.
                if response.status_code in (429, 500, 502, 503, 504):
                    import random
                    delay = min(30.0, self.BASE_DELAY * (2 ** attempt) + random.uniform(0, 2))
                    # Retry details are intentionally not logged: callers receive a sanitized error.

                    await asyncio.sleep(delay)
                    last_error = f"HTTP {response.status_code}"
                    continue

                response.raise_for_status()
                data = response.json()
                text = data["candidates"][0]["content"]["parts"][0]["text"]
                try:
                    return json.loads(text)
                except json.JSONDecodeError as exc:
                    raise RuntimeError("Gemini returned malformed JSON") from exc

            except httpx.TimeoutException as e:
                delay = min(30.0, self.BASE_DELAY * (2 ** attempt))
                # Timeout retries remain silent to avoid noisy provider diagnostics.

                await asyncio.sleep(delay)
                last_error = str(e)
                continue

        raise RuntimeError(f"Gemini API failed after {self.MAX_RETRIES} retries: {last_error}")

    async def extract_requirements(self, text: str) -> dict:
        system_prompt = """You are an expert procurement assistant. Analyze the following RFQ/BOM document or text description and extract structured requirements.

Return valid JSON with this exact structure:
{
  "title": "Brief descriptive title for this sourcing request",
  "requirements": [
    {
      "item": "Part/item name",
      "quantity": 500,
      "specifications": {
        "material": "e.g. Aluminium 6061",
        "dimensions": "e.g. 50x30x10mm",
        "tolerances": "if specified",
        "finish": "if specified",
        "other": "any other specs"
      },
      "constraints": {
        "required_date": "if specified",
        "certifications": ["ISO9001 etc"],
        "other": "any constraints"
      }
    }
  ],
  "summary": "Brief description of what this sourcing request covers"
}

Rules:
- Extract all items mentioned, even if partially specified
- Use null for truly unknown numeric fields
- Material, dimensions, tolerances go in specifications
- Dates, certifications, delivery requirements go in constraints
- Be precise with quantities
- If information is ambiguous, include it but mark uncertainty"""
        return await self._call_gemini(system_prompt, text)

    async def discover_suppliers(self, requirements_text: str) -> dict:
        system_prompt = """You are an expert procurement consultant. Based on the following sourcing requirements, suggest relevant suppliers.

Return valid JSON:
{
  "suppliers": [
    {
      "name": "Supplier name",
      "location": "City, Country",
      "capabilities": ["manufacturing processes, e.g. CNC machining, sheet metal"],
      "certifications": ["ISO9001", etc],
      "contact": {"email": "if known", "phone": "if known", "website": "if known"},
      "relevance": "brief reason why this supplier fits",
      "is_demo": "built" | "demo" | "coming_later"
    }
  ]
}

Rules:
- Prefer real, known suppliers in the manufacturing/industrial space
- Mark suppliers as "demo" if using sample/illustrative data
- Include 3-8 suppliers per sourcing request
- Capabilities should match the required manufacturing processes
- DO NOT fabricate contact information — leave fields empty if unknown
- Be honest about what is verified vs suggested"""
        return await self._call_gemini(system_prompt, requirements_text)

    async def generate_rfq(self, supplier_name: str, title: str, requirements_text: str) -> dict:
        system_prompt = """Generate a professional RFQ (Request for Quotation) message.

Return valid JSON:
{
  "subject": "RFQ subject line",
  "body": "Complete professional RFQ message body"
}

The RFQ should:
- Be professional and clear
- List all items with quantities and specifications
- Include delivery requirements
- Request unit pricing, MOQ, lead time, payment terms
- Be specific enough for an accurate quote"""

        user_msg = f"Supplier: {supplier_name}\nSourcing Request: {title}\n\nRequirements:\n{requirements_text}"
        return await self._call_gemini(system_prompt, user_msg)

    async def extract_quote(self, requirements_text: str, response_text: str) -> dict:
        system_prompt = """You are an expert procurement assistant. Extract structured quote data from this supplier response.

Return valid JSON:
{
  "unit_prices": [{"item": "item name", "price": 18.40, "currency": "USD"}],
  "total_price": 9200.00,
  "moq": 500,
  "lead_time": "14 days",
  "payment_terms": "Net 30",
  "shipping": "Included",
  "spec_compliance": {
    "item_name": "compliant" | "partial" | "non_compliant" | "not_specified"
  },
  "notes": ["any additional notes"],
  "missing_info": ["information that was expected but not provided"]
}

Rules:
- Extract actual numbers, not ranges when possible
- If a price range is given, use the lower bound
- Flag missing information explicitly
- Assess spec compliance for each requirement"""

        user_msg = f"Sourcing requirements:\n{requirements_text}\n\nSupplier response:\n{response_text}"
        return await self._call_gemini(system_prompt, user_msg)

    async def generate_recommendation(self, title: str, requirements_text: str, quotes_text: str) -> dict:
        system_prompt = """You are an expert procurement advisor. Based on the bid leveling data, recommend the best supplier.

Return valid JSON:
{
  "recommended_supplier_name": "name",
  "reasoning": "Detailed explanation of why this supplier is recommended",
  "key_factors": ["factor 1", "factor 2", "factor 3"],
  "risks": [
    {
      "supplier": "supplier name",
      "risk": "description of risk",
      "severity": "low" | "medium" | "high"
    }
  ],
  "alternatives": [
    {
      "supplier": "name",
      "reason": "why consider this alternative",
      "tradeoff": "what you give up vs the recommended"
    }
  ]
}

Rules:
- Recommend based on total value (price + quality + delivery + reliability)
- Consider specification compliance heavily
- Risks should be specific and actionable
- Reasoning should be explainable to a procurement professional"""

        user_msg = f"Sourcing Request: {title}\n\nRequirements:\n{requirements_text}\n\nSupplier Quotes:\n{quotes_text}"
        return await self._call_gemini(system_prompt, user_msg)

    async def generate_purchase_order(self, supplier_name: str, requirements_text: str, quote_text: str) -> dict:
        system_prompt = """Generate a draft Purchase Order.

Return valid JSON:
{
  "items": [
    {
      "item": "Part name",
      "quantity": 500,
      "unit_price": 18.40,
      "total": 9200.00
    }
  ],
  "subtotal": 9200.00,
  "delivery": "14 days from order",
  "terms": "Net 30",
  "notes": ["any special instructions"]
}

Generate accurate line items matching the approved quote."""

        user_msg = f"Supplier: {supplier_name}\n\nRequirements:\n{requirements_text}\n\nApproved Quote:\n{quote_text}"
        return await self._call_gemini(system_prompt, user_msg)
