"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { useParams } from "next/navigation";
import Link from "next/link";
import { AnimatePresence, motion } from "framer-motion";
import {
  ArrowLeft,
  BadgeCheck,
  CheckCheck,
  Lock,
  Send,
  ShieldCheck,
} from "lucide-react";
import { fetchConversation, sendCustomerMessage } from "@/lib/api";
import type { ConversationDetailOut } from "@/lib/types";
import {
  LangBadge,
  REASON_LABELS,
  StatusBadge,
  formatTime,
} from "@/components/StatusBadge";

const QUICK_REPLIES = [
  "Tomorrow morning please",
  "Main ghar pe nahi tha, parso subah theek hai",
  "Discount do toh le lunga",
  "Address galat hai. Flat 302, Shanti Apartments, SBI ATM ke paas, pincode 11001",
  "Sorry, 110016 hai",
  "ஆம் வேண்டும். நாளை மாலை வாருங்கள்.",
  "Haan sahi hai",
  "STOP",
];

export default function CustomerWhatsAppPage() {
  const params = useParams<{ id: string }>();
  const id = params.id;
  const [detail, setDetail] = useState<ConversationDetailOut | null>(null);
  const [text, setText] = useState("");
  const [sending, setSending] = useState(false);
  const bottomRef = useRef<HTMLDivElement>(null);

  const load = useCallback(async () => {
    if (!id) return;
    const d = await fetchConversation(id);
    setDetail(d);
  }, [id]);

  useEffect(() => {
    load();
  }, [load]);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [detail?.messages.length, sending]);

  async function send(msgText: string) {
    if (!id || !msgText.trim() || sending) return;
    setSending(true);
    setText("");
    try {
      await sendCustomerMessage(id, msgText.trim());
      await load();
    } finally {
      setSending(false);
    }
  }

  return (
    <div className="mx-auto flex w-full max-w-6xl flex-1 flex-col px-4 py-6 sm:px-6">
      <div className="mb-4 flex items-center justify-between text-xs">
        <Link
          href="/chat"
          className="inline-flex items-center gap-1.5 font-medium text-[#0B1F1B]/65 hover:text-[#0B1F1B]"
        >
          <ArrowLeft className="h-3.5 w-3.5" />
          All chat sessions
        </Link>
        <Link
          href="/console"
          className="font-semibold text-emerald-700 hover:underline"
        >
          Open in Ops Console →
        </Link>
      </div>

      {/* Split-Screen Studio: Handset + Live Backend Inspector */}
      <div className="grid flex-1 grid-cols-1 gap-5 lg:grid-cols-12 items-start">
        <div className="flex flex-col overflow-hidden rounded-[26px] border border-[#0B1F1B]/15 bg-white shadow-[0_24px_60px_-24px_rgba(11,31,27,0.3)] lg:col-span-7">
          {/* WhatsApp Header */}
          <div className="flex items-center justify-between bg-[#075E54] px-4 py-3 text-white">
            <div className="flex items-center gap-3">
              <div className="flex h-9 w-9 items-center justify-center rounded-full bg-[#128C7E] font-display text-sm font-bold ring-1 ring-white/15">
                D
              </div>
              <div>
                <div className="flex items-center gap-1 text-sm font-semibold">
                  Dellivery Delivery Support
                  <BadgeCheck className="h-4 w-4 text-[#25D366]" />
                </div>
                <div className="font-mono text-[11px] text-emerald-100/90">
                  {detail
                    ? `${detail.brand} · ${detail.awb} · COD ₹${detail.shipment.cod_amount}`
                    : "Loading…"}
                </div>
              </div>
            </div>
            {detail && <StatusBadge status={detail.status} />}
          </div>

          {/* Chat Area */}
          <div className="wa-wallpaper flex-1 space-y-2.5 overflow-y-auto p-4 min-h-[430px] max-h-[540px] scrollbar-thin">
            <div className="mx-auto max-w-sm rounded-lg bg-[#FFF8DC] px-3 py-1.5 text-center text-[10.5px] text-[#7A5D12] border border-[#F0E2A8]">
              <ShieldCheck className="mr-1 inline h-3 w-3" />
              Phone &amp; address tokenized before any AI prompt or log
            </div>

            <AnimatePresence initial={false}>
              {detail?.messages.map((m) => {
                const isCust = m.sender === "customer";
                return (
                  <motion.div
                    key={m.id}
                    initial={{ opacity: 0, y: 8, scale: 0.98 }}
                    animate={{ opacity: 1, y: 0, scale: 1 }}
                    transition={{ duration: 0.22 }}
                    className={`flex ${isCust ? "justify-end" : "justify-start"}`}
                  >
                    <div
                      className={`max-w-[82%] rounded-2xl px-3.5 py-2.5 text-[13px] shadow-sm ${
                        isCust
                          ? "bg-[#D9FDD3] text-[#0B1F1B] rounded-tr-sm"
                          : "bg-white text-[#0B1F1B] rounded-tl-sm"
                      }`}
                    >
                      {m.sender === "human_ops" && (
                        <div className="mb-0.5 text-[10px] font-semibold text-indigo-600">
                          Ops Agent (Gurugram Desk)
                        </div>
                      )}
                      <p className="whitespace-pre-wrap leading-relaxed break-words">
                        {m.text}
                      </p>
                      <div className="mt-1 flex items-center justify-end gap-1 text-[10px] text-slate-400">
                        <span>{formatTime(m.created_at)}</span>
                        {isCust && <CheckCheck className="h-3 w-3 text-sky-500" />}
                      </div>
                    </div>
                  </motion.div>
                );
              })}
            </AnimatePresence>

            {sending && (
              <div className="flex justify-start">
                <div className="inline-flex items-center gap-1 rounded-xl bg-white px-3.5 py-2.5 shadow-sm">
                  <span className="h-1.5 w-1.5 animate-bounce rounded-full bg-emerald-600/70 [animation-delay:-0.2s]" />
                  <span className="h-1.5 w-1.5 animate-bounce rounded-full bg-emerald-600/70 [animation-delay:-0.1s]" />
                  <span className="h-1.5 w-1.5 animate-bounce rounded-full bg-emerald-600/70" />
                </div>
              </div>
            )}
            <div ref={bottomRef} />
          </div>

          {/* Quick Reply Chips */}
          <div className="flex gap-1.5 overflow-x-auto border-t border-[#0B1F1B]/8 bg-[#FAFAF7] px-3 py-2 scrollbar-thin">
            {QUICK_REPLIES.map((chip) => {
              const isStop = chip === "STOP";
              return (
                <button
                  key={chip}
                  onClick={() => send(chip)}
                  disabled={sending}
                  className={`whitespace-nowrap rounded-full border px-2.5 py-1 text-[11px] font-medium transition disabled:opacity-50 ${
                    isStop
                      ? "border-rose-200 bg-rose-50 text-rose-700 hover:bg-rose-100"
                      : "border-[#0B1F1B]/12 bg-white text-[#0B1F1B]/75 hover:border-emerald-500 hover:bg-emerald-50"
                  }`}
                >
                  {chip}
                </button>
              );
            })}
          </div>

          {/* Composer */}
          <form
            onSubmit={(e) => {
              e.preventDefault();
              send(text);
            }}
            className="flex items-center gap-2 border-t border-[#0B1F1B]/8 bg-[#F0F2F5] px-3 py-2.5"
          >
            <input
              value={text}
              onChange={(e) => setText(e.target.value)}
              placeholder="Type a message (EN, Hinglish, हिन्दी, தமிழ்)…"
              className="flex-1 rounded-full border border-[#0B1F1B]/12 bg-white px-4 py-2 text-sm text-[#0B1F1B] focus:border-emerald-600"
            />
            <button
              type="submit"
              disabled={sending || !text.trim()}
              className="flex h-10 w-10 items-center justify-center rounded-full bg-[#128C7E] text-white shadow transition hover:bg-[#075E54] disabled:opacity-50"
            >
              <Send className="h-4 w-4" />
            </button>
          </form>
        </div>

        {/* Live Sidecar Inspector */}
        <aside className="space-y-3 lg:col-span-5">
          <div className="rounded-2xl border border-[#0B1F1B]/10 bg-white p-5 shadow-sm">
            <div className="flex items-center justify-between">
              <h2 className="font-display text-sm font-bold text-[#0B1F1B]">
                Live State Inspector
              </h2>
              {detail && <LangBadge lang={detail.language} />}
            </div>
            <p className="mt-0.5 text-[11px] text-[#0B1F1B]/55">
              Updates synchronously after every message and TMS write-back.
            </p>

            {detail && (
              <dl className="mt-4 grid grid-cols-2 gap-3 text-xs border-t border-[#0B1F1B]/8 pt-3.5">
                <div>
                  <dt className="text-[10.5px] text-[#0B1F1B]/50">TMS Status</dt>
                  <dd className="mt-0.5 font-semibold text-[#0B1F1B]">
                    {detail.shipment.tms_status}
                  </dd>
                </div>
                <div>
                  <dt className="text-[10.5px] text-[#0B1F1B]/50">Reason</dt>
                  <dd className="mt-0.5 font-medium text-[#0B1F1B]">
                    {REASON_LABELS[detail.shipment.reason_code] || detail.shipment.reason_code}
                  </dd>
                </div>
                <div>
                  <dt className="text-[10.5px] text-[#0B1F1B]/50">Payment Mode</dt>
                  <dd className="mt-0.5 font-semibold text-[#0B1F1B]">
                    {detail.shipment.payment_mode}
                  </dd>
                </div>
                <div>
                  <dt className="text-[10.5px] text-[#0B1F1B]/50">Opted Out</dt>
                  <dd className="mt-0.5 font-semibold text-[#0B1F1B]">
                    {detail.shipment.opted_out ? "Yes (STOP locked)" : "No"}
                  </dd>
                </div>
                <div className="col-span-2">
                  <dt className="text-[10.5px] text-[#0B1F1B]/50">Next Attempt</dt>
                  <dd className="mt-0.5 font-mono text-[11.5px] text-[#0B1F1B]">
                    {detail.shipment.next_attempt
                      ? `${detail.shipment.next_attempt.date} (${detail.shipment.next_attempt.slot})`
                      : "—"}
                  </dd>
                </div>
              </dl>
            )}
          </div>

          <div className="rounded-2xl border border-[#0B1F1B]/10 bg-white p-5 shadow-sm">
            <h3 className="font-display text-sm font-bold text-[#0B1F1B]">
              Idempotent TMS Write-Ops ({detail?.write_ops.length ?? 0})
            </h3>
            {!detail || detail.write_ops.length === 0 ? (
              <p className="mt-2 text-xs text-[#0B1F1B]/45">
                Confirm a delivery slot, address, prepaid switch, RTO, or send STOP to watch the write-back commit here.
              </p>
            ) : (
              <div className="mt-3 space-y-2">
                {detail.write_ops.map((op) => (
                  <div
                    key={op.id}
                    className="rounded-xl border border-emerald-200 bg-emerald-50/50 p-2.5 text-[11px]"
                  >
                    <div className="flex items-center justify-between font-mono font-semibold text-[#0B1F1B]">
                      <span>{op.action}</span>
                      <span className="text-emerald-700">{op.status}</span>
                    </div>
                    <div className="mt-1 truncate font-mono text-[10px] text-[#0B1F1B]/60">
                      Key: {op.idempotency_key}
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>

          <div className="rounded-2xl border border-[#0B1F1B]/10 bg-[#0B1F1B] p-4 text-white pine-grid">
            <div className="flex items-center gap-2 text-xs font-semibold text-emerald-300">
              <Lock className="h-3.5 w-3.5" />
              Latest masked text sent to LLM
            </div>
            <p className="mt-2 font-mono text-[11px] leading-relaxed text-emerald-100/90">
              {detail?.messages
                .filter((m) => m.sender === "customer" && m.llm_text_masked)
                .slice(-1)[0]?.llm_text_masked || "Send a message to inspect real-time PII masking."}
            </p>
          </div>
        </aside>
      </div>
    </div>
  );
}
