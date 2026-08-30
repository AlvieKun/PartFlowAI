export interface SourcingRequest {
  id: string;
  title: string;
  description: string | null;
  status: string;
  created_at: string;
  updated_at: string;
  required_date: string | null;
  ai_timeline: string;
}

export interface SourcingRequestDetail extends SourcingRequest {
  requirements: Requirement[];
  suppliers: Supplier[];
  recommendations: Recommendation[];
  purchase_orders: PurchaseOrder[];
}

export interface Requirement {
  id: string;
  sourcing_request_id: string;
  item: string;
  quantity: number;
  specifications: Record<string, any>;
  constraints: Record<string, any>;
}

export interface Supplier {
  id: string;
  name: string;
  location: string | null;
  capabilities: string[];
  certifications: string[];
  contact: Record<string, string>;
  is_demo: string;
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
}

export interface Quote {
  supplier_id: string;
  supplier_name: string;
  supplier_location: string | null;
  is_demo: string;
  unit_price: number | null;
  total_price: number | null;
  moq: number | null;
  lead_time: string | null;
  payment_terms: string | null;
  shipping: string | null;
  spec_compliance: Record<string, string>;
  notes: string[];
}

export interface BidLevelingRow {
  supplier_id: string;
  supplier_name: string;
  supplier_location: string | null;
  is_demo: string;
  unit_price: number | null;
  total_price: number | null;
  moq: number | null;
  lead_time: string | null;
  payment_terms: string | null;
  shipping: string | null;
  spec_compliance: Record<string, string>;
  notes: string[];
  best_price: boolean;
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
  items: Array<{ item: string; quantity: number; unit_price: number; total: number }>;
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
}

export interface TimelineEvent {
  event: string;
  timestamp: string;
}
