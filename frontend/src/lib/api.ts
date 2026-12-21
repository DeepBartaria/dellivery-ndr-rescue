import type {
  BrandConfigOut,
  ConversationDetailOut,
  ConversationSummaryOut,
  MetricsOut,
} from "./types";

export const API_BASE =
  process.env.NEXT_PUBLIC_API_URL?.replace(/\/$/, "") || "http://127.0.0.1:8000";

async function req<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    ...init,
    headers: {
      "Content-Type": "application/json",
      ...(init?.headers || {}),
    },
    cache: "no-store",
  });
  if (!res.ok) {
    let detail = `HTTP ${res.status}`;
    try {
      const body = await res.json();
      if (body?.detail) detail = body.detail;
    } catch {
      // ignore
    }
    throw new Error(detail);
  }
  return res.json() as Promise<T>;
}

export async function fetchConversations(params: {
  status?: string;
  reason_code?: string;
  language?: string;
  brand?: string;
  search?: string;
}): Promise<ConversationSummaryOut[]> {
  const qs = new URLSearchParams();
  Object.entries(params).forEach(([k, v]) => {
    if (v) qs.set(k, v);
  });
  const suffix = qs.toString() ? `?${qs.toString()}` : "";
  return req<ConversationSummaryOut[]>(`/api/conversations${suffix}`);
}

export async function fetchConversation(id: string): Promise<ConversationDetailOut> {
  return req<ConversationDetailOut>(`/api/conversations/${id}`);
}

export async function fetchMetrics(): Promise<MetricsOut> {
  return req<MetricsOut>("/api/metrics");
}

export async function fetchBrands(): Promise<BrandConfigOut[]> {
  return req<BrandConfigOut[]>("/api/brands");
}

export async function updateBrand(
  id: string,
  payload: Partial<BrandConfigOut>
): Promise<BrandConfigOut> {
  return req<BrandConfigOut>(`/api/brands/${id}`, {
    method: "PUT",
    body: JSON.stringify(payload),
  });
}

export async function sendCustomerMessage(
  conversationId: string,
  text: string
): Promise<{ messages: Array<{ text: string }>; status: string }> {
  return req(`/api/conversations/${conversationId}/customer-message`, {
    method: "POST",
    body: JSON.stringify({ text }),
  });
}

export async function takeoverConversation(
  conversationId: string,
  operator = "Gurugram NDR Desk"
): Promise<{ status: string; taken_over_by: string }> {
  return req(`/api/conversations/${conversationId}/takeover`, {
    method: "POST",
    body: JSON.stringify({ operator }),
  });
}

export async function releaseConversation(
  conversationId: string
): Promise<{ status: string }> {
  return req(`/api/conversations/${conversationId}/release`, {
    method: "POST",
  });
}

export async function sendHumanReply(
  conversationId: string,
  text: string,
  operator = "Gurugram NDR Desk"
) {
  return req(`/api/conversations/${conversationId}/human-reply`, {
    method: "POST",
    body: JSON.stringify({ text, operator }),
  });
}

export async function triggerReminder(conversationId: string): Promise<{
  sent: boolean;
  text: string | null;
  status: string;
  reminder_count: number;
}> {
  return req(`/api/conversations/${conversationId}/remind`, { method: "POST" });
}

export async function triggerVoiceCall(conversationId: string): Promise<{
  ok: boolean;
  provider: string;
  status: string;
  detail: string;
}> {
  return req(`/api/conversations/${conversationId}/voice-call`, { method: "POST" });
}

export async function createDemoNdr(payload: {
  reason_code: string;
  language: string;
  brand?: string;
  customer_name?: string;
  use_tms_sandbox?: boolean;
}): Promise<{ conversation_id: string; awb: string; opening: string; source: string }> {
  return req("/api/ops/demo-ndr", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export async function checkPincode(pincode: string): Promise<{
  pincode: string;
  valid: boolean;
  serviceable: boolean;
  city?: string | null;
  state?: string | null;
  source: string;
}> {
  return req(`/api/pincodes/${encodeURIComponent(pincode)}`);
}

export async function pollTms(): Promise<{ ingested: number; conversations_started: number }> {
  return req("/api/ops/poll-tms", { method: "POST" });
}
