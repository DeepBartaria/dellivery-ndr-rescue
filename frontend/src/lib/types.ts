export interface MessageOut {
  id: string;
  sender: "customer" | "agent" | "human_ops" | "system" | string;
  text: string;
  llm_text_masked?: string | null;
  channel: string;
  intent?: string | null;
  metadata_json: Record<string, unknown>;
  created_at: string;
}

export interface TimelineEventOut {
  id: string;
  awb: string;
  conversation_id?: string | null;
  event_type: string;
  actor: string;
  summary: string;
  detail_json: Record<string, unknown>;
  created_at: string;
}

export interface TmsWriteOpOut {
  id: string;
  idempotency_key: string;
  action: string;
  endpoint: string;
  status: string;
  attempts: number;
  reconciled: boolean;
  last_error?: string | null;
  created_at: string;
  updated_at: string;
}

export interface ShipmentOut {
  awb: string;
  ndr_id?: string | null;
  brand: string;
  reason_code: string;
  courier_remark?: string | null;
  attempt_no: number;
  attempted_at?: string | null;
  payment_mode: string;
  cod_amount: number;
  payment_link?: string | null;
  tms_status: string;
  opted_out: boolean;
  next_attempt?: { date: string; slot: string } | null;
  customer_name_masked: string;
  customer_phone_masked: string;
  address_masked: string;
  address_city?: string | null;
  address_pincode?: string | null;
  address_landmark?: string | null;
  items: Array<{ sku?: string; name?: string; qty?: number }>;
}

export interface ConversationSummaryOut {
  id: string;
  awb: string;
  brand: string;
  reason_code: string;
  language: string;
  channel: string;
  status: string;
  outcome_action?: string | null;
  reminder_count: number;
  voice_call_status?: string | null;
  taken_over_by?: string | null;
  escalated_reason?: string | null;
  cod_amount: number;
  payment_mode: string;
  customer_name_masked: string;
  customer_phone_masked: string;
  cost_inr: number;
  last_message_preview?: string | null;
  is_eval: boolean;
  created_at: string;
  updated_at: string;
  resolved_at?: string | null;
}

export interface ConversationDetailOut {
  id: string;
  awb: string;
  brand: string;
  language: string;
  channel: string;
  status: string;
  outcome_action?: string | null;
  outcome_payload?: Record<string, unknown> | null;
  pending_proposal?: Record<string, unknown> | null;
  reminder_count: number;
  voice_call_status?: string | null;
  taken_over_by?: string | null;
  escalated_reason?: string | null;
  llm_tokens_in: number;
  llm_tokens_out: number;
  cost_inr: number;
  is_eval: boolean;
  created_at: string;
  updated_at: string;
  resolved_at?: string | null;
  shipment: ShipmentOut;
  messages: MessageOut[];
  timeline: TimelineEventOut[];
  write_ops: TmsWriteOpOut[];
}

export interface BrandConfigOut {
  id: string;
  name: string;
  tone: "warm" | "concise" | "formal" | string;
  allowed_actions: string[];
  languages: string[];
  default_language: string;
  reminder_delay_minutes: number;
  max_reminders: number;
  ops_contact: string;
  active: boolean;
  updated_at: string;
}

export interface MetricsOut {
  total_conversations: number;
  contacted: number;
  resolved: number;
  rescued: number;
  rto_confirmed: number;
  opted_out: number;
  closed_politely: number;
  needs_ops: number;
  human_takeover: number;
  open_active: number;
  rescued_rate_pct: number;
  rto_rate_pct: number;
  median_time_to_resolve_minutes?: number | null;
  total_cost_inr: number;
  cost_per_rescued_inr: number;
  estimated_freight_saved_inr: number;
  by_reason: Record<string, number>;
  by_language: Record<string, number>;
  by_outcome: Record<string, number>;
  by_brand: Record<string, { total: number; rescued: number; rto: number }>;
}
