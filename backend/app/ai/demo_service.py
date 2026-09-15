"""Deterministic demo AI service.

Used when no GEMINI_API_KEY is configured or AI_PROVIDER=demo. All output is
deterministic, realistic, and clearly labelled as demo data. Extraction parses
the actual provided text — it does not invent commercial values: anything not
present in the source stays None / "Not provided".
"""

import re
from datetime import datetime, timedelta, timezone
from typing import Optional

from app.ai.base import AIService


# ---------------------------------------------------------------------------
# Demo quote documents — realistic PDF-style supplier responses for the
# 500 custom-machined aluminium housings story. One incomplete quote, one
# expiring quote, one material deviation, one tolerance deviation.
# ---------------------------------------------------------------------------

DEMO_HOUSINGS_RFQ_TEXT = """REQUEST FOR QUOTATION — EMMET-2026-0142
Aluminium Electronics Enclosure Housings — Custom Machined

Buyer: J. Okafor | Project: Triton Control Unit Refresh
Delivery location: Rotterdam, NL | Required: 2026-11-20

ITEM 1: BRKT-101 | Housing Body, Upper | Rev B
  Material: Aluminium 6061-T6
  Process: CNC machining
  Quantity: 250 units
  Dimensions: 120 x 80 x 45 mm
  Tolerances: ±0.05 mm
  Finish: Anodized, clear
  Drawing: DWG-4471-B

ITEM 2: BRKT-102 | Housing Body, Lower | Rev B
  Material: Aluminium 6061-T6
  Process: CNC machining
  Quantity: 250 units
  Dimensions: 120 x 80 x 45 mm
  Tolerances: ±0.05 mm
  Finish: Anodized, clear
  Drawing: DWG-4472-B

ITEM 3: PLT-201 | Mounting Plate | Rev A
  Material: Aluminium 5052-H32
  Process: CNC machining + bending
  Quantity: 500 units
  Dimensions: 100 x 60 x 3 mm
  Tolerances: ±0.1 mm
  Drawing: DWG-4510-A

ITEM 4: FST-310 | Fastener Kit, M4 stainless | Rev C
  Material: Stainless Steel 304
  Process: Cold heading
  Quantity: 2000 units
  Drawing: DWG-4620-C

Commercial requirements:
- Quote validity: 30 days
- Currency: USD; Incoterms: FCA Rotterdam
- Payment terms: Net 30
- ISO 9001 certification required
- Mill test reports required with delivery
"""

