REQUIREMENT_EXTRACTION_PROMPT = """You are an expert procurement assistant. Analyze the following RFQ/BOM document or text description and extract structured requirements.

Return JSON with this exact structure:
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
- Use reasonable defaults for unspecified numeric fields (set to null if truly unknown)
- Material, dimensions, tolerances should go in specifications
- Dates, certifications, delivery requirements should go in constraints
- Be precise with quantities
- If information is ambiguous, include it but mark uncertainty in the specs"""

SUPPLIER_DISCOVERY_PROMPT = """You are an expert procurement consultant. Based on the following sourcing requirements, suggest relevant suppliers.

Requirements:
{requirements}

For each requirement, identify potential suppliers. Return JSON:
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
- DO NOT fabricate contact information - leave empty if unknown"""

RFQ_GENERATION_PROMPT = """Generate a professional RFQ (Request for Quotation) message for the following supplier.

Supplier: {supplier_name}
Sourcing Request: {title}
Requirements:
{requirements_text}

Return JSON:
{
  "subject": "RFQ subject line",
  "body": "Complete professional RFQ message body"
}

The RFQ should:
- Be professional and clear
- List all items with quantities and specifications
- Include delivery requirements
- Request unit pricing, MOQ, lead time, payment terms
- Be specific enough for the supplier to provide an accurate quote"""

QUOTE_EXTRACTION_PROMPT = """You are an expert procurement assistant. Extract structured quote data from this supplier response document.

Sourcing requirements for context:
{requirements_text}

Supplier response:
{response_text}

Return JSON:
{
  "unit_prices": [{"item": "item name", "price": 18.40, "currency": "USD"}],
  "total_price": 9200.00,
  "moq": 500,
  "lead_time": "14 days",
  "payment_terms": "Net 30",
  "shipping": "Included / Extra / $X",
  "spec_compliance": {
    "item_name": "compliant" | "partial" | "non_compliant" | "not_specified"
  },
  "notes": ["any additional notes or caveats"],
  "missing_info": ["list of information that was expected but not provided"]
}

Rules:
- Extract actual numbers, not ranges when possible
- If a price range is given, use the lower bound
- Flag missing information explicitly
- Spec compliance should assess each requirement against what the supplier states"""

RECOMMENDATION_PROMPT = """You are an expert procurement advisor. Based on the bid leveling data, recommend the best supplier.

Sourcing Request: {title}
Requirements: {requirements_text}

Supplier Quotes:
{quotes_text}

Return JSON:
{
  "recommended_supplier_id": "uuid",
  "recommended_supplier_name": "name",
  "reasoning": "Detailed explanation of why this supplier is recommended",
  "key_factors": [
    "factor 1",
    "factor 2",
    "factor 3"
  ],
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
- Alternatives should be genuine alternatives, not just the second-best
- Reasoning should be explainable to a procurement professional"""

PO_GENERATION_PROMPT = """Generate a draft Purchase Order based on the approved recommendation.

Supplier: {supplier_name}
Requirements: {requirements_text}
Approved Quote: {quote_text}

Return JSON:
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
  "notes": ["any special instructions or terms"]
}

Generate accurate line items matching the approved quote."""
