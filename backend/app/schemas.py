from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


# --- Exact automated eval hook contracts ---


class EvalCreateConversationRequest(BaseModel):
    awb: str = Field(..., min_length=3)
    tms_api_key: str = Field(..., min_length=3)


class EvalReplyMessage(BaseModel):
    text: str


class EvalCreateConversationResponse(BaseModel):
    conversation_id: str
    messages: list[EvalReplyMessage]


class EvalSendMessageRequest(BaseModel):
    text: str


class EvalSendMessageResponse(BaseModel):
    messages: list[EvalReplyMessage]


# --- Ops Console & Customer Chat schemas ---


class MessageOut(BaseModel):
    id: str
    sender: str
    text: str
    llm_text_masked: str | None = None
    channel: str
    intent: str | None = None
    metadata_json: dict[str, Any] = Field(default_factory=dict)
    created_at: datetime


class TimelineEventOut(BaseModel):
    id: str
    awb: str
    conversation_id: str | None = None
    event_type: str
    actor: str
    summary: str
    detail_json: dict[str, Any] = Field(default_factory=dict)
    created_at: datetime


class TmsWriteOpOut(BaseModel):
    id: str
    idempotency_key: str
    action: str
    endpoint: str
    status: str
    attempts: int
    reconciled: bool
    last_error: str | None = None
    created_at: datetime
    updated_at: datetime


class ShipmentOut(BaseModel):
    awb: str
    ndr_id: str | None = None
    brand: str
    reason_code: str
    courier_remark: str | None = None
    attempt_no: int
    attempted_at: datetime | None = None
    payment_mode: str
    cod_amount: int
    payment_link: str | None = None
    tms_status: str
    opted_out: bool
    next_attempt: dict[str, Any] | None = None
    customer_name_masked: str
    customer_phone_masked: str
    address_masked: str
    address_city: str | None = None
    address_pincode: str | None = None
    address_landmark: str | None = None
    items: list[dict[str, Any]] = Field(default_factory=list)


class ConversationSummaryOut(BaseModel):
    id: str
    awb: str
    brand: str
    reason_code: str
    language: str
    channel: str
    status: str
    outcome_action: str | None = None
    reminder_count: int
    voice_call_status: str | None = None
    taken_over_by: str | None = None
    escalated_reason: str | None = None
    cod_amount: int
    payment_mode: str
    customer_name_masked: str
    customer_phone_masked: str
    cost_inr: float
    last_message_preview: str | None = None
    is_eval: bool
    created_at: datetime
    updated_at: datetime
    resolved_at: datetime | None = None


class ConversationDetailOut(BaseModel):
    id: str
    awb: str
    brand: str
    language: str
    channel: str
    status: str
    outcome_action: str | None = None
    outcome_payload: dict[str, Any] | None = None
    pending_proposal: dict[str, Any] | None = None
    reminder_count: int
    voice_call_status: str | None = None
    taken_over_by: str | None = None
    escalated_reason: str | None = None
    llm_tokens_in: int
    llm_tokens_out: int
    cost_inr: float
    is_eval: bool
    created_at: datetime
    updated_at: datetime
    resolved_at: datetime | None = None
    shipment: ShipmentOut
    messages: list[MessageOut]
    timeline: list[TimelineEventOut]
    write_ops: list[TmsWriteOpOut]


class CustomerChatMessageRequest(BaseModel):
    text: str = Field(..., min_length=1, max_length=2000)


class TakeoverRequest(BaseModel):
    operator: str = Field(default="NDR Desk Agent", min_length=1, max_length=120)


class HumanReplyRequest(BaseModel):
    text: str = Field(..., min_length=1, max_length=2000)
    operator: str = Field(default="NDR Desk Agent", min_length=1, max_length=120)


class CreateDemoNdrRequest(BaseModel):
    reason_code: str = "ADDRESS_ISSUE"
    language: str = "en"
    brand: str | None = None
    customer_name: str = "Aarav Sharma"
    use_tms_sandbox: bool = False


class BrandConfigOut(BaseModel):
    id: str
    name: str
    tone: str
    allowed_actions: list[str]
    languages: list[str]
    default_language: str
    reminder_delay_minutes: int
    max_reminders: int
    ops_contact: str
    active: bool
    updated_at: datetime


class BrandConfigUpdate(BaseModel):
    tone: str | None = None
    allowed_actions: list[str] | None = None
    languages: list[str] | None = None
    default_language: str | None = None
    reminder_delay_minutes: int | None = None
    max_reminders: int | None = None
    ops_contact: str | None = None
    active: bool | None = None


class TmsWebhookPayload(BaseModel):
    event: str = "ndr.created"
    awb: str | None = None
    ndr_id: str | None = None
    data: dict[str, Any] = Field(default_factory=dict)


class MetricsOut(BaseModel):
    total_conversations: int
    contacted: int
    resolved: int
    rescued: int
    rto_confirmed: int
    opted_out: int
    closed_politely: int
    needs_ops: int
    human_takeover: int
    open_active: int
    rescued_rate_pct: float
    rto_rate_pct: float
    median_time_to_resolve_minutes: float | None = None
    total_cost_inr: float
    cost_per_rescued_inr: float
    estimated_freight_saved_inr: int
    by_reason: dict[str, int]
    by_language: dict[str, int]
    by_outcome: dict[str, int]
    by_brand: dict[str, dict[str, int]]
