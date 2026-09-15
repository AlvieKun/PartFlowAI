export interface SourcingRequest {
  id: string;
  title: string;
  description: string | null;
  status: string;
  created_at: string;
  updated_at: string;
  required_date: string | null;
  ai_timeline: string;
  rfq_number: string | null;
  requester: string | null;
  buyer: string | null;
  project: string | null;
  currency: string;
  incoterms: string | null;
  payment_terms: string | null;
  quote_validity_days: number | null;
  notes: string | null;
}

export interface SourcingRequestDetail extends SourcingRequest {
  requirements: Requirement[];
  suppliers: Supplier[];
  recommendations: Recommendation[];
  purchase_orders: PurchaseOrder[];
  attachments: Attachment[];
  exceptions: TechnicalException[];
  awards: Award[];
  audit_events: AuditEvent[];
}

export interface Requirement {
  id: string;
  sourcing_request_id: string;
  item: string;
  quantity: number;
  specifications: Record<string, any>;
  constraints: Record<string, any>;
  part_number: string | null;
  revision: string | null;
  material: string | null;
  process: string | null;
  required_date: string | null;
  drawing_reference: string | null;
  line_number: number | null;
  extraction_confidence: string | null;
  provenance: string | null;
}

export interface Supplier {
  id: string;
  name: string;
  location: string | null;
  capabilities: string[];
  certifications: string[];
  contact: Record<string, string>;
  is_demo: string;
  contact_person: string | null;
  contact_email: string | null;
  materials: string[];
  moq: number | null;
  typical_lead_time: string | null;
  approved: boolean | null;
  buyer_notes: string | null;
  relevance: string | null;
  selected: boolean;
}

export interface SupplierBrief {
  id: string;
  name: string;
  location: string | null;
  is_demo: string;
}

export interface RFQ {
  id: string;
  sourcing_request_id: string;
  supplier_id: string;
  supplier_name?: string;
  status: string;
  subject: string | null;
  message_body: string | null;
  response_due_date?: string | null;
  follow_up_count?: number;
}

export interface QuoteLine {
  id: string;
  supplier_part_name: string | null;
  requirement_id: string | null;
  match_status: string;
  match_confidence: number | null;
  quantity: number | null;
  unit_price: number | null;
  currency: string | null;
  lead_time: string | null;
  moq: number | null;
  extraction_confidence: string | null;
  needs_review: boolean;
  confirmed: boolean;
  source_snippet: string | null;
  technical_status: string | null;
  deviations: Array<{ field: string; required: string; quoted: string | null; note: string }>;
  price_breaks: Array<{ qty: number; unit_price: number }>;
}

export interface Quote {
  supplier_id: string;
  supplier_name: string;
  supplier_location: string | null;
  is_demo: string;
  quote_id: string;
  unit_price: number | null;
  total_price: number | null;
  moq: number | null;
  lead_time: string | null;
  payment_terms: string | null;
  shipping: string | null;
  currency: string | null;
  incoterms: string | null;
  valid_until: string | null;
  quote_number: string | null;
  nre: number | null;
  tooling: number | null;
  setup_fee: number | null;
  freight: number | null;
  spec_compliance: Record<string, string>;
  notes: string[];
  lines: QuoteLine[];
}

export interface BidLevelingRow {
  supplier_id: string;
  supplier_name: string;
  supplier_location: string | null;
  is_demo: string;
  currency: string | null;
  fx_rate: number | null;
  fx_is_demo: boolean;
  unit_price: number | null;
  total_price: number | null;
  normalized_unit_cost: number | null;
  normalized_total_cost: number | null;
  normalized_cost_is_estimate: boolean;
  nre: number | null;
  tooling: number | null;
  setup_fee: number | null;
  freight: number | null;
  moq: number | null;
  lead_time: string | null;
  lead_time_days: number | null;
  incoterms: string | null;
  payment_terms: string | null;
  quote_validity_days: number | null;
  quote_expired: boolean;
  technical_status: string | null;
  exceptions_open: number;
  lines_quoted: number;
  lines_missing: number;
  completeness: { lines_total: number; lines_quoted: number; lines_missing: number; complete: boolean } | null;
  missing_fields: string[];
  best_price: boolean;
  best_normalized: boolean;
  best_lead_time: boolean;
  applied_price_breaks: Array<{ qty: number; unit_price: number }>;
  warnings: string[];
  supplier_approved: boolean | null;
  risk_score: number | null;
  technical_score: number | null;
  composite_score: number | null;
  rank: number | null;
}

export interface BidLevelingMatrixData {
  sourcing_request_id: string;
  base_currency: string;
  fx_rates_are_demo: boolean;
  rows: BidLevelingRow[];
  column_names: string[];
}

