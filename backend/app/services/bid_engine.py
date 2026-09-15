"""Deterministic sourcing engine.

All arithmetic, matching, completeness and status calculations live here so
they are testable and independent of any LLM. The AI layer may assist
extraction and drafting, but these functions decide:

- line-item matching between BOM requirements and quoted lines
- quote completeness
- technical specification checks (pass / warning / fail / insufficient_info)
- normalized total cost (price breaks, NRE/tooling/setup amortization, FX)
- outreach states (overdue, follow-up)
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from typing import Any, Optional

# ---------------------------------------------------------------------------
# Configurable demo FX rates (base USD). Explicitly labelled as demo rates in
# the API response; live FX is a P2 integration.
DEMO_FX_RATES: dict[str, float] = {
    "USD": 1.0,
    "EUR": 0.92,
    "SGD": 1.34,
    "MYR": 4.70,
    "RMB": 7.15,
    "CNY": 7.15,
    "GBP": 0.79,
}

# Incoterm adjustments applied to normalized cost when freight is not quoted.
# Conservative demonstration factors, clearly labelled as estimates.
INCOTERM_FACTORS: dict[str, float] = {
    "EXW": 1.08,  # buyer must arrange transport
    "FCA": 1.06,
    "FOB": 1.04,
    "CIF": 1.01,
    "DAP": 1.0,
    "DDP": 1.0,
}


@dataclass
class MatchResult:
    requirement_id: Optional[str]
    status: str  # matched / possible / unmatched
    confidence: int  # 0-100
    method: str  # part_number / drawing / semantic / manual


@dataclass
class FieldCheck:
    field: str
    status: str  # pass / warning / fail / insufficient_info
    required: str
    quoted: Optional[str]
    note: str = ""


@dataclass
class TechnicalCheckResult:
    status: str  # pass / warning / fail / insufficient_info
    checks: list[FieldCheck] = field(default_factory=list)
    deviations: list[dict] = field(default_factory=list)


@dataclass
class NormalizedCost:
    """Normalized comparable cost for one quote against one BOM requirement."""

    currency: str
    fx_rate: float
    fx_is_demo: bool
    unit_price_original: Optional[float]
    unit_price_base: Optional[float]
    line_total_base: Optional[float]
    amortized_fees_per_unit_base: float  # NRE/tooling/setup spread over quantity
    incoterm_factor: float
    landed_estimate_base: Optional[float]
    landed_is_estimate: bool
    applied_price_break: Optional[dict] = None
    warnings: list[str] = field(default_factory=list)
    complete: bool = True  # False when landing cost cannot be computed


# ---------------------------------------------------------------------------
# Line-item matching
# ---------------------------------------------------------------------------

_STOP_TOKENS = {"rev", "rev.", "a", "b", "c", "of", "the", "and", "per", "qty", "pcs", "units"}


def _tokens(value: str) -> set[str]:
    value = value.lower().replace("-", " ").replace("_", " ")
    return {t for t in re.split(r"\s+", value) if t and t not in _STOP_TOKENS}


def match_line_item(
    requirement: Any,
    supplier_part_name: str,
    drawing_reference: Optional[str] = None,
) -> MatchResult:
    """Match a supplier quote line to a BOM requirement deterministically.

    Priority: exact part number > drawing reference > token overlap.
    """
    req_pn = (getattr(requirement, "part_number", None) or "").strip().lower()
    sup_pn = (supplier_part_name or "").strip().lower()

    if req_pn and sup_pn and req_pn == sup_pn:
        return MatchResult(getattr(requirement, "id", None), "matched", 100, "part_number")
    # Supplier often prefixes part numbers, e.g. "BRKT-101 REV B" vs "BRKT-101"
    if req_pn and sup_pn and (sup_pn.startswith(req_pn) or sup_pn.endswith(req_pn)):
        return MatchResult(getattr(requirement, "id", None), "matched", 95, "part_number")

    req_dwg = (getattr(requirement, "drawing_reference", None) or "").strip().lower()
    sup_dwg = (drawing_reference or "").strip().lower()
    if req_dwg and sup_dwg and (req_dwg == sup_dwg or req_dwg in sup_dwg or sup_dwg in req_dwg):
        return MatchResult(getattr(requirement, "id", None), "matched", 90, "drawing")

    if not req_pn:
        # No part number on the BOM line; fall back to semantic token overlap.
        req_tokens = _tokens(getattr(requirement, "item", "") or "")
        sup_tokens = _tokens(supplier_part_name)
        if not req_tokens or not sup_tokens:
            return MatchResult(getattr(requirement, "id", None), "unmatched", 0, "semantic")
        overlap = req_tokens & sup_tokens
        confidence = int(100 * len(overlap) / max(len(req_tokens | sup_tokens), 1))
        if confidence >= 60:
            return MatchResult(getattr(requirement, "id", None), "matched", confidence, "semantic")
        if confidence >= 35:
            return MatchResult(getattr(requirement, "id", None), "possible", confidence, "semantic")
        return MatchResult(getattr(requirement, "id", None), "unmatched", confidence, "semantic")

    # Requirement has a part number: partial containment on tokens
    req_tokens = _tokens(req_pn)
    sup_tokens = _tokens(sup_pn)
    overlap = req_tokens & sup_tokens
    if overlap:
        confidence = int(100 * len(overlap) / max(len(req_tokens | sup_tokens), 1))
        if confidence >= 60:
            return MatchResult(getattr(requirement, "id", None), "matched", confidence, "part_number")
        if confidence >= 30:
            return MatchResult(getattr(requirement, "id", None), "possible", confidence, "part_number")
    return MatchResult(getattr(requirement, "id", None), "unmatched", 0, "part_number")


# ---------------------------------------------------------------------------
# Technical specification checking
# ---------------------------------------------------------------------------

_MATERIAL_ALIASES = {
    "6061-t6": ["6061-t6", "6061 t6", "6061t6", "al 6061-t6", "6061"],
    "6082-t6": ["6082-t6", "6082 t6", "6082"],
    "316l": ["316l", "316 l", "ss316l", "stainless 316l"],
    "304": ["304", "ss304", "stainless 304", "304l"],
    "ti-6al-4v": ["ti-6al-4v", "grade 5", "grade5", "ti6al4v"],
    "1018": ["1018", "steel 1018"],
    "4140": ["4140", "steel 4140"],
}

_TOLERANCE_RE = re.compile(r"±\s*(\d*\.?\d+)\s*(mm|um|µm)?", re.IGNORECASE)


def _norm_material(value: Optional[str]) -> Optional[str]:
    if not value:
        return None
    v = value.lower().replace("aluminium", "aluminum")
    for canonical, aliases in _MATERIAL_ALIASES.items():
        for alias in aliases:
            if alias in v:
                return canonical
    # Fall back to loose token match
    tokens = _tokens(value)
    for canonical, aliases in _MATERIAL_ALIASES.items():
        for alias in aliases:
            if _tokens(alias) & tokens:
                return canonical
    return v or None


def _tolerance_value(value: Optional[str]) -> Optional[float]:
    if not value:
        return None
    m = _TOLERANCE_RE.search(value)
    if not m:
        return None
    number = float(m.group(1))
    unit = (m.group(2) or "mm").lower()
    if unit in ("um", "µm"):
        number /= 1000.0
    return number


def _check_field(field_name: str, required: Optional[str], quoted: Optional[str], supplier_note: str = "") -> FieldCheck:
    if required is None or str(required).strip() == "":
        return FieldCheck(field_name, "pass", "-", quoted, "Not a constrained field on this line")
    if quoted is None or str(quoted).strip() == "":
        return FieldCheck(field_name, "insufficient_info", str(required), None, "Not provided by supplier")
    req_n = _norm_material(required)
    quo_n = _norm_material(quoted)
    if field_name == "material":
        if req_n and quo_n and req_n == quo_n:
            return FieldCheck(field_name, "pass", str(required), str(quoted))
        return FieldCheck(
            field_name, "fail", str(required), str(quoted),
            supplier_note or "Quoted material differs from required specification",
        )
    if field_name == "tolerances":
        req_t = _tolerance_value(required)
        quo_t = _tolerance_value(quoted)
        if req_t is not None and quo_t is not None:
            if quo_t <= req_t:
                return FieldCheck(field_name, "pass", str(required), str(quoted))
            return FieldCheck(field_name, "fail", str(required), str(quoted), f"Quoted tolerance ±{quo_t}mm is looser than required ±{req_t}mm")
        return FieldCheck(field_name, "insufficient_info", str(required), str(quoted), "Tolerance could not be parsed")
    # Generic string comparison
    if _norm_material(required) == _norm_material(quoted):
        return FieldCheck(field_name, "pass", str(required), str(quoted))
    if field_name in ("process", "finish"):
        req_tokens = _tokens(str(required))
        quo_tokens = _tokens(str(quoted))
        overlap = req_tokens & quo_tokens
        if overlap:
            return FieldCheck(field_name, "warning", str(required), str(quoted), "Partial match — review")
        return FieldCheck(field_name, "warning", str(required), str(quoted), "Quoted value differs from requirement — review")
    return FieldCheck(field_name, "insufficient_info", str(required), str(quoted), "Automated comparison unavailable")


_SPEC_FIELDS = ("material", "dimensions", "tolerances", "finish", "process", "certifications", "revision")


def check_technical_compliance(
    requirement: Any,
    quoted_specs: dict[str, Any],
    supplier_note: str = "",
) -> TechnicalCheckResult:
    """Compare a requirement against what the supplier actually quoted.

    Never claims compliance when the quote omits information: omitted fields
    produce 'insufficient_info', which surfaces to the buyer.
    """
    specs = getattr(requirement, "specifications", None) or {}
    checks: list[FieldCheck] = []
    for field_name in _SPEC_FIELDS:
        required = specs.get(field_name)
        if required is None:
            continue
        quoted = quoted_specs.get(field_name)
        checks.append(_check_field(field_name, required, quoted, supplier_note))
    if not checks:
        return TechnicalCheckResult("insufficient_info", checks, [])
    if any(c.status == "fail" for c in checks):
        overall = "fail"
    elif any(c.status == "warning" for c in checks):
        overall = "warning"
    elif all(c.status == "pass" for c in checks):
        overall = "pass"
    else:
        overall = "insufficient_info"
    deviations = [
        {"field": c.field, "required": c.required, "quoted": c.quoted, "note": c.note}
        for c in checks
        if c.status in ("fail", "warning")
    ]
    return TechnicalCheckResult(overall, checks, deviations)


# ---------------------------------------------------------------------------
# Quote completeness
# ---------------------------------------------------------------------------

_REQUIRED_COMMERCIAL_FIELDS = {
    "unit_price": "unit price",
    "currency": "currency",
    "lead_time": "lead time",
    "payment_terms": "payment terms",
    "incoterms": "incoterms",
    "moq": "MOQ",
    "valid_until": "quote validity",
}


def completeness_for_quote(quote: Any) -> dict:
    """Line coverage + missing commercial fields for one supplier quote."""
    line_items = list(getattr(quote, "line_items", None) or [])
    quoted = [li for li in line_items if li.unit_price is not None]
    missing = [li for li in line_items if li.unit_price is None or li.match_status == "unmatched"]
    extra = [li for li in line_items if li.unit_price is not None and li.requirement_id is None and li.match_status == "unmatched"]
    missing_fields = []
    for attr, label in _REQUIRED_COMMERCIAL_FIELDS.items():
        value = getattr(quote, attr, None)
        if value in (None, "") and not (isinstance(value, (int, float)) and value == 0):
            missing_fields.append(label)
    return {
        "lines_total": len(line_items),
        "lines_quoted": len(quoted),
        "lines_missing": len(missing),
        "lines_extra": len(extra),
        "missing_fields": missing_fields,
        "technical_exceptions": sum(1 for li in line_items if li.technical_status in ("fail", "warning")),
        "complete": len(quoted) == len(line_items) and not missing_fields,
    }


# ---------------------------------------------------------------------------
# Normalized cost / TCO
# ---------------------------------------------------------------------------

def _apply_price_breaks(price_breaks: Optional[list], quantity: int) -> tuple[Optional[float], Optional[dict]]:
    """Pick the best applicable price break for the requested quantity.

    Price breaks are [{qty, unit_price}] sorted ascending. The applicable
    break is the highest tier whose qty <= order quantity.
    """
    if not price_breaks:
        return None, None
    tiers = []
    for pb in price_breaks or []:
        try:
            tiers.append((int(pb["qty"]), float(pb["unit_price"])))
        except (KeyError, TypeError, ValueError):
            continue
    tiers.sort()
    applicable = None
    for tier_qty, tier_price in tiers:
        if quantity >= tier_qty:
            applicable = {"qty": tier_qty, "unit_price": tier_price}
    return (applicable["unit_price"], applicable) if applicable else (None, None)


def normalize_cost(
    line_item: Any,
    base_currency: str,
    quantity: Optional[int] = None,
    quote: Any = None,
) -> NormalizedCost:
    """Compute a comparable base-currency cost for a quoted line.

    Deterministic rules:
    - Price break tier matching the requested quantity wins.
    - One-time fees (NRE/tooling/setup) amortize over quantity.
    - Freight adds per-order; when absent, the Incoterm factor estimates
      landed cost and the result is flagged as an estimate.
    - FX uses DEMO_FX_RATES and is flagged as a demo rate.
    """
    quantity = int(quantity or getattr(line_item, "quantity", 0) or 0)
    currency = (getattr(line_item, "currency", None) or (getattr(quote, "currency", None) if quote else None) or base_currency).upper()
    fx_rate = DEMO_FX_RATES.get(currency)
    fx_is_demo = currency != base_currency.upper() or fx_rate != 1.0
    warnings: list[str] = []

    unit_price = None
    applied_break = None
    breaks = getattr(line_item, "price_breaks", None)
    if quantity and breaks:
        unit_price, applied_break = _apply_price_breaks(breaks, quantity)
        if applied_break:
            warnings.append(f"Applied price break at qty {applied_break['qty']}")
    if unit_price is None and getattr(line_item, "unit_price", None) is not None:
        unit_price = float(line_item.unit_price)

    if unit_price is None or not quantity:
        return NormalizedCost(
            currency=currency, fx_rate=fx_rate or 1.0, fx_is_demo=fx_is_demo,
            unit_price_original=None, unit_price_base=None, line_total_base=None,
            amortized_fees_per_unit_base=0.0, incoterm_factor=1.0,
            landed_estimate_base=None, landed_is_estimate=True,
            warnings=warnings + ["Incomplete quote line — cost cannot be normalized"],
            complete=False,
        )

    unit_base = unit_price / (fx_rate or 1.0)
    line_total_base = unit_base * quantity

    fees = 0.0
    if quote is not None:
        for attr in ("nre", "tooling", "setup_fee"):
            value = getattr(quote, attr, None)
            if value:
                fees += float(value)
        if fees:
            warnings.append(f"One-time fees amortized: {fees:.2f} over {quantity} units")
    fees_per_unit = fees / quantity if quantity else 0.0

    incoterms = ((getattr(quote, "incoterms", None) if quote else None) or "").upper().strip()
    incoterm_factor = INCOTERM_FACTORS.get(incoterms, 1.0)

    freight = float(getattr(quote, "freight", None) or 0.0) if quote is not None else 0.0
    if freight:
        landed = line_total_base + fees + freight / (fx_rate or 1.0)
        landed_is_estimate = False
    else:
        landed = (line_total_base + fees) * incoterm_factor
        landed_is_estimate = incoterm_factor != 1.0
        if incoterm_factor != 1.0:
            warnings.append(f"Freight not quoted — landed cost estimated via {incoterms or 'default'} incoterm factor")

    effective_unit = (landed / quantity) if quantity else None
    return NormalizedCost(
        currency=currency, fx_rate=fx_rate or 1.0, fx_is_demo=fx_is_demo,
        unit_price_original=unit_price, unit_price_base=round(unit_base, 4),
        line_total_base=round(line_total_base, 2),
        amortized_fees_per_unit_base=round(fees_per_unit, 4),
        incoterm_factor=incoterm_factor,
        landed_estimate_base=round(landed, 2),
        landed_is_estimate=landed_is_estimate,
        applied_price_break=applied_break,
        warnings=warnings,
        complete=True,
    )


# ---------------------------------------------------------------------------
# Price-break analysis
# ---------------------------------------------------------------------------

def price_break_analysis(line_item: Any, current_quantity: int) -> dict:
    """Show the applicable break and whether ordering more changes economics."""
    breaks = list(getattr(line_item, "price_breaks", None) or [])
    tiers = sorted(
        [{"qty": int(pb["qty"]), "unit_price": float(pb["unit_price"])} for pb in breaks if isinstance(pb, dict) and pb.get("qty") and pb.get("unit_price")],
        key=lambda t: t["qty"],
    )
    applicable_unit, applied = _apply_price_breaks(tiers, current_quantity)
    next_tier = next((t for t in tiers if t["qty"] > current_quantity), None)
    analysis: dict[str, Any] = {
        "current_quantity": current_quantity,
        "applicable_unit_price": applicable_unit,
        "applied_tier": applied,
        "next_tier": next_tier,
    }
    if applied and next_tier and applicable_unit:
        extra_units = next_tier["qty"] - current_quantity
        current_cost = current_quantity * applicable_unit
        next_cost = next_tier["qty"] * next_tier["unit_price"]
        analysis["extra_units_for_next_tier"] = extra_units
        analysis["extra_cost_for_next_tier"] = round(next_cost - current_cost, 2)
        analysis["unit_savings_at_next_tier"] = round(applicable_unit - next_tier["unit_price"], 4)
    return analysis


# ---------------------------------------------------------------------------
# Outreach states
# ---------------------------------------------------------------------------

RFQ_OPEN_STATUSES = {"draft", "ready", "sent", "opened", "awaiting_response", "partially_responded"}
RFQ_RESPONSE_STATUSES = {"responded", "partially_responded"}


def rfq_outreach_status(rfq: Any, now: Optional[datetime] = None) -> str:
    """Derive the operational RFQ status, including overdue detection."""
    now = now or datetime.now(timezone.utc)
    status = (getattr(rfq, "status", None) or "draft").lower()
    if status in ("responded", "declined", "awarded", "not_selected"):
        return status
    due = getattr(rfq, "response_due_date", None)
    if due:
        if due.tzinfo is None:
            due = due.replace(tzinfo=timezone.utc)
        if status in RFQ_OPEN_STATUSES and now > due:
            return "overdue"
    return status


def overdue_days(rfq: Any, now: Optional[datetime] = None) -> int:
    now = now or datetime.now(timezone.utc)
    due = getattr(rfq, "response_due_date", None)
    if not due:
        return 0
    if due.tzinfo is None:
        due = due.replace(tzinfo=timezone.utc)
    if now <= due:
        return 0
    return (now - due).days


def quote_expiry_days(valid_until: Optional[datetime], now: Optional[datetime] = None) -> Optional[int]:
    if not valid_until:
        return None
    now = now or datetime.now(timezone.utc)
    if valid_until.tzinfo is None:
        valid_until = valid_until.replace(tzinfo=timezone.utc)
    return (valid_until - now).days


# ---------------------------------------------------------------------------
# Deterministic scoring for the explainable recommendation
# ---------------------------------------------------------------------------

DEFAULT_WEIGHTS = {"cost": 0.4, "lead_time": 0.2, "technical": 0.25, "supplier_risk": 0.15}


def rank_suppliers(
    supplier_scores: list[dict],
    weights: Optional[dict[str, float]] = None,
) -> list[dict]:
    """Rank supplier summary objects with explicit, deterministic weights.

    Each input dict needs:
      supplier_id, supplier_name, normalized_cost (lower better),
      lead_time_days (lower better), technical_score (0-100, higher better),
      risk_score (0-100, higher better).
    Returns the same dicts augmented with a weighted `composite_score`
    and `rank`, sorted best-first. Pure arithmetic — no AI.
    """
    w = {**DEFAULT_WEIGHTS, **(weights or {})}
    total_w = sum(w.values()) or 1.0
    w = {k: v / total_w for k, v in w.items()}

    costs = [s["normalized_cost"] for s in supplier_scores if s.get("normalized_cost") is not None]
    leads = [s["lead_time_days"] for s in supplier_scores if s.get("lead_time_days") is not None]
    min_cost = min(costs) if costs else None
    max_cost = max(costs) if costs else None
    min_lead = min(leads) if leads else None
    max_lead = max(leads) if leads else None

    def _norm(value, lo, hi, invert=False):
        if value is None or lo is None or hi is None:
            return 0.5
        if hi == lo:
            return 1.0
        share = (value - lo) / (hi - lo)
        return 1.0 - share if invert else share

    ranked = []
    for s in supplier_scores:
        cost_score = _norm(s.get("normalized_cost"), min_cost, max_cost, invert=True)
        lead_score = _norm(s.get("lead_time_days"), min_lead, max_lead, invert=True)
        technical_score = (s.get("technical_score") or 0) / 100.0
        risk_score = (s.get("risk_score") or 0) / 100.0
        composite = (
            w["cost"] * cost_score
            + w["lead_time"] * lead_score
            + w["technical"] * technical_score
            + w["supplier_risk"] * risk_score
        )
        ranked.append({**s, "composite_score": round(composite, 4)})
    ranked.sort(key=lambda s: s["composite_score"], reverse=True)
    for i, s in enumerate(ranked, start=1):
        s["rank"] = i
    return ranked
