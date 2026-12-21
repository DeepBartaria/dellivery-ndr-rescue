"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { useParams } from "next/navigation";
import Link from "next/link";
import {
  ArrowLeft,
  BadgeCheck,
  CheckCheck,
  Send,
  ShieldCheck,
} from "lucide-react";
import { fetchConversation, sendCustomerMessage } from "@/lib/api";
import type { ConversationDetailOut } from "@/lib/types";
import { StatusBadge, formatTime } from "@/components/StatusBadge";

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
  }, [detail?.messages.length]);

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
    <div className="mx-auto flex w-full max-w-2xl flex-1 flex-col px-4 py-6">
      <div className="mb-3 flex items-center justify-between text-xs">
        <Link
          href="/chat"
          className="inline-flex items-center gap-1 text-slate-600 hover:text-slate-900"
        >
          <ArrowLeft className="h-3.5 w-3.5" />
          All chats
        </Link>
        <Link
          href="/console"
          className="text-emerald-700 font-medium hover:underline"
        >
          View in Ops Console →
        </Link>
      </div>

      <div className="flex flex-1 flex-col overflow-hidden rounded-2xl border border-slate-300 bg-white shadow-lg">
        {/* WhatsApp Header */}
        <div className="flex items-center justify-between bg-wa-header px-4 py-3 text-white">
          <div className="flex items-center gap-3">
            <div className="flex h-9 w-9 items-center justify-center rounded-full bg-wa-teal text-sm font-bold">
              D
            </div>
            <div>
              <div className="flex items-center gap-1 text-sm font-semibold">
                Dellivery Delivery Support
                <BadgeCheck className="h-4 w-4 text-wa-green" />
              </div>
              <div className="text-[11px] text-emerald-100/90">
                {detail
                  ? `${detail.brand} · ${detail.awb} · COD ₹${detail.shipment.cod_amount}`
                  : "Loading…"}
              </div>
            </div>
          </div>
          {detail && <StatusBadge status={detail.status} />}
        </div>

        {/* Chat Area */}
        <div className="wa-wallpaper flex-1 space-y-2.5 overflow-y-auto p-4 min-h-[420px] max-h-[540px] scrollbar-thin">
          <div className="mx-auto max-w-xs rounded-lg bg-amber-50/90 px-3 py-1.5 text-center text-[10px] text-amber-800 shadow-sm border border-amber-200/70">
            <ShieldCheck className="mr-1 inline h-3 w-3" />
            Simulated WhatsApp Business chat · Phone &amp; address masked from AI logs
          </div>

          {detail?.messages.map((m) => {
            const isCust = m.sender === "customer";
            return (
              <div
                key={m.id}
                className={`flex ${isCust ? "justify-end" : "justify-start"}`}
              >
                <div
                  className={`max-w-[82%] rounded-xl px-3.5 py-2 text-[13px] shadow-sm ${
                    isCust
                      ? "bg-wa-out text-slate-900 rounded-tr-sm"
                      : "bg-white text-slate-900 rounded-tl-sm"
                  }`}
                >
                  {m.sender === "human_ops" && (
                    <div className="mb-0.5 text-[10px] font-semibold text-indigo-600">
                      Ops Agent (Gurugram Desk)
                    </div>
                  )}
                  <p className="whitespace-pre-wrap leading-relaxed">{m.text}</p>
                  <div className="mt-1 flex items-center justify-end gap-1 text-[10px] text-slate-400">
                    <span>{formatTime(m.created_at)}</span>
                    {isCust && <CheckCheck className="h-3 w-3 text-sky-500" />}
                  </div>
                </div>
              </div>
            );
          })}
          <div ref={bottomRef} />
        </div>

        {/* Quick Reply Test Chips */}
        <div className="flex gap-1.5 overflow-x-auto border-t border-slate-200 bg-slate-50 px-3 py-2 scrollbar-thin">
          {QUICK_REPLIES.map((chip) => (
            <button
              key={chip}
              onClick={() => send(chip)}
              disabled={sending}
              className="whitespace-nowrap rounded-full border border-slate-200 bg-white px-2.5 py-1 text-[11px] text-slate-700 hover:border-emerald-400 hover:bg-emerald-50 disabled:opacity-50"
            >
              {chip}
            </button>
          ))}
        </div>

        {/* Composer */}
        <form
          onSubmit={(e) => {
            e.preventDefault();
            send(text);
          }}
          className="flex items-center gap-2 border-t border-slate-200 bg-[#f0f2f5] px-3 py-2.5"
        >
          <input
            value={text}
            onChange={(e) => setText(e.target.value)}
            placeholder="Type a message as the customer (EN, Hinglish, हिन्दी, தமிழ்)…"
            className="flex-1 rounded-full border border-slate-200 bg-white px-4 py-2 text-sm focus:border-emerald-500 focus:outline-none"
          />
          <button
            type="submit"
            disabled={sending || !text.trim()}
            className="flex h-10 w-10 items-center justify-center rounded-full bg-wa-teal text-white shadow hover:bg-wa-header disabled:opacity-50"
          >
            <Send className="h-4 w-4" />
          </button>
        </form>
      </div>
    </div>
  );
}
