from datetime import datetime, timezone
from uuid import uuid4

from sqlalchemy import (
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    JSON,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def new_id() -> str:
    return str(uuid4())


class BrandConfig(Base):
    __tablename__ = "brand_configs"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    name: Mapped[str] = mapped_column(String(120), unique=True, index=True)
    tone: Mapped[str] = mapped_column(String(32), default="warm")  # warm | concise | formal
    allowed_actions: Mapped[list] = mapped_column(
        JSON,
        default=lambda: ["reattempt", "address_update", "prepaid", "rto"],
    )
    languages: Mapped[list] = mapped_column(
        JSON,
        default=lambda: ["en", "hinglish", "hi", "ta"],
    )
    default_language: Mapped[str] = mapped_column(String(16), default="en")
    reminder_delay_minutes: Mapped[int] = mapped_column(Integer, default=15)
    max_reminders: Mapped[int] = mapped_column(Integer, default=1)
    ops_contact: Mapped[str] = mapped_column(
        String(160), default="support@dellivery.example (9 AM – 9 PM IST)"
    )
    active: Mapped[bool] = mapped_column(Boolean, default=True)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow
    )


class Shipment(Base):
    __tablename__ = "shipments"
    __table_args__ = (UniqueConstraint("awb", "tenant_scope", name="uq_shipment_awb_tenant"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    awb: Mapped[str] = mapped_column(String(80), index=True)
    tenant_scope: Mapped[str] = mapped_column(String(64), default="default", index=True)
    ndr_id: Mapped[str | None] = mapped_column(String(80), index=True, nullable=True)
    brand: Mapped[str] = mapped_column(String(120), index=True, default="Dellivery")
    reason_code: Mapped[str] = mapped_column(String(64), index=True)
    courier_remark: Mapped[str | None] = mapped_column(Text, nullable=True)
    attempt_no: Mapped[int] = mapped_column(Integer, default=1)
    attempted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    payment_mode: Mapped[str] = mapped_column(String(32), default="COD")
    cod_amount: Mapped[int] = mapped_column(Integer, default=0)
    payment_link: Mapped[str | None] = mapped_column(String(255), nullable=True)
    tms_status: Mapped[str] = mapped_column(String(48), default="NDR", index=True)
    opted_out: Mapped[bool] = mapped_column(Boolean, default=False)
    next_attempt: Mapped[dict | None] = mapped_column(JSON, nullable=True)

    # PII fields — NEVER logged verbatim, NEVER sent raw to LLM prompts
    customer_name: Mapped[str | None] = mapped_column(String(160), nullable=True)
    customer_phone: Mapped[str | None] = mapped_column(String(32), nullable=True)
    preferred_language: Mapped[str | None] = mapped_column(String(16), nullable=True)
    address_line1: Mapped[str | None] = mapped_column(Text, nullable=True)
    address_landmark: Mapped[str | None] = mapped_column(String(255), nullable=True)
    address_city: Mapped[str | None] = mapped_column(String(100), nullable=True)
    address_pincode: Mapped[str | None] = mapped_column(String(16), nullable=True)
    items_json: Mapped[list] = mapped_column(JSON, default=list)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow
    )

    conversations: Mapped[list["Conversation"]] = relationship(
        back_populates="shipment", cascade="all, delete-orphan"
    )


class Conversation(Base):
    __tablename__ = "conversations"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    shipment_id: Mapped[str] = mapped_column(ForeignKey("shipments.id"), index=True)
    awb: Mapped[str] = mapped_column(String(80), index=True)
    brand: Mapped[str] = mapped_column(String(120), index=True)
    tms_api_key: Mapped[str | None] = mapped_column(String(200), nullable=True)

    channel: Mapped[str] = mapped_column(String(32), default="web_chat")  # web_chat|whatsapp|eval|voice
    language: Mapped[str] = mapped_column(String(16), default="en")
    status: Mapped[str] = mapped_column(String(40), default="OPEN", index=True)
    outcome_action: Mapped[str | None] = mapped_column(String(40), index=True, nullable=True)
    outcome_payload: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    pending_proposal: Mapped[dict | None] = mapped_column(JSON, nullable=True)

    reminder_count: Mapped[int] = mapped_column(Integer, default=0)
    voice_call_status: Mapped[str | None] = mapped_column(String(40), nullable=True)
    taken_over_by: Mapped[str | None] = mapped_column(String(120), nullable=True)
    escalated_reason: Mapped[str | None] = mapped_column(String(255), nullable=True)

    llm_tokens_in: Mapped[int] = mapped_column(Integer, default=0)
    llm_tokens_out: Mapped[int] = mapped_column(Integer, default=0)
    cost_inr: Mapped[float] = mapped_column(Float, default=0.0)
    pii_map: Mapped[dict] = mapped_column(JSON, default=dict)
    is_eval: Mapped[bool] = mapped_column(Boolean, default=False, index=True)

    first_outbound_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    last_customer_message_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    last_outbound_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow
    )

    shipment: Mapped[Shipment] = relationship(back_populates="conversations")
    messages: Mapped[list["Message"]] = relationship(
        back_populates="conversation", cascade="all, delete-orphan", order_by="Message.created_at"
    )