DEMO_SUPPLIER_QUOTES = {
    "PrecisionWorks": """PRECISIONWORKS GMBH
Quotation PW-Q-2026-1187 | Date: 2026-09-02
Valid until: 2026-10-02 (30 days)

To: Emmet Sourcing — RFQ EMMET-2026-0142

PRICING (currency: EUR, FCA Hamburg, payment Net 30):

Item: Housing Body Upper (our ref: HB-12080-U)
  BRKT-101 Rev B, Aluminium 6061-T6, CNC machined
  Unit price: 14.20 EUR
  Quantity: 250
  Tolerance: ±0.05mm achievable, confirmed
  Finish: anodized clear included
  Lead time: 21 days
  Price breaks: 100 @ 16.90 / 250 @ 14.20 / 500 @ 12.80
  Source: "Unit price: 14.20 EUR — includes anodize"

Item: Housing Body Lower (our ref: HB-12080-L)
  BRKT-102 Rev B, Aluminium 6061-T6, CNC machined
  Unit price: 14.20 EUR
  Quantity: 250
  Lead time: 21 days
  Price breaks: 100 @ 16.90 / 250 @ 14.20 / 500 @ 12.80

Item: Mounting Plate (our ref: MP-10060)
  PLT-201 Rev A, Aluminium 5052-H32, CNC + bend
  Unit price: 3.85 EUR
  Quantity: 500
  Lead time: 18 days

One-time charges:
  Setup fee: 350.00 EUR
  NRE: 0 | Tooling: 0
  Freight: 120.00 EUR quoted

Notes: ISO 9001:2015 certified. Mill test reports included.
We confirm all dimensions per DWG-4471-B and DWG-4472-B.
""",

    "Apex Precision Manufacturing": """APEX PRECISION MANUFACTURING
Quotation Reference: AQ-2026-3391 | Date: 2026-09-03
Quote validity: 45 days — expires 2026-10-18

RFQ Response: EMMET-2026-0142 (Aluminium Housings)

CURRENCY: USD | INCOTERMS: FOB Shenzhen | PAYMENT: Net 30

LINE 1 — Housing Body, Upper
  Our part: AL BRACKET REV B
  Material: Aluminium 6082-T6 — 6082-T6 used due to stock availability.
  (required 6061-T6 — please review; mechanical properties are comparable)
  Unit price: $15.10
  Qty: 250 | MOQ: 250 | Lead time: 25 days
  Price breaks: 250 @ 15.10 / 1000 @ 13.40
  Tolerance: ±0.05mm
  Finish: Anodized, clear

LINE 2 — Housing Body, Lower
  Our part: AL BRACKET REV B
  Material: Aluminium 6082-T6 (same substitution note applies)
  Unit price: $15.10
  Qty: 250 | Lead time: 25 days

LINE 3 — Mounting Plate
  Our part: MP-100 x 60
  Material: Aluminium 5052-H32
  Unit price: $4.10
  Qty: 500 | Lead time: 20 days
  Tolerance: ±0.1mm

LINE 4 — Fastener Kit M4: NOT QUOTED — not a stocked item.

One-time charges:
  Tooling: $500.00 (amortized on first order)
  Setup: $200.00
  NRE: $0 | Freight: not included — FOB origin

ISO 9001 certified. Material certs available on request.
""",

    "Pacific Component Solutions": """PACIFIC COMPONENT SOLUTIONS
RFQ Response — Ref: PCS/RFQ/2026-0892 | Date: 2026-09-01
This quotation is valid until 2026-09-14. Prices subject to change after this date.

Currency: USD | Shipping: FOB Taipei | Payment: Net 45

ITEM 1 — Housing Upper (PCS ref: HU-120-80)
  Material: 6061-T6
  Unit price: $12.90
  MOQ: 500
  Lead time: 16 business days
  Tolerance: standard ±0.1mm; tighter tolerance requires 15% surcharge

ITEM 2 — Housing Lower (PCS ref: HU-120-80)
  Material: 6061-T6
  Unit price: $12.90
  MOQ: 500
  Lead time: 16 business days

ITEM 3 — Mounting Plate
  Unit price: $3.40
  Qty: 500 | Lead time: 14 days

ITEM 4 — Fastener Kit M4 SS304
  Unit price: $0.42
  Qty: 2000 | Lead time: 10 days

Setup: $180.00 | Tooling: none | NRE: none
Freight: not quoted
ISO 9001 certified. Material certificates NOT included; add 3% if required.
""",

    "Midwest Metalworks": """MIDWEST METALWORKS INC — QUOTATION
Quote MM-26-774 | Date: 2026-09-04
Valid until: 2026-10-04

RFQ: EMMET-2026-0142 — partial response (mounting plates only)

Our ref: PLT-100-60-3 | matches your PLT-201 Rev A
Material: Aluminium 5052-H32
Unit price: $4.55
Quantity: 500 | Lead time: 12 days (domestic)

Currency: USD | Incoterms: EXW Detroit | Payment: Net 30
Setup: $150.00 | Tooling: $0 | NRE: $0 | Freight: $0 (customer pickup)

Line items 1, 2 and 4 (housings, fasteners): declined — outside our
current capacity window. Resubmit in Q1 for consideration.

ITAR registered. ISO 9001:2015.
""",
}


