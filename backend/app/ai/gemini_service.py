"""Google Gemini AI service — calls the REST API directly via httpx.

No SDK required. Uses the Gemini v1beta generateContent endpoint.
Includes retry with exponential backoff for transient errors.
"""

import json
import asyncio
import httpx
from typing import Optional

from app.ai.base import AIService
from app.config import get_settings


class GeminiAIService(AIService):
    """Google Gemini-powered AI service for sourcing operations."""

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

                if response.status_code in (429, 500, 502, 503, 504):
                    import random
                    delay = min(30.0, self.BASE_DELAY * (2 ** attempt) + random.uniform(0, 2))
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
                await asyncio.sleep(delay)
                last_error = str(e)
                continue

        raise RuntimeError(f"Gemini API failed after {self.MAX_RETRIES} retries: {last_error}")

    async def extract_requirements(self, text: str) -> dict:
        system_prompt = """You are an expert procurement assistant. Analyze the following RFQ/BOM document or text description and extract structured BOM lines and the commercial envelope.

Return valid JSON with this exact structure:
{
  "title": "Brief descriptive title for this sourcing request",
  "rfq_number": "RFQ number if present, else null",
  "requester": "requester name if present, else null",
  "buyer": "buyer/owner if present, else null",
  "project": "project name if present, else null",
  "currency": "ISO currency code if stated, else null",
  "incoterms": "EXW|FCA|FOB|CIF|DAP|DDP if stated, else null",
  "payment_terms": "e.g. Net 30 if stated, else null",
  "quote_validity_days": number or null,
  "notes": "special instructions or null",
  "requirements": [
    {
      "item": "Part/item name",
      "part_number": "e.g. BRKT-101 or null",
      "revision": "e.g. B or null",
      "quantity": 500,
      "material": "e.g. Aluminium 6061-T6 or null",
      "process": "e.g. CNC machining or null",
      "required_date": "date string or null",
      "drawing_reference": "e.g. DWG-4471-B or null",
      "specifications": {
        "material": "...",
        "dimensions": "...",
        "tolerances": "...",
        "finish": "..."
      },
      "constraints": {
        "required_date": "if specified",
        "certifications": ["ISO9001 etc"],
        "other": "any constraints"
      },
      "extraction_confidence": "high" | "medium" | "low"
    }
  ],
  "summary": "Brief description of what this sourcing request covers"
}

Rules:
- Extract ALL line items with their own quantities
- NEVER invent part numbers, drawing references, or commercial values
- Use null for anything not present in the source
- Material, dimensions, tolerances, finish go in specifications
- Mark extraction_confidence "low" when the line is ambiguous or incomplete
- Do not guess currency or incoterms"""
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
      "materials": ["Aluminium", "Stainless Steel"],
      "contact_person": "name or null",
      "contact_email": "email or null",
      "moq": number or null,
      "typical_lead_time": "e.g. 14 days or null",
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
- DO NOT fabricate contact information — leave fields null if unknown
- Be honest about what is verified vs suggested"""
        return await self._call_gemini(system_prompt, requirements_text)

    async def generate_rfq(self, supplier_name: str, title: str, requirements_text: str, commercial_terms: Optional[str] = None) -> dict:
        system_prompt = """Generate a professional RFQ (Request for Quotation) message.

Return valid JSON:
{
  "subject": "RFQ subject line",
  "body": "Complete professional RFQ message body"
}

The RFQ should:
- Be professional and clear
- List all BOM lines with part numbers, quantities, materials, drawings
- Include the commercial terms block if provided (currency, incoterms, payment, validity)
- Request unit pricing WITH price breaks, MOQ, lead time, one-time charges
- State that email responses are acceptable (no supplier portal needed)"""

        user_msg = f"Supplier: {supplier_name}\nSourcing Request: {title}\n\nCommercial terms:\n{commercial_terms or 'Not specified'}\n\nRequirements:\n{requirements_text}"
        return await self._call_gemini(system_prompt, user_msg)

    async def extract_quote(self, requirements_text: str, response_text: str) -> dict:
        system_prompt = """You are an expert procurement assistant. Extract structured quote data from this supplier response. This may be a PDF quote, spreadsheet, or email body.

