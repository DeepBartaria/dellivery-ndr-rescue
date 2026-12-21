"use client";

import { useEffect, useMemo, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { ArrowRight, MessageCircle, Plus, Search } from "lucide-react";
import { fetchConversations } from "@/lib/api";
import type { ConversationSummaryOut } from "@/lib/types";
import {
  LangBadge,
  REASON_LABELS,
  StatusBadge,
  formatRelativeTime,
} from "@/components/StatusBadge";
import { NewDemoNdrModal } from "@/components/NewDemoNdrModal";

export default function ChatLauncherPage() {
  const router = useRouter();
  const [convs, setConvs] = useState<ConversationSummaryOut[]>([]);
  const [search, setSearch] = useState("");
  const [langFilter, setLangFilter] = useState("");
  const [showNew, setShowNew] = useState(false);

  useEffect(() => {
    fetchConversations({}).then(setConvs).catch(() => {});
  }, []);

  const filtered = useMemo(() => {
    return convs.filter((c) => {
      if (langFilter && c.language !== langFilter) return false;
      if (search) {
        const q = search.toLowerCase();
        return (
          c.awb.toLowerCase().includes(q) ||
          c.brand.toLowerCase().includes(q) ||
          c.reason_code.toLowerCase().includes(q)
        );
      }
      return true;
    });
  }, [convs, search, langFilter]);

  return (
    <div className="mx-auto w-full max-w-5xl px-4 py-8 sm:px-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="font-display text-2xl font-bold tracking-tight text-[#0B1F1B]">
            WhatsApp Customer Simulator
          </h1>
          <p className="mt-1 text-xs text-[#0B1F1B]/60">
            Play the customer in English, Hinglish, Hindi (Devanagari), or Tamil script and inspect live TMS write-backs side-by-side.
          </p>
        </div>
        <button
          onClick={() => setShowNew(true)}
          className="inline-flex items-center gap-1.5 rounded-xl bg-[#0B1F1B] px-4 py-2.5 text-xs font-semibold text-white shadow-sm transition hover:bg-emerald-800"
        >
          <Plus className="h-3.5 w-3.5" />
          New Chat Session
        </button>
      </div>

      {/* Filters */}
      <div className="mt-6 flex flex-wrap items-center gap-3">
        <div className="relative flex-1 min-w-[220px]">
          <Search className="absolute left-3 top-2.5 h-3.5 w-3.5 text-[#0B1F1B]/40" />
          <input
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Filter by AWB, brand, or reason…"
            className="w-full rounded-xl border border-[#0B1F1B]/12 bg-white py-2 pl-9 pr-3 text-xs focus:border-emerald-600"
          />
        </div>
        <div className="flex items-center gap-1 rounded-xl border border-[#0B1F1B]/10 bg-white p-1">
          {[
            { v: "", l: "All" },
            { v: "en", l: "EN" },
            { v: "hinglish", l: "Hinglish" },
            { v: "hi", l: "हिन्दी" },
            { v: "ta", l: "தமிழ்" },
          ].map((item) => (
            <button
              key={item.v}
              onClick={() => setLangFilter(item.v)}
              className={`rounded-lg px-2.5 py-1 text-xs font-semibold transition ${
                langFilter === item.v
                  ? "bg-[#0B1F1B] text-white"
                  : "text-[#0B1F1B]/60 hover:text-[#0B1F1B]"
              }`}
            >
              {item.l}
            </button>
          ))}
        </div>
      </div>

      <div className="mt-5 grid grid-cols-1 gap-3 sm:grid-cols-2">
        {filtered.map((c) => (
          <Link
            key={c.id}
            href={`/chat/${c.id}`}
            className="group flex flex-col justify-between rounded-2xl border border-[#0B1F1B]/10 bg-white p-4 shadow-sm transition hover:-translate-y-0.5 hover:border-emerald-400 hover:shadow-md"
          >
            <div className="flex items-start justify-between gap-2">
              <div className="min-w-0">
                <div className="flex items-center gap-2">
                  <span className="flex h-7 w-7 items-center justify-center rounded-lg bg-emerald-50 text-emerald-700">
                    <MessageCircle className="h-3.5 w-3.5" />
                  </span>
                  <span className="font-mono text-xs font-bold text-[#0B1F1B]">
                    {c.awb}
                  </span>
                  <StatusBadge status={c.status} />
                </div>
                <div className="mt-2 flex flex-wrap items-center gap-2 text-xs text-[#0B1F1B]/70">
                  <span className="font-semibold text-[#0B1F1B]">{c.brand}</span>
                  <LangBadge lang={c.language} />
                  <span className="text-[11px] text-[#0B1F1B]/50">
                    {REASON_LABELS[c.reason_code] || c.reason_code}
                  </span>
                </div>
              </div>
              <ArrowRight className="mt-1 h-4 w-4 shrink-0 text-[#0B1F1B]/25 transition group-hover:translate-x-0.5 group-hover:text-emerald-700" />
            </div>
            {c.last_message_preview && (
              <p className="mt-3 truncate border-t border-[#0B1F1B]/6 pt-2.5 text-[11.5px] text-[#0B1F1B]/50">
                {c.last_message_preview}
              </p>
            )}
            <div className="mt-1.5 flex items-center justify-between text-[10.5px] text-[#0B1F1B]/40">
              <span>COD ₹{c.cod_amount}</span>
              <span>{formatRelativeTime(c.updated_at)}</span>
            </div>
          </Link>
        ))}
      </div>

      <NewDemoNdrModal
        open={showNew}
        onClose={() => setShowNew(false)}
        onCreated={(id) => router.push(`/chat/${id}`)}
      />
    </div>
  );
}