class Message(Base):
    __tablename__ = "messages"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    conversation_id: Mapped[str] = mapped_column(ForeignKey("conversations.id"), index=True)
    sender: Mapped[str] = mapped_column(String(24))  # customer | agent | human_ops | system
    text: Mapped[str] = mapped_column(Text)
    llm_text_masked: Mapped[str | None] = mapped_column(Text, nullable=True)
    channel: Mapped[str] = mapped_column(String(32), default="web_chat")
    intent: Mapped[str | None] = mapped_column(String(48), nullable=True)
    metadata_json: Mapped[dict] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)

    conversation: Mapped[Conversation] = relationship(back_populates="messages")


class TmsWriteOp(Base):
    __tablename__ = "tms_write_ops"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    idempotency_key: Mapped[str] = mapped_column(String(160), unique=True, index=True)
    conversation_id: Mapped[str | None] = mapped_column(String(36), index=True, nullable=True)
    awb: Mapped[str] = mapped_column(String(80), index=True)
    action: Mapped[str] = mapped_column(String(40))  # reattempt|address|payment_mode|rto|opt_out
    endpoint: Mapped[str] = mapped_column(String(200))
    payload_json: Mapped[dict] = mapped_column(JSON, default=dict)
    status: Mapped[str] = mapped_column(
        String(32), default="PENDING", index=True
    )  # PENDING|IN_FLIGHT|SUCCEEDED|FAILED|CONFLICT_OPTED_OUT
    attempts: Mapped[int] = mapped_column(Integer, default=0)
    last_error: Mapped[str | None] = mapped_column(Text, nullable=True)
    response_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    reconciled: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow
    )


class TimelineEvent(Base):
    __tablename__ = "timeline_events"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    awb: Mapped[str] = mapped_column(String(80), index=True)
    conversation_id: Mapped[str | None] = mapped_column(String(36), index=True, nullable=True)
    event_type: Mapped[str] = mapped_column(String(64), index=True)
    actor: Mapped[str] = mapped_column(String(32), default="system")
    summary: Mapped[str] = mapped_column(String(300))
    detail_json: Mapped[dict] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)


class PincodeCache(Base):
    __tablename__ = "pincode_cache"

    pincode: Mapped[str] = mapped_column(String(16), primary_key=True)
    valid: Mapped[bool] = mapped_column(Boolean, default=False)
    serviceable: Mapped[bool] = mapped_column(Boolean, default=False)
    city: Mapped[str | None] = mapped_column(String(100), nullable=True)
    state: Mapped[str | None] = mapped_column(String(100), nullable=True)
    source: Mapped[str] = mapped_column(String(32), default="tms")
    checked_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