export interface OutreachRow {
  rfq_id: string;
  supplier_id: string;
  supplier_name: string;
  supplier_location: string | null;
  supplier_approved: boolean | null;
  is_demo: string;
  status: string;
  sent_at: string | null;
  response_due_date: string | null;
  days_overdue: number;
  follow_up_count: number;
  quoted_lines: number;
  missing_lines: number;
  exceptions_open: number;
  last_communication_at: string | null;
  response_channel: string | null;
  contact_email: string | null;
  inbox_address: string | null;
}

export interface OutreachTracker {
  sourcing_request_id: string;
  rfq_number: string | null;
  inbox_address: string | null;
  email_mode: string;
  rows: OutreachRow[];
  summary: Record<string, number>;
}

export interface FollowUpDraft {
  rfq_id: string;
  supplier_name: string;
  subject: string;
  body: string;
  days_overdue: number;
}

export interface TechnicalException {
  id: string;
  exception_number: string | null;
  field: string | null;
  required_value: string | null;
  quoted_value: string | null;
  supplier_note: string | null;
  severity: string;
  status: string;
  reviewer: string | null;
  decision_comment: string | null;
  decided_at: string | null;
  created_at: string | null;
  quote_line_item_id: string | null;
  requirement_id: string | null;
  part_number: string | null;
}

export interface Award {
  id: string;
  supplier_id: string;
  supplier_name: string | null;
  awarded_lines: Array<{
    requirement_id: string | null;
    part_number: string | null;
    item: string;
    quantity: number;
    unit_price: number;
    currency: string | null;
    line_total: number;
    confirmed: boolean;
    needs_review: boolean;
  }>;
  normalized_total_cost: number | null;
  currency: string | null;
  rationale: string | null;
  approver: string | null;
  approved_at: string | null;
  exceptions_snapshot: Array<{
    exception_number: string;
    field: string;
    required: string;
    quoted: string;
  }>;
}

export interface AuditEvent {
  id: string;
  event_type: string;
  description: string | null;
  actor: string | null;
  payload: Record<string, any> | null;
  created_at: string | null;
}

export interface Attachment {
  id: string;
  filename: string;
  file_type: string | null;
  match_status: string;
  match_confidence: number | null;
  match_reason: string | null;
  requirement_id: string | null;
  uploaded_at: string | null;
}

export interface Recommendation {
  id: string;
  supplier_id: string;
  supplier_name: string;
  reasoning: string;
  risks: Array<{ supplier: string; risk: string; severity: string }>;
  status: string;
  key_factors?: string[];
  alternatives?: Array<{ supplier: string; reason: string; tradeoff: string }>;
}

export interface PurchaseOrder {
  id: string;
  supplier_name: string;
  items: Array<{ item: string; part_number?: string | null; quantity: number; unit_price: number; total: number }>;
  subtotal: number | null;
  delivery: string | null;
  terms: string | null;
  status: string;
}

export interface DashboardStats {
  active: number;
  awaiting_responses: number;
  ready_for_review: number;
  completed: number;
  alerts: Array<{
    type: string;
    severity: string;
    sourcing_request_id: string;
    sourcing_request_title: string;
    supplier_name: string;
    message: string;
  }>;
}

export interface TimelineEvent {
  event: string;
  timestamp: string;
}

// ---- Connections / integrations ----
export interface ConnectionsData {
  connections: Connection[];
  summary: { connected: number; not_connected: number; needs_attention: number };
  disclaimer: string;
}

export interface Connection {
  key: string;
  name: string;
  vendor: string;
  category: string;
  flows: string[];
  auth: string;
  status: string;
  configured: boolean;
  capabilities: Array<{ key: string; label: string; enabled: boolean }>;
  data_in: string[];
  data_out: string[];
}

export interface ConnectionDetail extends Connection {
  setup_instructions?: string;
}

export interface DemoEmail {
  id: string;
  from_name: string;
  from_email: string;
  subject: string;
  date: string;
  kind: string;
  rfq_hint: string | null;
  supplier_hint: string | null;
  preview: string;
  attachments: string[];
  fixture: boolean;
}

export interface DemoFile {
  id: string;
  name: string;
  kind: string;
  size: string;
  modified: string;
  match_hint: string | null;
  fixture: boolean;
}

export interface PriceBreakAnalysis {
  supplier_id: string;
  supplier_name: string;
  requirement_id: string | null;
  part_number: string | null;
  current_quantity: number;
  applicable_unit_price: number | null;
  applied_tier: { qty: number; unit_price: number } | null;
  next_tier: { qty: number; unit_price: number } | null;
  extra_units_for_next_tier?: number;
  extra_cost_for_next_tier?: number;
  unit_savings_at_next_tier?: number;
}