Return valid JSON:
{
  "quote_number": "supplier's quote number or null",
  "quote_date": "ISO date or null",
  "valid_until": "ISO date or null",
  "currency": "ISO code or null",
  "incoterms": "EXW|FCA|FOB|CIF|DAP|DDP or null",
  "payment_terms": "e.g. Net 30 or null",
  "nre": number or null,
  "tooling": number or null,
  "setup_fee": number or null,
  "freight": number or null,
  "moq": number or null,
  "mpq": number or null,
  "lead_time": "header-level lead time or null",
  "ncnr": true/false or null,
  "line_items": [
    {
      "supplier_part_name": "supplier's own part identifier",
      "quantity": number or null,
      "unit_price": number or null,
      "currency": "or null to use header currency",
      "lead_time": "or null",
      "moq": number or null,
      "price_breaks": [{"qty": 100, "unit_price": 16.90}],
      "quoted_specs": {"material": "...", "tolerances": "...", "finish": "..."},
      "extraction_confidence": "high" | "medium" | "low",
      "source_snippet": "exact quote fragment the value came from",
      "supplier_note": "deviation or exception note or null"
    }
  ],
  "notes": ["supplier notes"],
  "missing_info": ["expected information NOT provided"]
}

Rules:
- Extract ACTUAL numbers only. NEVER invent prices, dates, or terms.
- Anything not stated is null — list it in missing_info instead
- If a line is explicitly declined or not quoted, still create it with unit_price null
- price_breaks only when the supplier actually lists tiers
- source_snippet should quote the exact source text for audit purposes"""
        user_msg = f"Sourcing requirements:\n{requirements_text}\n\nSupplier response:\n{response_text}"
        return await self._call_gemini(system_prompt, user_msg)

    async def draft_follow_up(self, supplier_name: str, rfq_subject: str, days_overdue: int, requirements_text: str = "") -> dict:
        system_prompt = """Draft a short, polite follow-up email for an overdue RFQ response.

Return valid JSON:
{
  "subject": "follow-up subject",
  "body": "email body"
}

Rules:
- Professional, brief, no guilt-tripping
- Acknowledge the response is overdue by N days if N > 0
- Offer a call if anything is unclear
- Ask for a reply even if they cannot quote
- Do not invent new commercial terms"""
        user_msg = f"Supplier: {supplier_name}\nRFQ: {rfq_subject}\nDays overdue: {days_overdue}"
        return await self._call_gemini(system_prompt, user_msg)

    async def generate_recommendation(self, title: str, requirements_text: str, quotes_text: str) -> dict:
        system_prompt = """You are an expert procurement advisor. The bid-leveling engine has already ranked suppliers deterministically (see ranking_data). Your job is to EXPLAIN the recommendation, not compute it.

Return valid JSON:
{
  "recommended_supplier_name": "the rank-1 supplier's name from ranking_data",
  "reasoning": "2-4 sentences explaining WHY this supplier wins on the computed factors",
  "key_factors": ["factor 1", "factor 2"],
  "risks": [{"supplier": "name", "risk": "description", "severity": "low"|"medium"|"high"}],
  "alternatives": [{"supplier": "name", "reason": "when to consider", "tradeoff": "what you give up"}]
}

Rules:
- You MUST pick the rank-1 supplier from ranking_data as recommended_supplier_name
- Explain the numbers: normalized cost, lead time, technical status, completeness
- Risks should reflect actual flagged exceptions and missing data
- Never contradict the deterministic ranking"""
        user_msg = f"Sourcing Request: {title}\n\nRequirements:\n{requirements_text}\n\nranking_data:\n{quotes_text}"
        return await self._call_gemini(system_prompt, user_msg)

    async def generate_purchase_order(self, supplier_name: str, requirements_text: str, quote_text: str) -> dict:
        system_prompt = """Format a draft Purchase Order from the awarded quote lines. All numbers are pre-computed — do not change them.

Return valid JSON:
{
  "items": [{"item": "Part name", "quantity": 500, "unit_price": 18.40, "total": 9200.00}],
  "subtotal": 9200.00,
  "delivery": "lead time text",
  "terms": "payment/incoterm text",
  "notes": ["special instructions"]
}

Rules:
- Copy numbers from the awarded lines exactly
- Do not add fees or taxes that are not in the awarded lines"""

        user_msg = f"Supplier: {supplier_name}\n\nRequirements:\n{requirements_text}\n\nAwarded lines:\n{quote_text}"
        return await self._call_gemini(system_prompt, user_msg)
