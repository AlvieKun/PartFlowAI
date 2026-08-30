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
  getDashboard: () => request<{
    active: number;
    awaiting_responses: number;
    ready_for_review: number;
    completed: number;
  }>("/api/sourcing/dashboard"),

  // Sourcing requests
  listRequests: () => request<any[]>("/api/sourcing/"),
  getRequest: (id: string) => request<any>(`/api/sourcing/${id}`),

  createRequest: async (data: {
    title: string;
    description?: string;
    text_input?: string;
    required_date?: string;
    file?: File;
  }) => {
    const form = new FormData();
    form.append("title", data.title);
    if (data.description) form.append("description", data.description);
    if (data.text_input) form.append("text_input", data.text_input);
    if (data.required_date) form.append("required_date", data.required_date);
    if (data.file) form.append("file", data.file);
    return request<any>("/api/sourcing/intake", { method: "POST", body: form });
  },

  // Requirements
  updateRequirement: (srId: string, reqId: string, data: {
    item?: string;
    quantity?: number;
    specifications?: Record<string, any>;
    constraints?: Record<string, any>;
  }) => request<any>(`/api/sourcing/${srId}/requirements/${reqId}/update`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(data),
  }),

  // Supplier discovery
  discoverSuppliers: (srId: string) =>
    request<any[]>(`/api/sourcing/${srId}/discover-suppliers`, { method: "POST" }),

  // RFQ generation
  generateRfqs: (srId: string) =>
    request<any[]>(`/api/sourcing/${srId}/generate-rfqs`, { method: "POST" }),
  getRfqs: (srId: string) => request<any[]>(`/api/sourcing/${srId}/rfqs`),

  // Supplier responses
  submitResponse: async (srId: string, rfqId: string, data: {
    response_text: string;
    document_name?: string;
  }) => {
    const form = new FormData();
    form.append("response_text", data.response_text);
    if (data.document_name) form.append("document_name", data.document_name);
    return request<any>(`/api/sourcing/${srId}/rfqs/${rfqId}/respond`, {
      method: "POST",
      body: form,
    });
  },

  // Quotes & bid leveling
  getQuotes: (srId: string) => request<any[]>(`/api/sourcing/${srId}/quotes`),
  getBidLeveling: (srId: string) => request<any>(`/api/sourcing/${srId}/bid-leveling`),

  // Recommendations
  createRecommendation: (srId: string) =>
    request<any>(`/api/sourcing/${srId}/recommend`, { method: "POST" }),
  getRecommendations: (srId: string) => request<any[]>(`/api/sourcing/${srId}/recommendations`),

  // Approval & PO
  approveRecommendation: (srId: string, recId: string) =>
    request<any>(`/api/sourcing/${srId}/approve/${recId}`, { method: "POST" }),
  generatePo: (srId: string, recId: string) =>
    request<any>(`/api/sourcing/${srId}/generate-po/${recId}`, { method: "POST" }),
  getPurchaseOrders: (srId: string) => request<any[]>(`/api/sourcing/${srId}/purchase-orders`),

  // Complete
  completeSourcing: (srId: string) =>
    request<any>(`/api/sourcing/${srId}/complete`, { method: "POST" }),
};