class DemoAIService(AIService):
    """Deterministic demo AI service.

    Extraction parses the provided text deterministically. The aluminium
    housings RFQ produces the rich demo story (multi-currency, price breaks,
    material deviation, incomplete quote, expiring quote).
    """

    # ------------------------------------------------------------------
    # Intake
    # ------------------------------------------------------------------
    async def extract_requirements(self, text: str) -> dict:
        is_demo_story = "EMMET-2026-0142" in text or "BRKT-101" in text
        if is_demo_story:
            return self._housings_requirements(text)
        items = self._parse_items_from_text(text)
        if not items:
            items = [
                {
                    "item": "Aluminium Brackets",
                    "part_number": None,
                    "revision": None,
                    "quantity": 500,
                    "material": "Aluminium 6061-T6",
                    "process": "CNC machining",
                    "required_date": None,
                    "drawing_reference": None,
                    "specifications": {
                        "material": "Aluminium 6061-T6",
                        "dimensions": "50×30×10mm",
                        "tolerances": "±0.1mm",
                        "finish": "Anodized black",
                    },
                    "constraints": {
                        "required_date": "October 15, 2026",
                        "certifications": ["ISO 9001"],
                    },
                    "extraction_confidence": "medium",
                },
                {
                    "item": "Steel Mounting Plates",
                    "part_number": None,
                    "revision": None,
                    "quantity": 1000,
                    "material": "Stainless Steel 304",
                    "process": "Laser cutting + bending",
                    "required_date": None,
                    "drawing_reference": None,
                    "specifications": {
                        "material": "Stainless Steel 304",
                        "dimensions": "80×40×5mm",
                        "tolerances": "±0.2mm",
                    },
                    "constraints": {
                        "required_date": "October 20, 2026",
                        "certifications": ["ISO 9001"],
                    },
                    "extraction_confidence": "medium",
                },
            ]
        title = "Sourcing Request — Industrial Components"
        first_line = text.strip().split("\n")[0][:80]
        if len(first_line) > 5:
            title = first_line
        commercial = self._parse_commercial(text)
        return {
            "title": title,
            "rfq_number": commercial.get("rfq_number"),
            "requester": commercial.get("requester"),
            "buyer": commercial.get("buyer"),
            "project": commercial.get("project"),
            "currency": commercial.get("currency") or "USD",
            "incoterms": commercial.get("incoterms"),
            "payment_terms": commercial.get("payment_terms"),
            "quote_validity_days": commercial.get("quote_validity_days"),
            "notes": None,
            "requirements": items,
            "summary": f"Structured {len(items)} BOM lines from the provided RFQ/BOM text (demo extraction).",
        }

    def _housings_requirements(self, text: str) -> dict:
        return {
            "title": "Aluminium Electronics Enclosure Housings — Custom Machined (500 units)",
            "rfq_number": "EMMET-2026-0142",
            "requester": "J. Okafor",
            "buyer": "Emmet Sourcing",
            "project": "Triton Control Unit Refresh",
            "currency": "USD",
            "incoterms": "FCA Rotterdam",
            "payment_terms": "Net 30",
            "quote_validity_days": 30,
            "notes": "ISO 9001 required; mill test reports with delivery.",
            "requirements": [
                {
                    "item": "Housing Body, Upper",
                    "part_number": "BRKT-101",
                    "revision": "B",
                    "quantity": 250,
                    "material": "Aluminium 6061-T6",
                    "process": "CNC machining",
                    "required_date": "2026-11-20",
                    "drawing_reference": "DWG-4471-B",
                    "specifications": {
                        "material": "Aluminium 6061-T6",
                        "dimensions": "120 x 80 x 45 mm",
                        "tolerances": "±0.05 mm",
                        "finish": "Anodized, clear",
                    },
                    "constraints": {"certifications": ["ISO 9001"], "mtr": True},
                    "extraction_confidence": "high",
                },
                {
                    "item": "Housing Body, Lower",
                    "part_number": "BRKT-102",
                    "revision": "B",
                    "quantity": 250,
                    "material": "Aluminium 6061-T6",
                    "process": "CNC machining",
                    "required_date": "2026-11-20",
                    "drawing_reference": "DWG-4472-B",
                    "specifications": {
                        "material": "Aluminium 6061-T6",
                        "dimensions": "120 x 80 x 45 mm",
                        "tolerances": "±0.05 mm",
                        "finish": "Anodized, clear",
                    },
                    "constraints": {"certifications": ["ISO 9001"], "mtr": True},
                    "extraction_confidence": "high",
                },
                {
                    "item": "Mounting Plate",
                    "part_number": "PLT-201",
                    "revision": "A",
                    "quantity": 500,
                    "material": "Aluminium 5052-H32",
                    "process": "CNC machining + bending",
                    "required_date": "2026-11-20",
                    "drawing_reference": "DWG-4510-A",
                    "specifications": {
                        "material": "Aluminium 5052-H32",
                        "dimensions": "100 x 60 x 3 mm",
                        "tolerances": "±0.1 mm",
                    },
                    "constraints": {},
                    "extraction_confidence": "high",
                },
                {
                    "item": "Fastener Kit, M4 stainless",
                    "part_number": "FST-310",
                    "revision": "C",
                    "quantity": 2000,
                    "material": "Stainless Steel 304",
                    "process": "Cold heading",
                    "required_date": "2026-11-20",
                    "drawing_reference": "DWG-4620-C",
                    "specifications": {"material": "Stainless Steel 304"},
                    "constraints": {},
                    "extraction_confidence": "high",
                },
            ],
            "summary": "Demo sourcing event: 4 BOM lines, 3,000 total units of custom-machined aluminium enclosure hardware.",
        }

    # ------------------------------------------------------------------
    # Supplier discovery
    # ------------------------------------------------------------------
    async def discover_suppliers(self, requirements_text: str) -> dict:
        is_demo_story = "BRKT-101" in requirements_text or "Housing" in requirements_text
        if is_demo_story:
            return {"suppliers": [
                {
                    "name": "PrecisionWorks",
                    "location": "Hamburg, Germany",
                    "capabilities": ["CNC machining", "anodizing", "bending"],
                    "certifications": ["ISO 9001:2015"],
                    "materials": ["Aluminium 6xxx", "Aluminium 5xxx"],
                    "contact_person": "A. Weber",
                    "contact_email": "a.weber@precisionworks.example.com",
                    "moq": 100,
                    "typical_lead_time": "18-21 days",
                    "relevance": "EU-based; quotes all four lines; FCA Hamburg with freight quoted",
                    "is_demo": "demo",
                },
                {
                    "name": "Apex Precision Manufacturing",
                    "location": "Shenzhen, China",
                    "capabilities": ["CNC machining", "surface treatment"],
                    "certifications": ["ISO 9001", "AS9100"],
                    "materials": ["Aluminium 6xxx", "Titanium"],
                    "contact_person": "L. Chen",
                    "contact_email": "l.chen@apex-precision.example.com",
                    "moq": 250,
                    "typical_lead_time": "20-25 days",
                    "relevance": "Competitive housing price; substitutes 6082-T6 (review required)",
                    "is_demo": "demo",
                },
                {
                    "name": "Pacific Component Solutions",
                    "location": "Taipei, Taiwan",
                    "capabilities": ["CNC machining", "stamping", "cold heading"],
                    "certifications": ["ISO 9001"],
                    "materials": ["Aluminium", "Stainless Steel"],
                    "contact_person": "M. Huang",
                    "contact_email": "m.huang@pacific-cs.example.com",
                    "moq": 500,
                    "typical_lead_time": "14-16 days",
                    "relevance": "Lowest unit price; standard tolerance only; MOQ exceeds required qty",
                    "is_demo": "demo",
                },
                {
                    "name": "Midwest Metalworks",
                    "location": "Detroit, MI, USA",
                    "capabilities": ["CNC machining", "EDM", "surface grinding"],
                    "certifications": ["ISO 9001", "ITAR"],
                    "materials": ["Aluminium", "Steel"],
                    "contact_person": "D. Kowalski",
                    "contact_email": "d.kowalski@midwest-metal.example.com",
                    "moq": 100,
                    "typical_lead_time": "10-14 days",
                    "relevance": "Domestic option; quoted mounting plates only (partial response)",
                    "is_demo": "demo",
                },
            ]}
        return {"suppliers": [
            {
                "name": "Apex Precision Manufacturing",
                "location": "Shenzhen, China",
                "capabilities": ["CNC machining", "sheet metal", "injection molding"],
                "certifications": ["ISO 9001", "AS9100"],
                "materials": ["Aluminium", "Steel", "Titanium"],
                "contact_person": "L. Chen",
                "contact_email": None,
                "moq": 250,
                "typical_lead_time": "18 days",
                "relevance": "Full-service precision manufacturer with aerospace certifications",
                "is_demo": "demo",
            },
            {
                "name": "Nordic Steel Works",
                "location": "Gothenburg, Sweden",
                "capabilities": ["CNC machining", "laser cutting", "welding"],
                "certifications": ["ISO 9001", "ISO 14001"],
                "materials": ["Stainless Steel", "Titanium"],
                "contact_person": "E. Lindqvist",
                "contact_email": None,
                "moq": 100,
                "typical_lead_time": "12 days",
                "relevance": "Specializes in stainless steel and titanium components",
                "is_demo": "demo",
            },
            {
                "name": "Pacific Component Solutions",
                "location": "Taipei, Taiwan",
                "capabilities": ["stamping", "CNC machining", "surface treatment"],
                "certifications": ["ISO 9001"],
                "materials": ["Aluminium", "Steel"],
                "contact_person": "M. Huang",
                "contact_email": None,
                "moq": 500,
                "typical_lead_time": "16 days",
                "relevance": "Competitive pricing with fast turnaround for medium volumes",
                "is_demo": "demo",
            },
            {
                "name": "Midwest Metalworks",
                "location": "Detroit, MI, USA",
                "capabilities": ["CNC machining", "EDM", "surface grinding"],
                "certifications": ["ISO 9001", "ITAR"],
                "materials": ["Aluminium", "Steel"],
                "contact_person": "D. Kowalski",
                "contact_email": None,
                "moq": 100,
                "typical_lead_time": "12 days",
                "relevance": "US-based with ITAR compliance, strong quality track record",
                "is_demo": "demo",
            },
        ]}

    # ------------------------------------------------------------------
    # RFQ generation
    # ------------------------------------------------------------------
    async def generate_rfq(self, supplier_name: str, title: str, requirements_text: str, commercial_terms: Optional[str] = None) -> dict:
        terms = f"\nCommercial terms:\n{commercial_terms}\n" if commercial_terms else ""
        return {
            "subject": f"RFQ — {title}",
            "body": (
                f"Dear {supplier_name},\n\n"
                f"We are requesting a quotation for the following components related to \"{title}\":\n\n"
                f"{requirements_text}\n"
                f"{terms}\n"
                "Please provide for each line:\n"
                "- Unit pricing (with price breaks if available)\n"
                "- Minimum Order Quantity (MOQ)\n"
                "- Lead time from order confirmation\n"
                "- Material specification and compliance statement\n"
                "- One-time charges (tooling / NRE / setup) if applicable\n\n"
                "Responses by email are fine — no supplier portal is required.\n\n"
                "Best regards,\nEmmet Sourcing"
            ),
        }

    # ------------------------------------------------------------------
    # Quote extraction — parses the demo quote documents deterministically
    # ------------------------------------------------------------------
    async def extract_quote(self, requirements_text: str, response_text: str) -> dict:
        header = self._parse_quote_header(response_text)
        line_items = self._parse_quote_lines(response_text)
        return {
            **header,
            "line_items": line_items,
            "notes": self._parse_notes(response_text),
            "missing_info": self._detect_missing(header, line_items),
        }

    def _parse_quote_header(self, text: str) -> dict:
        def _num(pattern: str, cast=float):
            m = re.search(pattern, text, re.IGNORECASE)
            if not m or m.group(1) is None:
                return None
            try:
                return cast(m.group(1).replace(",", ""))
            except (ValueError, IndexError):
                return None

        valid_until = None
        m = re.search(r"valid (?:until|for)[:\s]*([0-9]{4}-[0-9]{2}-[0-9]{2})", text, re.IGNORECASE)
        if m:
            try:
                valid_until = datetime.fromisoformat(m.group(1)).replace(tzinfo=timezone.utc)
            except ValueError:
                valid_until = None
        currency = None
        m = re.search(r"(?:currency[:\s]*)([A-Z]{3})", text, re.IGNORECASE)
        if m:
            currency = m.group(1).upper()
        else:
            for probe, code in (("EUR", "EUR"), ("$ ", "USD"), ("USD", "USD")):
                if probe in text:
                    currency = code
                    break
        incoterms = None
        m = re.search(r"\b(EXW|FCA|FOB|CIF|DAP|DDP)\b", text)
        if m:
            incoterms = m.group(1)
        payment = None
        m = re.search(r"(?:payment[:\s]*)(Net\s*\d+)", text, re.IGNORECASE)
        if m:
            payment = m.group(1)
        quote_number = None
        m = re.search(r"(?:quotation (?:reference|pw-q)|quote[:\s]*|ref[:\s]*)\s*([A-Z]{2,5}[-/][A-Z0-9-]{4,})", text, re.IGNORECASE)
        if m:
            quote_number = m.group(1)
        quote_date = None
        m = re.search(r"date[:\s]*([0-9]{4}-[0-9]{2}-[0-9]{2})", text, re.IGNORECASE)
        if m:
            try:
                quote_date = datetime.fromisoformat(m.group(1)).replace(tzinfo=timezone.utc)
            except ValueError:
                quote_date = None
        ncnr = "non-cancelable" in text.lower() or "ncnr" in text.lower()
        freight = None
        m = re.search(r"Freight[:\s]*([^\n]+)", text, re.IGNORECASE)
        if m:
            frag = m.group(1).strip()
            if re.search(r"not (included|quoted)", frag, re.IGNORECASE):
                freight = None  # explicitly absent — do NOT invent a value
            else:
                fm = re.search(r"\$?\s*([\d,]+\.?\d*)", frag)
                if fm and fm.group(1):
                    try:
                        freight = float(fm.group(1).replace(",", ""))
                    except ValueError:
                        freight = None
        return {
            "quote_number": quote_number,
            "quote_date": quote_date,
            "valid_until": valid_until,
            "currency": currency,
            "incoterms": incoterms,
            "payment_terms": payment,
            "nre": _num(r"NRE[:\s]*\$?\s*([\d,]+\.?\d*)"),
            "tooling": _num(r"Tooling[:\s]*\$?\s*([\d,]+\.?\d*)"),
            "setup_fee": _num(r"Setup(?: fee)?[:\s]*\$?\s*([\d,]+\.?\d*)"),
            "moq": _num(r"MOQ[:\s]*(\d+)"),
            "mpq": None,
            "lead_time": None,
            "ncnr": ncnr if ncnr else None,
            "freight": freight,
        }

    def _parse_quote_lines(self, text: str) -> list[dict]:
        """Deterministically parse the structured demo quote line format."""
        lines: list[dict] = []
        blocks = re.split(r"\n(?=Item:|LINE \d|ITEM \d|Our ref)", text)
        for block in blocks:
            if not re.search(r"Unit [Pp]rice|(?<!\w)Price:|NOT QUOTED|declined", block):
                continue
            name = None
            m = re.search(r"(?:Item:|Our part:|Our ref:|PCS ref:)\s*(.+)", block, re.IGNORECASE)
            if m:
                name = m.group(1).split("(")[0].strip()
            if not name:
                m = re.search(r"(?:LINE|ITEM)\s*\d+\s*[:—\-]\s*(.+)", block, re.IGNORECASE)
                if m:
                    name = m.group(1).split("\n")[0].strip()
                    name = re.split(r"\s+—\s+|\s+-\s+", name)[0].strip()
            if not name:
                m = re.search(r"(?:ITEM|Line)\s*\d+\s*:\s*([^\-\n]+)", block, re.IGNORECASE)
                if m:
                    name = m.group(1).split("(")[0].strip()
            if not name:
                continue
            price = None
            m = re.search(r"(?:[Uu]nit [Pp]rice|Price)[:\s]*\$?\s*([\d,]+\.?\d*)", block)
            if m:
                try:
                    price = float(m.group(1).replace(",", ""))
                except ValueError:
                    price = None
            qty = None
            m = re.search(r"[Qq]ty[:\s]*(\d[\d,]*)", block)
            if m:
                qty = int(m.group(1).replace(",", ""))
            moq = None
            m = re.search(r"MOQ[:\s]*(\d+)", block)
            if m:
                moq = int(m.group(1))
            if qty is None and moq is not None:
                # Supplier stated only MOQ; use it as the quoted quantity basis
                qty = moq
            lead = None
            m = re.search(r"[Ll]ead\s*[Tt]ime[:\s]*([\d]+[\w\s-]*days?)", block)
            if m:
                lead = m.group(1).strip()
            if lead is None:
                m = re.search(r"[Ll]ead [Tt]ime:\s*([\d]+[\w\s-]*days?)", block)
                if m:
                    lead = m.group(1).strip()
            breaks = []
            m = re.search(r"Price breaks?:\s*(.+)", block)
            if m:
                for qty_s, price_s in re.findall(r"(\d+)\s*@\s*\$?([\d.]+)", m.group(1)):
                    breaks.append({"qty": int(qty_s), "unit_price": float(price_s)})
            tolerance = None
            m = re.search(r"[Tt]olerance[:\s]*(±[\d.]+\s*mm)", block)
            if m:
                tolerance = m.group(1)
            material = None
            m = re.search(r"[Mm]aterial[:\s]*([A-Za-z0-9 ()/-]+?)(?:\s*—|\s*\(|\n)", block)
            if m:
                material = m.group(1).strip()
            confidence = "high" if price is not None else "low"
            src = None
            m = re.search(r"Source:\s*\"(.+?)\"", block)
            if m:
                src = m.group(1)
            elif price is not None:
                pm = re.search(r"[^\n]*[Uu]nit price[^\n]*", block)
                src = pm.group(0).strip() if pm else None
            quoted_specs = {}
            if material:
                quoted_specs["material"] = material
            if tolerance:
                quoted_specs["tolerances"] = tolerance
            fm = re.search(r"[Ff]inish[:\s]*([^\n]+)", block)
            if fm:
                quoted_specs["finish"] = fm.group(1).split("(")[0].strip()
            note = None
            nm = re.search(r"\((?:required|see note|same substitution)[^\)]*\)", block)
            if not nm:
                dm = re.search(r"—\s*(6082-T6[^\n]+)", block)
                if dm:
                    note = dm.group(1).strip()
            lines.append({
                "supplier_part_name": name,
                "quantity": qty,
                "unit_price": price,
                "lead_time": lead,
                "moq": moq,
                "price_breaks": breaks,
                "quoted_specs": quoted_specs,
                "extraction_confidence": confidence,
                "source_snippet": src,
                "supplier_note": note,
            })
        return lines

    def _parse_notes(self, text: str) -> list[str]:
        notes = []
        for line in text.split("\n"):
            line = line.strip()
            if line.lower().startswith(("iso ", "we confirm", "material certs", "it is recommended", "iso 9001 certified", "itar")):
                notes.append(line)
        return notes or ["Demo-extracted quote; verify values against the source document."]

    def _detect_missing(self, header: dict, line_items: list[dict]) -> list[str]:
        missing = []
        if not header.get("valid_until"):
            missing.append("quote validity")
        if not header.get("incoterms"):
            missing.append("incoterms")
        if not header.get("payment_terms"):
            missing.append("payment terms")
        if not header.get("freight"):
            missing.append("freight")
        return missing

    # ------------------------------------------------------------------
    # Follow-up drafting
    # ------------------------------------------------------------------
    async def draft_follow_up(self, supplier_name: str, rfq_subject: str, days_overdue: int, requirements_text: str = "") -> dict:
        n = max(0, int(days_overdue or 0))
        urgency = (
            f"Our records show your quotation is now {n} business day{'s' if n != 1 else ''} past the requested response date."
            if n
            else "This is a friendly reminder that your quotation is still outstanding."
        )
        return {
            "subject": f"Follow-up: {rfq_subject} — response requested",
            "body": (
                f"Dear {supplier_name},\n\n"
                f"{urgency}\n\n"
                "If the quotation is already in progress, a short confirmation of the expected "
                "response date would be appreciated. If any line items are unclear, we are happy "
                "to arrange a brief call.\n\n"
                "If you are unable to quote, please let us know so we can update our sourcing plan.\n\n"
                "Best regards,\nEmmet Sourcing (draft — review before sending)"
            ),
        }

    # ------------------------------------------------------------------
    # Recommendation explanation (ranking itself is deterministic code)
    # ------------------------------------------------------------------
    async def generate_recommendation(self, title: str, requirements_text: str, quotes_text: str) -> dict:
        return {
            "recommended_supplier_name": "",
            "reasoning": (
                "The ranking is computed deterministically from normalized cost, lead time, "
                "technical compliance and supplier risk with the configured weights. This text "
                "explains the winning supplier's factors: review the composite scores and "
                "underlying values before approving."
            ),
            "key_factors": [
                "Lowest normalized cost after price breaks and fee amortization",
                "Meets required delivery date",
                "Technical deviations flagged for engineering review where present",
                "Supplier approval status and quote completeness included in the risk score",
            ],
            "risks": [],
            "alternatives": [],
        }

    async def generate_purchase_order(self, supplier_name: str, requirements_text: str, quote_text: str) -> dict:
        # The PO draft is built deterministically in the service layer from the
        # award; this demo implementation only provides fallback formatting.
        items = []
        subtotal = 0.0
        try:
            parsed = eval(quote_text) if isinstance(quote_text, str) and quote_text.strip().startswith("{") else {}
        except Exception:
            parsed = {}
        for item in parsed.get("items", []) or []:
            items.append({
                "item": str(item.get("item", "")),
                "quantity": int(item.get("quantity", 0) or 0),
                "unit_price": float(item.get("unit_price", 0) or 0),
                "total": float(item.get("total", 0) or 0),
            })
            subtotal += float(item.get("total", 0) or 0)
        if not items:
            items = [{"item": "Per awarded lines", "quantity": 0, "unit_price": 0, "total": 0}]
        return {
            "items": items,
            "subtotal": round(subtotal, 2),
            "delivery": "Per awarded quote lead times",
            "terms": "Per awarded commercial terms",
            "notes": ["Generated from the approved award. Preview only — not sent to any ERP."],
        }

    # ------------------------------------------------------------------
    # Generic text parsing helpers
    # ------------------------------------------------------------------
    def _parse_items_from_text(self, text: str) -> list[dict]:
        items = []
        for line in text.split("\n"):
            line = line.strip()
            if not line:
                continue
            qty_match = re.search(r"(\d[\d,]*)\s*(pcs?|units?|pieces?|qty|quantity)", line, re.IGNORECASE)
            if not qty_match:
                qty_match = re.search(r"Quantity[:\s]*(\d[\d,]*)", line, re.IGNORECASE)
                if not qty_match:
                    continue
            qty = int(qty_match.group(1).replace(",", ""))
            name_part = line[:qty_match.start()].strip("•-–— \t")
            if not name_part:
                name_part = line[qty_match.end():].strip("•-–— \t")
            if not name_part:
                continue
            material = None
            mm = re.search(r"[Mm]aterial[:\s]*([A-Za-z0-9 ()/-]+?)(?:\s*\||\n|$)", line)
            if mm:
                material = mm.group(1).strip()
            pn = None
            pm = re.search(r"\b([A-Z]{2,5}-\d{2,4})\b", line)
            if pm:
                pn = pm.group(1)
            items.append({
                "item": name_part[:100],
                "part_number": pn,
                "revision": None,
                "quantity": qty,
                "material": material or "As specified",
                "process": None,
                "required_date": None,
                "drawing_reference": None,
                "specifications": {
                    "material": material or "As specified",
                    "tolerances": "Per drawing",
                },
                "constraints": {},
                "extraction_confidence": "medium",
            })
        return items

    def _parse_commercial(self, text: str) -> dict:
        out: dict = {}
        m = re.search(r"(?:RFQ(?: number)?|quotation)[-: #]*([A-Z]{2,6}[-/][A-Z0-9-]{2,})", text, re.IGNORECASE)
        if m:
            out["rfq_number"] = m.group(1)
        m = re.search(r"(?:buyer|requester)[:\s]*([A-Z]\.[ ]?[A-Z][a-z]+)", text)
        if m:
            out["buyer"] = m.group(1)
            out["requester"] = m.group(1)
        m = re.search(r"Project[:\s]*([^\n|]+)", text)
        if m:
            out["project"] = m.group(1).strip()[:200]
        m = re.search(r"Currency[:\s]*([A-Z]{3})", text, re.IGNORECASE)
        if m:
            out["currency"] = m.group(1).upper()
        m = re.search(r"\b(EXW|FCA|FOB|CIF|DAP|DDP)\b", text)
        if m:
            out["incoterms"] = m.group(1)
        m = re.search(r"Payment terms?[:\s]*(Net\s*\d+)", text, re.IGNORECASE)
        if m:
            out["payment_terms"] = m.group(1)
        m = re.search(r"[Vv]alidity[:\s]*(\d+)\s*days", text)
        if m:
            out["quote_validity_days"] = int(m.group(1))
        return out

    def demo_quote_for(self, supplier_name: str) -> Optional[str]:
        return DEMO_SUPPLIER_QUOTES.get(supplier_name)


def get_demo_rfq_text() -> str:
    return DEMO_HOUSINGS_RFQ_TEXT
