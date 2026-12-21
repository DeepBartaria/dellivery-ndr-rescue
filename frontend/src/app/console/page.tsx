"use client";

import { useCallback, useEffect, useMemo, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import {
  AlertTriangle,
  ArrowUpRight,
  Bell,
  Bot,
  Check,
  CheckCircle2,
  Clock,
  Copy,
  Eye,
  EyeOff,
  IndianRupee,
  Lock,
  MessageSquare,
  PhoneCall,
  Plus,
  RefreshCw,
  Search,
  Send,
  ShieldCheck,
  UserCheck,
} from "lucide-react";
import {
  API_BASE,
  fetchConversation,
  fetchConversations,
  fetchMetrics,
  releaseConversation,
  sendHumanReply,
  takeoverConversation,
  triggerReminder,
  triggerVoiceCall,
} from "@/lib/api";
import type {
  ConversationDetailOut,
  ConversationSummaryOut,
  MetricsOut,
} from "@/lib/types";
import {
  LangBadge,
  REASON_LABELS,
  StatusBadge,
  formatDateTime,
  formatRelativeTime,
  formatTime,
} from "@/components/StatusBadge";
import { NewDemoNdrModal } from "@/components/NewDemoNdrModal";

type QueueTab = "ALL" | "NEEDS_OPS" | "ACTIVE" | "RESOLVED" | "RTO_CONFIRMED" | "OPTED_OUT";
type InspectorTab = "overview" | "writes" | "timeline";

const HUMAN_MACROS = [
  "Hi, this is Dellivery NDR desk. Can we confirm tomorrow evening for delivery?",
  "We have updated your delivery request with the courier team. Thank you!",
  "Your prepaid payment link is active—reply here if you need any help.",
];

export default function OpsConsolePage() {
  const router = useRouter();
  const [allConversations, setAllConversations] = useState<ConversationSummaryOut[]>([]);
  const [metrics, setMetrics] = useState<MetricsOut | null>(null);
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [detail, setDetail] = useState<ConversationDetailOut | null>(null);
  const [loadingList, setLoadingList] = useState(true);
  const [showMaskedAudit, setShowMaskedAudit] = useState(false);
  const [inspectorTab, setInspectorTab] = useState<InspectorTab>("overview");
  const [humanDraft, setHumanDraft] = useState("");
  const [actionBusy, setActionBusy] = useState(false);
  const [copiedKey, setCopiedKey] = useState<string | null>(null);
  const [toast, setToast] = useState<string | null>(null);
  const [showDemoModal, setShowDemoModal] = useState(false);

  // Filters
  const [queueTab, setQueueTab] = useState<QueueTab>("ALL");
  const [search, setSearch] = useState("");
  const [reasonFilter, setReasonFilter] = useState("");
  const [langFilter, setLangFilter] = useState("");

  const flash = (msg: string) => {
    setToast(msg);
    setTimeout(() => setToast(null), 3200);
  };

  const loadListAndMetrics = useCallback(async () => {
    try {
      const [list, m] = await Promise.all([
        fetchConversations({
          reason_code: reasonFilter || undefined,
          language: langFilter || undefined,
          search: search || undefined,
        }),
        fetchMetrics(),
      ]);
      setAllConversations(list);
      setMetrics(m);
      setSelectedId((prev) =>
        prev && list.some((x) => x.id === prev) ? prev : list[0]?.id || null
      );
    } catch (err) {
      flash(`API error: ${err instanceof Error ? err.message : "check backend"}`);
    } finally {
      setLoadingList(false);
    }
  }, [reasonFilter, langFilter, search]);

  const loadDetail = useCallback(async (id: string) => {
    try {
      const d = await fetchConversation(id);
      setDetail(d);
    } catch {
      // ignore transient error
    }
  }, []);

  useEffect(() => {
    loadListAndMetrics();
  }, [loadListAndMetrics]);

  useEffect(() => {
    if (selectedId) {
      loadDetail(selectedId);
    } else {
      setDetail(null);
    }
  }, [selectedId, loadDetail]);

  // Live SSE updates
  useEffect(() => {
    let es: EventSource | null = null;
    try {
      es = new EventSource(`${API_BASE}/api/events/stream`);
      es.onmessage = () => {
        loadListAndMetrics();
        if (selectedId) loadDetail(selectedId);
      };
    } catch {
      // silent fallback
    }
    return () => {
      es?.close();
    };
  }, [loadListAndMetrics, loadDetail, selectedId]);

  const tabCounts = useMemo(() => {
    const counts = {
      ALL: allConversations.length,
      NEEDS_OPS: 0,
      ACTIVE: 0,
      RESOLVED: 0,
      RTO_CONFIRMED: 0,
      OPTED_OUT: 0,
    };
    for (const c of allConversations) {
      if (c.status === "NEEDS_OPS") counts.NEEDS_OPS++;
      if (["OPEN", "AWAITING_CONFIRMATION", "HUMAN_TAKEOVER"].includes(c.status))
        counts.ACTIVE++;
      if (c.status === "RESOLVED") counts.RESOLVED++;
      if (c.status === "RTO_CONFIRMED") counts.RTO_CONFIRMED++;
      if (c.status === "OPTED_OUT") counts.OPTED_OUT++;
    }
    return counts;
  }, [allConversations]);

  const filteredConversations = useMemo(() => {
    if (queueTab === "ALL") return allConversations;
    if (queueTab === "ACTIVE") {
      return allConversations.filter((c) =>
        ["OPEN", "AWAITING_CONFIRMATION", "HUMAN_TAKEOVER"].includes(c.status)
      );
    }
    return allConversations.filter((c) => c.status === queueTab);
  }, [allConversations, queueTab]);

  async function handleTakeover() {
    if (!detail) return;
    setActionBusy(true);
    try {
      await takeoverConversation(detail.id, "Gurugram NDR Desk");
      await Promise.all([loadDetail(detail.id), loadListAndMetrics()]);
      flash("Human takeover enabled — AI auto-reply paused");
    } finally {
      setActionBusy(false);
    }
  }

  async function handleRelease() {
    if (!detail) return;
    setActionBusy(true);
    try {
      await releaseConversation(detail.id);
      await Promise.all([loadDetail(detail.id), loadListAndMetrics()]);
      flash("Conversation returned to AI agent");
    } finally {
      setActionBusy(false);
    }
  }

  async function handleSendHumanReply(e: React.FormEvent) {
    e.preventDefault();
    if (!detail || !humanDraft.trim()) return;
    setActionBusy(true);
    try {
      await sendHumanReply(detail.id, humanDraft.trim(), "Gurugram NDR Desk");
      setHumanDraft("");
      await Promise.all([loadDetail(detail.id), loadListAndMetrics()]);
      flash("Reply sent as Gurugram NDR Desk");
    } catch (err) {
      flash(err instanceof Error ? err.message : "Failed to send");
    } finally {
      setActionBusy(false);
    }
  }

  async function handleRemind() {
    if (!detail) return;
    setActionBusy(true);
    try {
      const r = await triggerReminder(detail.id);
      await Promise.all([loadDetail(detail.id), loadListAndMetrics()]);
      flash(
        r.sent
          ? "Sent single polite reminder (1/1)"
          : `Escalated (${r.status}) — max reminder cap reached`
      );
    } finally {
      setActionBusy(false);
    }
  }

  async function handleVoiceCall() {
    if (!detail) return;
    setActionBusy(true);
    try {
      const r = await triggerVoiceCall(detail.id);
      await Promise.all([loadDetail(detail.id), loadListAndMetrics()]);
      flash(`Voice call (${r.provider}): ${r.status}`);
    } catch (err) {
      flash(err instanceof Error ? err.message : "Voice call failed");
    } finally {
      setActionBusy(false);
    }
  }

  function copyKey(key: string) {
    navigator.clipboard?.writeText(key).catch(() => {});
    setCopiedKey(key);
    setTimeout(() => setCopiedKey(null), 1600);
  }

  const TABS: Array<{ key: QueueTab; label: string }> = [
    { key: "ALL", label: "All" },
    { key: "ACTIVE", label: "Active" },
    { key: "NEEDS_OPS", label: "Needs Ops" },
    { key: "RESOLVED", label: "Rescued" },
    { key: "RTO_CONFIRMED", label: "RTO" },
    { key: "OPTED_OUT", label: "Opted Out" },
  ];

  return (
    <div className="mx-auto flex w-full max-w-[1600px] flex-1 flex-col gap-4 px-4 py-5 sm:px-6">
      {toast && (
        <div className="fixed bottom-5 right-5 z-50 rounded-xl bg-[#0B1F1B] px-4 py-2.5 text-xs font-medium text-white shadow-xl ring-1 ring-white/10">
          {toast}
        </div>
      )}

      {/* Header */}
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 className="font-display text-2xl font-bold tracking-tight text-[#0B1F1B]">
            Operations Console
          </h1>
          <p className="mt-0.5 text-xs text-[#0B1F1B]/60">
            Live NDR rescue queue · PII-masked audit view · Idempotent TMS write-back monitor
          </p>
        </div>
        <div className="flex items-center gap-2">
          <button
            onClick={() => {
              loadListAndMetrics();
              if (selectedId) loadDetail(selectedId);
            }}
            className="inline-flex items-center gap-1.5 rounded-xl border border-[#0B1F1B]/12 bg-white px-3.5 py-2 text-xs font-semibold text-[#0B1F1B] shadow-sm transition hover:bg-[#FAFAF7]"
          >
            <RefreshCw className="h-3.5 w-3.5" />
            Refresh
          </button>
          <button
            onClick={() => setShowDemoModal(true)}
            className="inline-flex items-center gap-1.5 rounded-xl bg-[#0B1F1B] px-4 py-2 text-xs font-semibold text-white shadow-sm transition hover:bg-emerald-800"
          >
            <Plus className="h-3.5 w-3.5" />
            Simulate NDR
          </button>
        </div>
      </div>

      {/* KPI Strip (clickable to triage queue) */}
      <div className="grid grid-cols-2 gap-3 md:grid-cols-4 xl:grid-cols-7">
        <KpiCard
          label="Contacted"
          value={metrics ? `${metrics.contacted}` : "—"}
          meta={metrics ? `${metrics.open_active} active` : ""}
          icon={MessageSquare}
          dot="bg-sky-500"
          onClick={() => setQueueTab("ACTIVE")}
        />
        <KpiCard
          label="Resolved"
          value={metrics ? `${metrics.resolved}` : "—"}
          meta={
            metrics && metrics.contacted > 0
              ? `${Math.round((metrics.resolved / metrics.contacted) * 100)}% closed`
              : "Total closed"
          }
          icon={CheckCircle2}
          dot="bg-teal-600"
          onClick={() => setQueueTab("ALL")}
        />
        <KpiCard
          label="Rescued %"
          value={metrics ? `${metrics.rescued_rate_pct}%` : "—"}
          meta={metrics ? `${metrics.rescued} saved · Goal >70%` : ""}
          icon={CheckCircle2}
          dot="bg-emerald-600"
          highlight
          onClick={() => setQueueTab("RESOLVED")}
        />
        <KpiCard
          label="RTO Rate"
          value={metrics ? `${metrics.rto_rate_pct}%` : "—"}
          meta="31% base → <24%"
          icon={AlertTriangle}
          dot="bg-rose-500"
          onClick={() => setQueueTab("RTO_CONFIRMED")}
        />
        <KpiCard
          label="Median TTR"
          value={
            metrics?.median_time_to_resolve_minutes != null
              ? `${metrics.median_time_to_resolve_minutes}m`
              : "—"
          }
          meta="Target < 120m"
          icon={Clock}
          dot="bg-sky-500"
          onClick={() => setQueueTab("ALL")}
        />
        <KpiCard
          label="Cost / Rescue"
          value={metrics ? `₹${metrics.cost_per_rescued_inr.toFixed(2)}` : "—"}
          meta="Budget < ₹10.00"
          icon={IndianRupee}
          dot="bg-amber-500"
          onClick={() => router.push("/eval")}
        />
        <KpiCard
          label="Freight Saved"
          value={
            metrics
              ? `₹${metrics.estimated_freight_saved_inr.toLocaleString("en-IN")}`
              : "—"
          }
          meta={metrics ? `${metrics.needs_ops} awaiting ops` : ""}
          icon={ShieldCheck}
          dot="bg-emerald-600"
          onClick={() => setQueueTab("NEEDS_OPS")}
        />
      </div>

      {/* Queue Triage Tabs */}
      <div className="flex items-center gap-1.5 overflow-x-auto pb-0.5 scrollbar-thin">
        {TABS.map((t) => {
          const active = queueTab === t.key;
          return (
            <button
              key={t.key}
              onClick={() => setQueueTab(t.key)}
              className={`inline-flex items-center gap-2 whitespace-nowrap rounded-lg px-3 py-1.5 text-xs font-semibold transition ${
                active
                  ? "bg-[#0B1F1B] text-white shadow-sm"
                  : "border border-[#0B1F1B]/10 bg-white text-[#0B1F1B]/70 hover:bg-[#FAFAF7] hover:text-[#0B1F1B]"
              }`}
            >
              {t.label}
              <span
                className={`rounded-full px-1.5 py-0.5 font-mono text-[10px] tabular-nums ${
                  active
                    ? "bg-white/15 text-emerald-300"
                    : "bg-[#0B1F1B]/6 text-[#0B1F1B]/60"
                }`}
              >
                {tabCounts[t.key]}
              </span>
            </button>
          );
        })}
      </div>

      {/* Main 3-Pane Workspace */}
      <div className="grid flex-1 grid-cols-1 gap-4 lg:grid-cols-12">
        {/* Left: Filterable Queue */}
        <section className="flex flex-col overflow-hidden rounded-2xl border border-[#0B1F1B]/10 bg-white shadow-sm lg:col-span-3 lg:h-[670px]">
          <div className="space-y-2 border-b border-[#0B1F1B]/8 bg-[#FAFAF7] p-3">
            <div className="relative">
              <Search className="absolute left-3 top-2.5 h-3.5 w-3.5 text-[#0B1F1B]/40" />
              <input
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                placeholder="Search AWB or brand…"
                className="w-full rounded-lg border border-[#0B1F1B]/12 bg-white py-2 pl-8.5 pr-3 text-xs text-[#0B1F1B] placeholder:text-[#0B1F1B]/40 focus:border-emerald-600"
                style={{ paddingLeft: "2.1rem" }}
              />
            </div>
            <div className="grid grid-cols-2 gap-1.5">
              <select
                value={reasonFilter}
                onChange={(e) => setReasonFilter(e.target.value)}
                className="rounded-lg border border-[#0B1F1B]/12 bg-white px-2 py-1.5 text-[11px] font-medium text-[#0B1F1B]/80"
              >
                <option value="">All Reasons</option>
                <option value="CUSTOMER_NOT_REACHABLE">Unreachable</option>
                <option value="ADDRESS_ISSUE">Address Issue</option>
                <option value="FUTURE_DELIVERY_REQUESTED">Future Slot</option>
                <option value="CUSTOMER_REFUSED">Refused</option>
                <option value="COD_NOT_READY">COD Not Ready</option>
              </select>
              <select
                value={langFilter}
                onChange={(e) => setLangFilter(e.target.value)}
                className="rounded-lg border border-[#0B1F1B]/12 bg-white px-2 py-1.5 text-[11px] font-medium text-[#0B1F1B]/80"
              >
                <option value="">All Languages</option>
                <option value="en">English</option>
                <option value="hinglish">Hinglish</option>
                <option value="hi">Hindi (हिन्दी)</option>
                <option value="ta">Tamil (தமிழ்)</option>
              </select>
            </div>
          </div>

          <div className="flex-1 divide-y divide-[#0B1F1B]/6 overflow-y-auto scrollbar-thin">
            {loadingList ? (
              <div className="p-8 text-center text-xs text-[#0B1F1B]/45">
                Loading live queue…
              </div>
            ) : filteredConversations.length === 0 ? (
              <div className="p-8 text-center text-xs text-[#0B1F1B]/50">
                No conversations match this filter.
                <button
                  onClick={() => {
                    setQueueTab("ALL");
                    setReasonFilter("");
                    setLangFilter("");
                    setSearch("");
                  }}
                  className="mt-2 block mx-auto font-semibold text-emerald-700 hover:underline"
                >
                  Clear filters
                </button>
              </div>
            ) : (
              filteredConversations.map((c) => {
                const selected = c.id === selectedId;
                return (
                  <button
                    key={c.id}
                    onClick={() => setSelectedId(c.id)}
                    className={`w-full px-3.5 py-3 text-left transition-colors ${
                      selected
                        ? "bg-emerald-50/75 ring-1 ring-inset ring-emerald-200/80"
                        : "hover:bg-[#FAFAF7]"
                    }`}
                  >
                    <div className="flex items-center justify-between gap-2">
                      <span className="truncate font-mono text-[11.5px] font-semibold text-[#0B1F1B]">
                        {c.awb}
                      </span>
                      <StatusBadge status={c.status} />
                    </div>
                    <div className="mt-1 flex items-center justify-between text-xs">
                      <span className="truncate font-medium text-[#0B1F1B]/85">
                        {c.brand}
                      </span>
                      <span className="font-mono text-[11px] font-medium text-[#0B1F1B]/55 tabular-nums">
                        ₹{c.cod_amount}
                      </span>
                    </div>
                    <div className="mt-1.5 flex items-center justify-between gap-2">
                      <div className="flex items-center gap-1.5 min-w-0">
                        <LangBadge lang={c.language} />
                        <span className="truncate text-[10.5px] text-[#0B1F1B]/55">
                          {REASON_LABELS[c.reason_code] || c.reason_code}
                        </span>
                      </div>
                      <span className="shrink-0 text-[10px] text-[#0B1F1B]/40">
                        {formatRelativeTime(c.updated_at)}
                      </span>
                    </div>
                    {c.last_message_preview && (
                      <p className="mt-1.5 truncate text-[11px] text-[#0B1F1B]/50">
                        {c.last_message_preview}
                      </p>
                    )}
                  </button>
                );
              })
            )}
          </div>
        </section>

        {/* Center: Conversation Thread */}
        <section className="flex flex-col overflow-hidden rounded-2xl border border-[#0B1F1B]/10 bg-white shadow-sm lg:col-span-5 lg:h-[670px]">
          {!detail ? (
            <div className="flex flex-1 flex-col items-center justify-center p-8 text-center">
              <MessageSquare className="h-8 w-8 text-[#0B1F1B]/20" />
              <p className="mt-2 text-xs text-[#0B1F1B]/50">
                Select a shipment from the queue to inspect the thread.
              </p>
            </div>
          ) : (
            <>
              <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[#0B1F1B]/8 px-4 py-3">
                <div className="min-w-0">
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="font-mono text-sm font-bold text-[#0B1F1B]">
                      {detail.awb}
                    </span>
                    <StatusBadge status={detail.status} />
                    <LangBadge lang={detail.language} />
                  </div>
                  <div className="mt-0.5 text-[11.5px] text-[#0B1F1B]/60">
                    {detail.brand} · {detail.shipment.customer_name_masked} (
                    <span className="font-mono">{detail.shipment.customer_phone_masked}</span>) · ₹{detail.shipment.cod_amount}
                  </div>
                </div>
                <div className="flex items-center gap-1.5">
                  <button
                    onClick={() => setShowMaskedAudit((v) => !v)}
                    className={`inline-flex items-center gap-1.5 rounded-lg border px-2.5 py-1.5 text-[11px] font-semibold transition ${
                      showMaskedAudit
                        ? "border-emerald-300 bg-emerald-50 text-emerald-800"
                        : "border-[#0B1F1B]/12 bg-white text-[#0B1F1B]/70 hover:bg-[#FAFAF7]"
                    }`}
                  >
                    {showMaskedAudit ? (
                      <Eye className="h-3.5 w-3.5" />
                    ) : (
                      <EyeOff className="h-3.5 w-3.5" />
                    )}
                    LLM Mask
                  </button>
                  <Link
                    href={`/chat/${detail.id}`}
                    className="inline-flex items-center gap-1 rounded-lg border border-[#0B1F1B]/12 bg-white px-2.5 py-1.5 text-[11px] font-semibold text-emerald-800 transition hover:border-emerald-500 hover:bg-emerald-50"
                  >
                    Simulate
                    <ArrowUpRight className="h-3.5 w-3.5" />
                  </Link>
                </div>
              </div>

              {/* Action Bar */}
              <div className="flex flex-wrap items-center gap-1.5 border-b border-[#0B1F1B]/8 bg-[#FAFAF7] px-4 py-2">
                {detail.status === "HUMAN_TAKEOVER" ? (
                  <button
                    disabled={actionBusy}
                    onClick={handleRelease}
                    className="inline-flex items-center gap-1.5 rounded-lg bg-emerald-700 px-3 py-1.5 text-[11px] font-semibold text-white hover:bg-emerald-800"
                  >
                    <Bot className="h-3.5 w-3.5" />
                    Release to AI
                  </button>
                ) : (
                  <button
                    disabled={actionBusy || detail.shipment.opted_out}
                    onClick={handleTakeover}
                    className="inline-flex items-center gap-1.5 rounded-lg bg-indigo-600 px-3 py-1.5 text-[11px] font-semibold text-white hover:bg-indigo-700 disabled:opacity-50"
                  >
                    <UserCheck className="h-3.5 w-3.5" />
                    Human Takeover
                  </button>
                )}
                <button
                  disabled={actionBusy || detail.shipment.opted_out}
                  onClick={handleRemind}
                  className="inline-flex items-center gap-1.5 rounded-lg border border-[#0B1F1B]/12 bg-white px-2.5 py-1.5 text-[11px] font-medium text-[#0B1F1B]/80 hover:bg-white disabled:opacity-50"
                >
                  <Bell className="h-3.5 w-3.5" />
                  Reminder ({detail.reminder_count}/1)
                </button>
                <button
                  disabled={actionBusy || detail.shipment.opted_out}
                  onClick={handleVoiceCall}
                  className="inline-flex items-center gap-1.5 rounded-lg border border-[#0B1F1B]/12 bg-white px-2.5 py-1.5 text-[11px] font-medium text-[#0B1F1B]/80 hover:bg-white disabled:opacity-50"
                >
                  <PhoneCall className="h-3.5 w-3.5" />
                  Voice Call{detail.voice_call_status ? ` · ${detail.voice_call_status}` : ""}
                </button>
              </div>

              {/* Contextual Status Banner */}
              {detail.status === "HUMAN_TAKEOVER" && (
                <div className="flex items-center gap-2 bg-indigo-50 px-4 py-2 text-[11px] font-medium text-indigo-800 border-b border-indigo-200/70">
                  <UserCheck className="h-3.5 w-3.5 shrink-0" />
                  AI auto-reply is paused — replies go out from {detail.taken_over_by || "NDR Desk"}.
                </div>
              )}
              {(detail.status === "OPTED_OUT" || detail.shipment.opted_out) && (
                <div className="flex items-center gap-2 bg-slate-100 px-4 py-2 text-[11px] font-medium text-slate-700 border-b border-slate-200">
                  <Lock className="h-3.5 w-3.5 shrink-0" />
                  Customer sent STOP — TMS opt-out synced. All outbound messages and calls are locked.
                </div>
              )}
              {detail.status === "NEEDS_OPS" && (
                <div className="flex items-center gap-2 bg-amber-50 px-4 py-2 text-[11px] font-medium text-amber-900 border-b border-amber-200/70">
                  <AlertTriangle className="h-3.5 w-3.5 shrink-0" />
                  {detail.escalated_reason || "Escalated to Gurugram NDR desk for manual follow-up."}
                </div>
              )}

              {/* Messages */}
              <div className="wa-wallpaper flex-1 space-y-2.5 overflow-y-auto p-4 scrollbar-thin">
                {detail.messages.map((m) => {
                  const isCust = m.sender === "customer";
                  const isHuman = m.sender === "human_ops";
                  return (
                    <div
                      key={m.id}
                      className={`flex ${isCust ? "justify-start" : "justify-end"}`}
                    >
                      <div
                        className={`max-w-[84%] rounded-2xl px-3.5 py-2.5 text-[12.5px] shadow-sm ${
                          isCust
                            ? "bg-white text-[#0B1F1B] rounded-tl-sm"
                            : isHuman
                              ? "bg-indigo-600 text-white rounded-tr-sm"
                              : "bg-[#D9FDD3] text-[#0B1F1B] rounded-tr-sm"
                        }`}
                      >
                        <div
                          className={`mb-1 flex items-center gap-1.5 text-[10px] font-semibold ${
                            isHuman ? "text-indigo-100" : "text-[#0B1F1B]/50"
                          }`}
                        >
                          <span>
                            {isCust ? "Customer" : isHuman ? "Human Ops" : "AI Agent"}
                          </span>
                          {m.intent && (
                            <span className="rounded bg-black/6 px-1.5 py-0.5 font-mono text-[9.5px] font-medium">
                              {m.intent}
                            </span>
                          )}
                        </div>
                        <p className="whitespace-pre-wrap leading-relaxed break-words">
                          {showMaskedAudit && m.llm_text_masked
                            ? m.llm_text_masked
                            : m.text}
                        </p>
                        {showMaskedAudit && m.llm_text_masked && (
                          <div className="mt-1.5 inline-flex items-center gap-1 rounded bg-emerald-50 px-1.5 py-0.5 font-mono text-[9.5px] text-emerald-800 border border-emerald-200">
                            <Lock className="h-2.5 w-2.5" />
                            Exact LLM-safe masked text
                          </div>
                        )}
                        <div
                          className={`mt-1 text-right text-[10px] ${
                            isHuman ? "text-indigo-200" : "text-[#0B1F1B]/40"
                          }`}
                        >
                          {formatTime(m.created_at)}
                        </div>
                      </div>
                    </div>
                  );
                })}
              </div>

              {/* Quick Macros + Reply Composer */}
              {!detail.shipment.opted_out && (
                <div className="flex gap-1.5 overflow-x-auto border-t border-[#0B1F1B]/8 bg-[#FAFAF7] px-3 py-1.5 scrollbar-thin">
                  {HUMAN_MACROS.map((macro) => (
                    <button
                      key={macro}
                      type="button"
                      onClick={() => setHumanDraft(macro)}
                      className="whitespace-nowrap rounded-full border border-[#0B1F1B]/10 bg-white px-2.5 py-1 text-[10.5px] text-[#0B1F1B]/70 hover:border-indigo-400 hover:text-indigo-700"
                    >
                      {macro.slice(0, 38)}…
                    </button>
                  ))}
                </div>
              )}

              <form
                onSubmit={handleSendHumanReply}
                className="flex items-center gap-2 border-t border-[#0B1F1B]/8 bg-white p-3"
              >
                <input
                  value={humanDraft}
                  onChange={(e) => setHumanDraft(e.target.value)}
                  disabled={detail.shipment.opted_out}
                  placeholder={
                    detail.shipment.opted_out
                      ? "Outbound blocked (customer opted out)"
                      : "Reply as Gurugram NDR Desk…"
                  }
                  className="flex-1 rounded-xl border border-[#0B1F1B]/12 bg-[#FAFAF7] px-3.5 py-2 text-xs text-[#0B1F1B] focus:border-indigo-500 focus:bg-white disabled:opacity-60"
                />
                <button
                  type="submit"
                  disabled={
                    actionBusy || !humanDraft.trim() || detail.shipment.opted_out
                  }
                  className="inline-flex items-center gap-1.5 rounded-xl bg-indigo-600 px-3.5 py-2 text-xs font-semibold text-white hover:bg-indigo-700 disabled:opacity-50"
                >
                  <Send className="h-3.5 w-3.5" />
                  Send
                </button>
              </form>
            </>
          )}
        </section>

        {/* Right: Tabbed Inspector */}
        <section className="flex flex-col overflow-hidden rounded-2xl border border-[#0B1F1B]/10 bg-white shadow-sm lg:col-span-4 lg:h-[670px]">
          <div className="grid grid-cols-3 border-b border-[#0B1F1B]/8 bg-[#FAFAF7] p-1">
            {(
              [
                { id: "overview", label: "Overview" },
                { id: "writes", label: `TMS (${detail?.write_ops.length ?? 0})` },
                { id: "timeline", label: `Timeline (${detail?.timeline.length ?? 0})` },
              ] as const
            ).map((t) => (
              <button
                key={t.id}
                onClick={() => setInspectorTab(t.id)}
                className={`rounded-lg py-2 text-xs font-semibold transition ${
                  inspectorTab === t.id
                    ? "bg-white text-[#0B1F1B] shadow-sm"
                    : "text-[#0B1F1B]/55 hover:text-[#0B1F1B]"
                }`}
              >
                {t.label}
              </button>
            ))}
          </div>

          <div className="flex-1 overflow-y-auto p-4 scrollbar-thin">
            {!detail ? (
              <p className="text-xs text-[#0B1F1B]/45">Select a conversation.</p>
            ) : inspectorTab === "overview" ? (
              <div className="space-y-4">
                <dl className="grid grid-cols-2 gap-3 text-xs">
                  <InfoCell label="TMS Status" value={detail.shipment.tms_status} bold />
                  <InfoCell
                    label="Payment"
                    value={`${detail.shipment.payment_mode} · ₹${detail.shipment.cod_amount}`}
                    bold
                  />
                  <InfoCell
                    label="Reason Code"
                    value={REASON_LABELS[detail.shipment.reason_code] || detail.shipment.reason_code}
                  />
                  <InfoCell label="Attempt #" value={`#${detail.shipment.attempt_no}`} mono />
                  <InfoCell
                    label="Next Attempt"
                    value={
                      detail.shipment.next_attempt
                        ? `${detail.shipment.next_attempt.date} (${detail.shipment.next_attempt.slot})`
                        : "Not scheduled"
                    }
                    span2
                  />
                  <InfoCell
                    label="Delivery Address (Masked)"
                    value={`${detail.shipment.address_masked}${
                      detail.shipment.address_landmark
                        ? ` · Near ${detail.shipment.address_landmark}`
                        : ""
                    }`}
                    span2
                  />
                  {detail.shipment.payment_link && (
                    <div className="col-span-2 rounded-xl border border-emerald-200 bg-emerald-50/70 p-2.5">
                      <div className="text-[10px] font-semibold uppercase tracking-wide text-emerald-800">
                        Prepaid Payment Link
                      </div>
                      <div className="mt-0.5 truncate font-mono text-[11px] text-emerald-900">
                        {detail.shipment.payment_link}
                      </div>
                    </div>
                  )}
                </dl>

                <div className="rounded-xl border border-[#0B1F1B]/8 bg-[#FAFAF7] p-3">
                  <div className="text-[11px] font-semibold text-[#0B1F1B]">
                    LLM &amp; Unit Economics
                  </div>
                  <div className="mt-2 grid grid-cols-3 gap-2 text-xs">
                    <div>
                      <div className="text-[10px] text-[#0B1F1B]/50">Tokens in</div>
                      <div className="font-mono font-semibold tabular-nums">
                        {detail.llm_tokens_in}
                      </div>
                    </div>
                    <div>
                      <div className="text-[10px] text-[#0B1F1B]/50">Tokens out</div>
                      <div className="font-mono font-semibold tabular-nums">
                        {detail.llm_tokens_out}
                      </div>
                    </div>
                    <div>
                      <div className="text-[10px] text-[#0B1F1B]/50">Est. Cost</div>
                      <div className="font-mono font-semibold text-emerald-700 tabular-nums">
                        ₹{detail.cost_inr.toFixed(4)}
                      </div>
                    </div>
                  </div>
                </div>

                {detail.outcome_action && (
                  <div className="rounded-xl border border-emerald-200 bg-emerald-50/50 p-3 text-xs">
                    <div className="text-[10px] font-semibold uppercase tracking-wide text-emerald-800">
                      Structured Outcome
                    </div>
                    <div className="mt-1 font-mono font-semibold text-[#0B1F1B]">
                      {detail.outcome_action}
                    </div>
                    {detail.outcome_payload && (
                      <pre className="mt-1.5 overflow-x-auto rounded-lg bg-white/80 p-2 font-mono text-[10.5px] text-[#0B1F1B]/80">
                        {JSON.stringify(detail.outcome_payload, null, 2)}
                      </pre>
                    )}
                  </div>
                )}
              </div>
            ) : inspectorTab === "writes" ? (
              detail.write_ops.length === 0 ? (
                <p className="py-6 text-center text-xs text-[#0B1F1B]/45">
                  No TMS write-backs executed for this shipment yet.
                </p>
              ) : (
                <div className="space-y-2.5">
                  {detail.write_ops.map((op) => (
                    <div
                      key={op.id}
                      className="rounded-xl border border-[#0B1F1B]/10 bg-[#FAFAF7] p-3 text-xs"
                    >
                      <div className="flex items-center justify-between gap-2">
                        <span className="font-mono font-semibold text-[#0B1F1B]">
                          {op.action}
                        </span>
                        <div className="flex items-center gap-1">
                          {op.reconciled && (
                            <span className="rounded-full bg-amber-100 px-2 py-0.5 text-[9.5px] font-semibold text-amber-800">
                              RECONCILED
                            </span>
                          )}
                          <span
                            className={`rounded-full px-2 py-0.5 text-[9.5px] font-semibold ${
                              op.status === "SUCCEEDED"
                                ? "bg-emerald-100 text-emerald-800"
                                : "bg-rose-100 text-rose-800"
                            }`}
                          >
                            {op.status}
                          </span>
                        </div>
                      </div>
                      <div className="mt-2 flex items-center justify-between gap-2 rounded-lg bg-white px-2 py-1.5 border border-[#0B1F1B]/8">
                        <span className="truncate font-mono text-[10px] text-[#0B1F1B]/70">
                          {op.idempotency_key}
                        </span>
                        <button
                          onClick={() => copyKey(op.idempotency_key)}
                          className="shrink-0 text-[#0B1F1B]/45 hover:text-emerald-700"
                          title="Copy Idempotency-Key"
                        >
                          {copiedKey === op.idempotency_key ? (
                            <Check className="h-3.5 w-3.5 text-emerald-600" />
                          ) : (
                            <Copy className="h-3.5 w-3.5" />
                          )}
                        </button>
                      </div>
                      <div className="mt-1.5 text-[10.5px] text-[#0B1F1B]/55">
                        {op.endpoint} · {op.attempts} attempt(s)
                      </div>
                    </div>
                  ))}
                </div>
              )
            ) : (
              <ol className="space-y-3.5 border-l border-[#0B1F1B]/12 pl-3.5">
                {detail.timeline.map((ev) => (
                  <li key={ev.id} className="relative">
                    <span
                      className={`absolute -left-[18.5px] top-1.5 h-2 w-2 rounded-full ring-2 ring-white ${
                        ev.event_type.includes("SUCCEEDED") || ev.event_type.includes("RECONCILED")
                          ? "bg-emerald-600"
                          : ev.event_type.includes("REJECTED") || ev.event_type.includes("FAILED")
                            ? "bg-rose-500"
                            : ev.event_type.includes("OPTED")
                              ? "bg-slate-600"
                              : "bg-sky-500"
                      }`}
                    />
                    <div className="flex items-center justify-between gap-2">
                      <span className="font-mono text-[10.5px] font-semibold text-[#0B1F1B]">
                        {ev.event_type}
                      </span>
                      <span className="text-[10px] text-[#0B1F1B]/45 whitespace-nowrap">
                        {formatDateTime(ev.created_at)}
                      </span>
                    </div>
                    <p className="mt-0.5 text-[11.5px] leading-relaxed text-[#0B1F1B]/70">
                      {ev.summary}
                    </p>
                  </li>
                ))}
              </ol>
            )}
          </div>
        </section>
      </div>

      <NewDemoNdrModal
        open={showDemoModal}
        onClose={() => setShowDemoModal(false)}
        onCreated={async (id, openInChat) => {
          if (openInChat) {
            router.push(`/chat/${id}`);
            return;
          }
          await loadListAndMetrics();
          setSelectedId(id);
          setQueueTab("ALL");
          flash("New NDR conversation launched");
        }}
      />
    </div>
  );
}

function KpiCard({
  label,
  value,
  meta,
  icon: Icon,
  dot,
  highlight,
  onClick,
}: {
  label: string;
  value: string;
  meta: string;
  icon: React.ComponentType<{ className?: string }>;
  dot: string;
  highlight?: boolean;
  onClick: () => void;
}) {
  return (
    <button
      onClick={onClick}
      className={`group rounded-2xl border px-4 py-3.5 text-left transition hover:-translate-y-0.5 hover:shadow-md ${
        highlight
          ? "border-emerald-300/80 bg-emerald-50/55"
          : "border-[#0B1F1B]/10 bg-white"
      }`}
    >
      <div className="flex items-center justify-between">
        <span className="inline-flex items-center gap-1.5 text-[11px] font-medium text-[#0B1F1B]/60">
          <span className={`h-1.5 w-1.5 rounded-full ${dot}`} />
          {label}
        </span>
        <Icon className="h-3.5 w-3.5 text-[#0B1F1B]/30 transition group-hover:text-emerald-700" />
      </div>
      <div className="mt-1.5 font-display text-2xl font-bold tracking-tight text-[#0B1F1B] tabular-nums">
        {value}
      </div>
      <div className="mt-0.5 text-[10.5px] text-[#0B1F1B]/50">{meta}</div>
    </button>
  );
}

function InfoCell({
  label,
  value,
  bold,
  mono,
  span2,
}: {
  label: string;
  value: string;
  bold?: boolean;
  mono?: boolean;
  span2?: boolean;
}) {
  return (
    <div className={span2 ? "col-span-2" : ""}>
      <dt className="text-[10.5px] text-[#0B1F1B]/50">{label}</dt>
      <dd
        className={`mt-0.5 text-xs text-[#0B1F1B] ${bold ? "font-semibold" : "font-medium"} ${
          mono ? "font-mono" : ""
        }`}
      >
        {value}
      </dd>
    </div>
  );
}
