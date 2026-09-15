const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

async function request<T>(path: string, options?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers: {
      ...options?.headers,
    },
  });
  if (!res.ok) {
    const error = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(error.detail || "Request failed");
  }
  return res.json();
}

export const api = {
  // Dashboard
  getDashboard: () =>
    request<import("@/types").DashboardStats>("/api/sourcing/dashboard"),

  // Sourcing requests
  listRequests: () => request<import("@/types").SourcingRequest[]>("/api/sourcing/"),
  getRequest: (id: string) => request<import("@/types").SourcingRequestDetail>(`/api/sourcing/${id}`),

  createRequest: async (data: {
    title: string;
    description?: string;
    text_input?: string;
    required_date?: string;
    file?: File;
    drawings?: File[];
  }) => {
    const form = new FormData();
    form.append("title", data.title);
    if (data.description) form.append("description", data.description);
    if (data.text_input) form.append("text_input", data.text_input);
    if (data.required_date) form.append("required_date", data.required_date);
    if (data.file) form.append("file", data.file);
    for (const d of data.drawings || []) form.append("drawings", d);
    return request<import("@/types").SourcingRequest>("/api/sourcing/intake", { method: "POST", body: form });
  },

  updateRequest: (srId: string, data: Record<string, unknown>) =>
    request<import("@/types").SourcingRequest>(`/api/sourcing/${srId}`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(data),
    }),

  // Requirements
  updateRequirement: (srId: string, reqId: string, data: {
    item?: string;
    quantity?: number;
    specifications?: Record<string, any>;
    constraints?: Record<string, any>;
    part_number?: string;
    revision?: string;
    material?: string;
    process?: string;
    required_date?: string;
    drawing_reference?: string;
  }) => request<import("@/types").Requirement>(`/api/sourcing/${srId}/requirements/${reqId}/update`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(data),
  }),

  // Suppliers
  discoverSuppliers: (srId: string) =>
    request<import("@/types").Supplier[]>(`/api/sourcing/${srId}/discover-suppliers`, { method: "POST" }),
  updateSupplier: (srId: string, supplierId: string, data: {
    approved?: boolean;
    selected?: boolean;
    buyer_notes?: string;
    contact_person?: string;
    contact_email?: string;
  }) =>
    request<{ id: string; selected: boolean | null; approved: boolean | null }>(
      `/api/sourcing/${srId}/suppliers/${supplierId}/update`,
      { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(data) },
    ),

  // RFQ generation + outreach
  generateRfqs: (srId: string) =>
    request<import("@/types").RFQ[]>(`/api/sourcing/${srId}/generate-rfqs`, { method: "POST" }),
  getRfqs: (srId: string) => request<import("@/types").RFQ[]>(`/api/sourcing/${srId}/rfqs`),
  getOutreach: (srId: string) => request<import("@/types").OutreachTracker>(`/api/sourcing/${srId}/outreach`),
  draftFollowUp: (srId: string, rfqId: string) =>
    request<import("@/types").FollowUpDraft>(`/api/sourcing/${srId}/rfqs/${rfqId}/follow-up`, { method: "POST" }),

  // Supplier responses
  submitResponse: async (srId: string, rfqId: string, data: {
    response_text: string;
    document_name?: string;
    ingestion_mode?: string;
  }) => {
    const form = new FormData();
    form.append("response_text", data.response_text);
    if (data.document_name) form.append("document_name", data.document_name);
    form.append("ingestion_mode", data.ingestion_mode || "manual");
    return request<{ id: string; status: string }>(`/api/sourcing/${srId}/rfqs/${rfqId}/respond`, {
      method: "POST",
      body: form,
    });
  },

  // Quotes & bid leveling
  getQuotes: (srId: string) => request<import("@/types").Quote[]>(`/api/sourcing/${srId}/quotes`),
  getBidLeveling: (srId: string) => request<import("@/types").BidLevelingMatrixData>(`/api/sourcing/${srId}/bid-leveling`),
  confirmQuoteLine: (srId: string, lineId: string, data: {
    requirement_id?: string;
    unit_price?: number;
    quantity?: number;
    match_status?: string;
  }) =>
    request<import("@/types").QuoteLine>(`/api/sourcing/${srId}/quote-lines/${lineId}/confirm`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(data),
    }),
  getPriceBreaks: (srId: string, supplierId?: string) =>
    request<import("@/types").PriceBreakAnalysis[]>(
      `/api/sourcing/${srId}/price-breaks${supplierId ? `?supplier_id=${supplierId}` : ""}`,
    ),

  // Exceptions
  getExceptions: (srId: string) => request<import("@/types").TechnicalException[]>(`/api/sourcing/${srId}/exceptions`),
  decideException: (srId: string, exceptionId: string, data: {
    decision: "approved" | "rejected" | "clarification_requested";
    reviewer?: string;
    comment?: string;
  }) =>
    request<{ id: string; status: string }>(`/api/sourcing/${srId}/exceptions/${exceptionId}/decide`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(data),
    }),

  // Recommendations
  createRecommendation: (srId: string, weights?: { cost: number; lead_time: number; technical: number; supplier_risk: number }) =>
    request<{ id: string; status: string; reasoning: string; risks: Array<{ supplier: string; risk: string; severity: string }> }>(
      `/api/sourcing/${srId}/recommend`,
      {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(weights || {}),
      },
    ),
  getRecommendations: (srId: string) => request<import("@/types").Recommendation[]>(`/api/sourcing/${srId}/recommendations`),

  // Award / approval / PO
  approveRecommendation: (srId: string, recId: string, data?: { rationale?: string; approver?: string }) =>
    request<{
      id: string;
      status: string;
      award_id: string | null;
      awarded_lines: import("@/types").Award["awarded_lines"] | null;
      normalized_total_cost: number | null;
      currency: string | null;
      exceptions_snapshot: import("@/types").Award["exceptions_snapshot"] | null;
    }>(`/api/sourcing/${srId}/approve/${recId}`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(data || {}),
    }),
  generatePo: (srId: string, recId: string) =>
    request<import("@/types").PurchaseOrder>(`/api/sourcing/${srId}/generate-po/${recId}`, { method: "POST" }),
  getPurchaseOrders: (srId: string) => request<import("@/types").PurchaseOrder[]>(`/api/sourcing/${srId}/purchase-orders`),
  exportPoUrl: (srId: string, poId: string) => `${API_BASE}/api/sourcing/${srId}/purchase-orders/${poId}/export`,

  // Audit
  getAudit: (srId: string) => request<import("@/types").AuditEvent[]>(`/api/sourcing/${srId}/audit`),

  // Complete
  completeSourcing: (srId: string) =>
    request<import("@/types").SourcingRequest>(`/api/sourcing/${srId}/complete`, { method: "POST" }),

  // ---- Connections / integrations ----
  getConnections: () =>
    request<import("@/types").ConnectionsData>("/api/integrations/connections"),
  getConnection: (key: string) =>
    request<import("@/types").ConnectionDetail>(`/api/integrations/connections/${key}`),
  disconnectConnection: (key: string) =>
    request<{ key: string; status: string; message: string }>(`/api/integrations/connections/${key}/disconnect`, { method: "POST" }),
  getEmailMessages: () =>
    request<{ emails: import("@/types").DemoEmail[]; fixture: boolean; note: string }>("/api/integrations/email/messages"),
  getDriveFiles: () =>
    request<{ files: import("@/types").DemoFile[]; fixture: boolean; note: string }>("/api/integrations/drive/files"),
  importEmail: (messageId: string, sourcingRequestId?: string) =>
    request<{ imported: boolean; kind?: string; sourcing_request_id?: string; rfq_id?: string; response_id?: string; reason?: string; note?: string }>(
      `/api/integrations/email/import?message_id=${encodeURIComponent(messageId)}${sourcingRequestId ? `&sourcing_request_id=${sourcingRequestId}` : ""}`,
      { method: "POST" },
    ),
  exportBidLevelingUrl: (srId: string) => `${API_BASE}/api/integrations/sourcing/${srId}/export/bid-leveling`,
  exportNormalizedQuotesUrl: (srId: string) => `${API_BASE}/api/integrations/sourcing/${srId}/export/normalized-quotes`,
  exportAwardUrl: (srId: string) => `${API_BASE}/api/integrations/sourcing/${srId}/export/award`,
  calendarIcsUrl: (srId: string) => `${API_BASE}/api/integrations/sourcing/${srId}/calendar.ics`,
  notifyPayloadUrl: (srId: string, event: string, channel: string) =>
    `${API_BASE}/api/integrations/sourcing/${srId}/notify/payload?event=${event}&channel=${channel}`,
};
