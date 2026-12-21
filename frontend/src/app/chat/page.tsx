"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { ArrowRight, MessageCircle, Plus } from "lucide-react";
import { fetchConversations } from "@/lib/api";
import type { ConversationSummaryOut } from "@/lib/types";
import { LangBadge, REASON_LABELS, StatusBadge } from "@/components/StatusBadge";
import { NewDemoNdrModal } from "@/components/NewDemoNdrModal";
import { useRouter } from "next/navigation";

export default function ChatLauncherPage() {
  const router = useRouter();
  const [convs, setConvs] = useState<ConversationSummaryOut[]>([]);
  const [showNew, setShowNew] = useState(false);

  useEffect(() => {
    fetchConversations({}).then(setConvs).catch(() => {});
  }, []);

  return (
    <div className="mx-auto w-full max-w-4xl px-4 py-8">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-semibold text-slate-900">
            WhatsApp-Style Customer Chat Simulator
          </h1>
          <p className="mt-1 text-xs text-slate-500">
            Play the customer in English, Hinglish, Hindi (Devanagari), or Tamil script and watch real-time TMS write-backs.
          </p>
        </div>
        <button
          onClick={() => setShowNew(true)}
          className="inline-flex items-center gap-1.5 rounded-lg bg-emerald-600 px-3.5 py-2 text-xs font-semibold text-white hover:bg-emerald-700"
        >
          <Plus className="h-3.5 w-3.5" />
          New Chat Session
        </button>
      </div>

      <div className="mt-6 grid grid-cols-1 gap-3 sm:grid-cols-2">
        {convs.map((c) => (
          <Link
            key={c.id}
            href={`/chat/${c.id}`}
            className="group flex items-center justify-between rounded-xl border border-slate-200 bg-white p-4 shadow-sm transition hover:border-emerald-300 hover:shadow"
          >
            <div className="min-w-0">
              <div className="flex items-center gap-2">
                <MessageCircle className="h-4 w-4 text-emerald-600" />
                <span className="font-mono text-xs font-semibold text-slate-900">
                  {c.awb}
                </span>
                <StatusBadge status={c.status} />
              </div>
              <div className="mt-1.5 flex items-center gap-2 text-xs text-slate-600">
                <span className="font-medium">{c.brand}</span>
                <span>·</span>
                <LangBadge lang={c.language} />
                <span className="text-[11px] text-slate-400">
                  {REASON_LABELS[c.reason_code] || c.reason_code}
                </span>
              </div>
            </div>
            <ArrowRight className="h-4 w-4 text-slate-300 transition group-hover:translate-x-0.5 group-hover:text-emerald-600" />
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
