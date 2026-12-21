"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import {
  AlertTriangle,
  ArrowUpRight,
  Bell,
  Bot,
  CheckCircle2,
  Clock,
  Eye,
  EyeOff,
  IndianRupee,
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
  Bar,
  BarChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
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
  formatTime,
} from "@/components/StatusBadge";
import { NewDemoNdrModal } from "@/components/NewDemoNdrModal";

export default function OpsConsolePage() {
  const [conversations, setConversations] = useState<ConversationSummaryOut[]>([]);
  const [metrics, setMetrics] = useState<MetricsOut | null>(null);
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [detail, setDetail] = useState<ConversationDetailOut | null>(null);
  const [loadingList, setLoadingList] = useState(true);
  const [showMaskedAudit, setShowMaskedAudit] = useState(false);
  const [humanDraft, setHumanDraft] = useState("");
  const [actionBusy, setActionBusy] = useState(false);
  const [toast, setToast] = useState<string | null>(null);
  const [showDemoModal, setShowDemoModal] = useState(false);

  // Filters
  const [search, setSearch] = useState("");
  const [statusFilter, setStatusFilter] = useState("");
  const [reasonFilter, setReasonFilter] = useState("");
  const [langFilter, setLangFilter] = useState("");

  const flash = (msg: string) => {
    setToast(msg);
    setTimeout(() => setToast(null), 3500);
  };

  const loadListAndMetrics = useCallback(async () => {
    try {
      const [list, m] = await Promise.all([
        fetchConversations({
          status: statusFilter || undefined,
          reason_code: reasonFilter || undefined,
          language: langFilter || undefined,
          search: search || undefined,
        }),
        fetchMetrics(),
      ]);
      setConversations(list);
      setMetrics(m);
      setSelectedId((prev) => prev || list[0]?.id || null);
    } catch (err) {
      flash(`API error: ${err instanceof Error ? err.message : "check backend"}`);
    } finally {
      setLoadingList(false);
    }
  }, [statusFilter, reasonFilter, langFilter, search]);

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
      // fallback silently
    }
    return () => {
      es?.close();
    };
  }, [loadListAndMetrics, loadDetail, selectedId]);

  async function handleTakeover() {
    if (!detail) return;
    setActionBusy(true);
    try {
      await takeoverConversation(detail.id, "Gurugram NDR Desk");
      await loadDetail(detail.id);
      await loadListAndMetrics();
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
      await loadDetail(detail.id);
      await loadListAndMetrics();
      flash("Returned conversation to AI agent");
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
      await loadDetail(detail.id);
      await loadListAndMetrics();
      flash("Reply sent as NDR Desk Agent");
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
      await loadDetail(detail.id);
      await loadListAndMetrics();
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
      await loadDetail(detail.id);
      await loadListAndMetrics();
      flash(`Voice call (${r.provider}): ${r.status}`);
    } catch (err) {
      flash(err instanceof Error ? err.message : "Voice call failed");
    } finally {
      setActionBusy(false);
    }
  }

  const reasonChartData = metrics
    ? Object.entries(metrics.by_reason).map(([k, v]) => ({
        name: REASON_LABELS[k] || k,
        count: v,
      }))
    : [];

  return (
    <div className="mx-auto flex w-full max-w-[1600px] flex-1 flex-col gap-4 px-4 py-4 sm:px-6">
      {toast && (
        <div className="fixed bottom-5 right-5 z-50 rounded-lg bg-slate-900 px-4 py-2.5 text-xs font-medium text-white shadow-lg">
          {toast}
        </div>
      )}

      {/* Header + Actions */}
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-lg font-semibold tracking-tight text-slate-900">
            Live NDR Rescue Console
          </h1>
          <p className="text-xs text-slate-500">
            Real-time queue, PII-masked AI audit, idempotent TMS write-backs &amp; one-click human takeover
          </p>
        </div>
        <div className="flex items-center gap-2">
          <button
            onClick={() => {
              loadListAndMetrics();
              if (selectedId) loadDetail(selectedId);
            }}
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-white px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50"
          >
            <RefreshCw className="h-3.5 w-3.5" />
            Refresh
          </button>
          <button
            onClick={() => setShowDemoModal(true)}
            className="inline-flex items-center gap-1.5 rounded-lg bg-emerald-600 px-3.5 py-1.5 text-xs font-semibold text-white shadow-sm hover:bg-emerald-700"
          >
            <Plus className="h-3.5 w-3.5" />
            Simulate NDR
          </button>
        </div>
      </div>

      {/* KPI Strip */}
      <div className="grid grid-cols-2 gap-3 md:grid-cols-3 lg:grid-cols-6">
        <KpiCard
          label="Contacted"
          value={metrics ? `${metrics.contacted}` : "—"}
          sub={metrics ? `${metrics.open_active} active` : ""}
          icon={MessageSquare}
          tone="slate"
        />
        <KpiCard
          label="Rescued %"
          value={metrics ? `${metrics.rescued_rate_pct}%` : "—"}
          sub={metrics ? `${metrics.rescued} saved` : "Target > 70%"}
          icon={CheckCircle2}
          tone="emerald"
        />
        <KpiCard
          label="RTO Rate"
          value={metrics ? `${metrics.rto_rate_pct}%` : "—"}
          sub="Baseline 31% → <24%"
          icon={AlertTriangle}
          tone="rose"
        />
        <KpiCard
          label="Median TTR"
          value={
            metrics?.median_time_to_resolve_minutes != null
              ? `${metrics.median_time_to_resolve_minutes}m`
              : "—"
          }
          sub="Target < 120m"
          icon={Clock}
          tone="sky"
        />
        <KpiCard
          label="Cost / Rescued"
          value={metrics ? `₹${metrics.cost_per_rescued_inr.toFixed(2)}` : "—"}
          sub="Budget < ₹10.00"
          icon={IndianRupee}
          tone="amber"
        />
        <KpiCard
          label="Freight Saved"
          value={
            metrics
              ? `₹${metrics.estimated_freight_saved_inr.toLocaleString("en-IN")}`
              : "—"
          }
          sub={metrics ? `${metrics.needs_ops} needs ops` : ""}
          icon={ShieldCheck}
          tone="emerald"
        />
      </div>

      {/* Filters + Main 3-Pane Workspace */}
      <div className="grid flex-1 grid-cols-1 gap-4 lg:grid-cols-12">
        {/* Left Pane: Queue */}
        <section className="flex flex-col rounded-xl border border-slate-200 bg-white shadow-sm lg:col-span-3 lg:max-h-[680px]">
          <div className="space-y-2 border-b border-slate-100 p-3">
            <div className="relative">
              <Search className="absolute left-2.5 top-2 h-3.5 w-3.5 text-slate-400" />
              <input
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                placeholder="Search AWB or brand..."
                className="w-full rounded-lg border border-slate-200 bg-slate-50 py-1.5 pl-8 pr-3 text-xs focus:border-emerald-500 focus:bg-white focus:outline-none"
              />
            </div>
            <div className="grid grid-cols-3 gap-1.5">
              <select
                value={statusFilter}
                onChange={(e) => setStatusFilter(e.target.value)}
                className="rounded border border-slate-200 bg-white px-1.5 py-1 text-[11px] text-slate-700"
              >
                <option value="">All Status</option>
                <option value="OPEN">Open</option>
                <option value="AWAITING_CONFIRMATION">Awaiting</option>
                <option value="RESOLVED">Rescued</option>
                <option value="RTO_CONFIRMED">RTO</option>
                <option value="NEEDS_OPS">Needs Ops</option>
                <option value="HUMAN_TAKEOVER">Takeover</option>
                <option value="OPTED_OUT">Opted Out</option>
                <option value="CLOSED_POLITELY">Abuse Closed</option>
              </select>
              <select
                value={reasonFilter}
                onChange={(e) => setReasonFilter(e.target.value)}
                className="rounded border border-slate-200 bg-white px-1.5 py-1 text-[11px] text-slate-700"
              >
                <option value="">Reason</option>
                <option value="CUSTOMER_NOT_REACHABLE">Unreachable</option>
                <option value="ADDRESS_ISSUE">Address</option>
                <option value="FUTURE_DELIVERY_REQUESTED">Future</option>
                <option value="CUSTOMER_REFUSED">Refused</option>
                <option value="COD_NOT_READY">COD</option>
              </select>
              <select
                value={langFilter}
                onChange={(e) => setLangFilter(e.target.value)}
                className="rounded border border-slate-200 bg-white px-1.5 py-1 text-[11px] text-slate-700"
              >
                <option value="">Lang</option>
                <option value="en">EN</option>
                <option value="hinglish">Hinglish</option>
                <option value="hi">Hindi</option>
                <option value="ta">Tamil</option>
              </select>
            </div>
          </div>

          <div className="flex-1 divide-y divide-slate-100 overflow-y-auto scrollbar-thin">
            {loadingList ? (
              <div className="p-6 text-center text-xs text-slate-400">
                Loading conversations…
              </div>
            ) : conversations.length === 0 ? (
              <div className="p-6 text-center text-xs text-slate-400">
                No conversations match. Click &ldquo;Simulate NDR&rdquo; to launch one.
              </div>
            ) : (
              conversations.map((c) => {
                const selected = c.id === selectedId;
                return (
                  <button
                    key={c.id}
                    onClick={() => setSelectedId(c.id)}
                    className={`w-full px-3 py-2.5 text-left transition-colors ${
                      selected
                        ? "bg-emerald-50/70 border-l-2 border-emerald-600"
                        : "hover:bg-slate-50 border-l-2 border-transparent"
                    }`}
                  >
                    <div className="flex items-center justify-between gap-2">
                      <span className="truncate font-mono text-[11px] font-semibold text-slate-900">
                        {c.awb}
                      </span>
                      <StatusBadge status={c.status} />
                    </div>
                    <div className="mt-1 flex items-center justify-between gap-2 text-[11px] text-slate-600">
                      <span className="truncate font-medium">{c.brand}</span>
                      <span className="text-[10px] text-slate-500">₹{c.cod_amount}</span>
                    </div>
                    <div className="mt-1 flex items-center gap-1.5">
                      <LangBadge lang={c.language} />
                      <span className="truncate text-[10px] text-slate-500">
                        {REASON_LABELS[c.reason_code] || c.reason_code}
                      </span>
                    </div>
                    {c.last_message_preview && (
                      <p className="mt-1 truncate text-[11px] text-slate-400">
                        {c.last_message_preview}
                      </p>
                    )}
                  </button>
                );
              })
            )}
          </div>
        </section>

        {/* Center Pane: Conversation Thread */}
        <section className="flex flex-col rounded-xl border border-slate-200 bg-white shadow-sm lg:col-span-5 lg:max-h-[680px]">
          {!detail ? (
            <div className="flex flex-1 items-center justify-center p-8 text-xs text-slate-400">
              Select a conversation to inspect messages and take action.
            </div>
          ) : (
            <>
              <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-100 px-4 py-3">
                <div>
                  <div className="flex items-center gap-2">
                    <span className="font-mono text-sm font-semibold text-slate-900">
                      {detail.awb}
                    </span>
                    <StatusBadge status={detail.status} />
                    <LangBadge lang={detail.language} />
                  </div>
                  <div className="mt-0.5 text-[11px] text-slate-500">
                    {detail.brand} · {detail.shipment.customer_name_masked} (
                    {detail.shipment.customer_phone_masked}) · ₹{detail.shipment.cod_amount}
                  </div>
                </div>
                <div className="flex flex-wrap items-center gap-1.5">
                  <button
                    onClick={() => setShowMaskedAudit((v) => !v)}
                    title="Toggle PII-masked text sent to LLM"
                    className={`inline-flex items-center gap-1 rounded-lg border px-2 py-1 text-[11px] font-medium ${
                      showMaskedAudit
                        ? "border-emerald-300 bg-emerald-50 text-emerald-700"
                        : "border-slate-200 bg-white text-slate-600 hover:bg-slate-50"
                    }`}
                  >
                    {showMaskedAudit ? (
                      <Eye className="h-3 w-3" />
                    ) : (
                      <EyeOff className="h-3 w-3" />
                    )}
                    PII View
                  </button>
                  <Link
                    href={`/chat/${detail.id}`}
                    className="inline-flex items-center gap-1 rounded-lg border border-slate-200 bg-white px-2 py-1 text-[11px] font-medium text-emerald-700 hover:bg-emerald-50"
                  >
                    Customer Chat
                    <ArrowUpRight className="h-3 w-3" />
                  </Link>
                </div>
              </div>

              {/* Action Bar */}
              <div className="flex flex-wrap items-center gap-1.5 border-b border-slate-100 bg-slate-50/70 px-4 py-2">
                {detail.status === "HUMAN_TAKEOVER" ? (
                  <button
                    disabled={actionBusy}
                    onClick={handleRelease}
                    className="inline-flex items-center gap-1 rounded-md bg-emerald-600 px-2.5 py-1 text-[11px] font-semibold text-white hover:bg-emerald-700"
                  >
                    <Bot className="h-3 w-3" />
                    Release to AI
                  </button>
                ) : (
                  <button
                    disabled={actionBusy}
                    onClick={handleTakeover}
                    className="inline-flex items-center gap-1 rounded-md bg-indigo-600 px-2.5 py-1 text-[11px] font-semibold text-white hover:bg-indigo-700"
                  >
                    <UserCheck className="h-3 w-3" />
                    Human Takeover
                  </button>
                )}
                <button
                  disabled={actionBusy || detail.shipment.opted_out}
                  onClick={handleRemind}
                  className="inline-flex items-center gap-1 rounded-md border border-slate-200 bg-white px-2.5 py-1 text-[11px] font-medium text-slate-700 hover:bg-slate-50 disabled:opacity-50"
                >
                  <Bell className="h-3 w-3" />
                  Reminder ({detail.reminder_count}/1)
                </button>
                <button
                  disabled={actionBusy || detail.shipment.opted_out}
                  onClick={handleVoiceCall}
                  className="inline-flex items-center gap-1 rounded-md border border-slate-200 bg-white px-2.5 py-1 text-[11px] font-medium text-slate-700 hover:bg-slate-50 disabled:opacity-50"
                >
                  <PhoneCall className="h-3 w-3" />
                  Voice Call{detail.voice_call_status ? ` (${detail.voice_call_status})` : ""}
                </button>
              </div>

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
                        className={`max-w-[82%] rounded-xl px-3 py-2 text-xs shadow-sm ${
                          isCust
                            ? "bg-white text-slate-900 rounded-tl-sm"
                            : isHuman
                              ? "bg-indigo-600 text-white rounded-tr-sm"
                              : "bg-wa-out text-slate-900 rounded-tr-sm"
                        }`}
                      >
                        <div
                          className={`mb-0.5 flex items-center gap-1.5 text-[10px] font-semibold ${
                            isHuman ? "text-indigo-100" : "text-slate-500"
                          }`}
                        >
                          <span>
                            {isCust
                              ? "Customer"
                              : isHuman
                                ? "Human Ops"
                                : "AI Agent"}
                          </span>
                          {m.intent && (
                            <span className="rounded bg-black/5 px-1 font-normal">
                              {m.intent}
                            </span>
                          )}
                        </div>
                        <p className="whitespace-pre-wrap leading-relaxed">
                          {showMaskedAudit && m.llm_text_masked
                            ? m.llm_text_masked
                            : m.text}
                        </p>
                        {showMaskedAudit && m.llm_text_masked && (
                          <div className="mt-1 rounded bg-emerald-50 px-1.5 py-0.5 text-[10px] text-emerald-700 border border-emerald-200">
                            LLM-safe masked view
                          </div>
                        )}
                        <div
                          className={`mt-1 text-right text-[10px] ${
                            isHuman ? "text-indigo-200" : "text-slate-400"
                          }`}
                        >
                          {formatTime(m.created_at)}
                        </div>
                      </div>
                    </div>
                  );
                })}
              </div>

              {/* Human Ops Reply Input */}
              <form
                onSubmit={handleSendHumanReply}
                className="flex items-center gap-2 border-t border-slate-100 bg-white p-3"
              >
                <input
                  value={humanDraft}
                  onChange={(e) => setHumanDraft(e.target.value)}
                  disabled={detail.shipment.opted_out}
                  placeholder={
                    detail.shipment.opted_out
                      ? "Customer opted out (STOP) — replies blocked"
                      : "Reply as Gurugram NDR Desk (auto-enables Human Takeover)…"
                  }
                  className="flex-1 rounded-lg border border-slate-200 bg-slate-50 px-3 py-2 text-xs focus:border-indigo-500 focus:bg-white focus:outline-none disabled:opacity-60"
                />
                <button
                  type="submit"
                  disabled={
                    actionBusy || !humanDraft.trim() || detail.shipment.opted_out
                  }
                  className="inline-flex items-center gap-1 rounded-lg bg-indigo-600 px-3 py-2 text-xs font-semibold text-white hover:bg-indigo-700 disabled:opacity-50"
                >
                  <Send className="h-3.5 w-3.5" />
                  Send
                </button>
              </form>
            </>
          )}
        </section>

        {/* Right Pane: Shipment Details, Idempotent Write-Ops & Timeline */}
        <section className="flex flex-col gap-3 lg:col-span-4 lg:max-h-[680px] lg:overflow-y-auto scrollbar-thin">
          {detail && (
            <>
              <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
                <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-500">
                  Shipment Summary (PII Masked)
                </h3>
                <dl className="mt-2.5 grid grid-cols-2 gap-x-3 gap-y-2 text-xs">
                  <div>
                    <dt className="text-[10px] text-slate-400">TMS Status</dt>
                    <dd className="font-semibold text-slate-900">
                      {detail.shipment.tms_status}
                    </dd>
                  </div>
                  <div>
                    <dt className="text-[10px] text-slate-400">Payment Mode</dt>
                    <dd className="font-semibold text-slate-900">
                      {detail.shipment.payment_mode} (₹{detail.shipment.cod_amount})
                    </dd>
                  </div>
                  <div>
                    <dt className="text-[10px] text-slate-400">Next Attempt</dt>
                    <dd className="font-medium text-slate-800">
                      {detail.shipment.next_attempt
                        ? `${detail.shipment.next_attempt.date} (${detail.shipment.next_attempt.slot})`
                        : "—"}
                    </dd>
                  </div>
                  <div>
                    <dt className="text-[10px] text-slate-400">Cost (this conv)</dt>
                    <dd className="font-medium text-emerald-700">
                      ₹{detail.cost_inr.toFixed(4)}
                    </dd>
                  </div>
                  <div className="col-span-2">
                    <dt className="text-[10px] text-slate-400">Address</dt>
                    <dd className="text-slate-700">
                      {detail.shipment.address_masked}
                      {detail.shipment.address_landmark
                        ? ` · Near ${detail.shipment.address_landmark}`
                        : ""}
                    </dd>
                  </div>
                  {detail.shipment.payment_link && (
                    <div className="col-span-2">
                      <dt className="text-[10px] text-slate-400">Payment Link</dt>
                      <dd className="truncate font-mono text-[11px] text-emerald-700">
                        {detail.shipment.payment_link}
                      </dd>
                    </div>
                  )}
                </dl>
              </div>

              <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
                <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-500">
                  Idempotent TMS Write-Backs ({detail.write_ops.length})
                </h3>
                {detail.write_ops.length === 0 ? (
                  <p className="mt-2 text-xs text-slate-400">
                    No TMS writes executed yet.
                  </p>
                ) : (
                  <div className="mt-2 space-y-2">
                    {detail.write_ops.map((op) => (
                      <div
                        key={op.id}
                        className="rounded-lg border border-slate-100 bg-slate-50 p-2.5 text-[11px]"
                      >
                        <div className="flex items-center justify-between">
                          <span className="font-semibold text-slate-900">
                            {op.action}
                          </span>
                          <div className="flex items-center gap-1">
                            {op.reconciled && (
                              <span className="rounded bg-amber-100 px-1.5 py-0.5 text-[9px] font-semibold text-amber-800">
                                RECONCILED
                              </span>
                            )}
                            <span
                              className={`rounded px-1.5 py-0.5 text-[9px] font-semibold ${
                                op.status === "SUCCEEDED"
                                  ? "bg-emerald-100 text-emerald-800"
                                  : "bg-rose-100 text-rose-800"
                              }`}
                            >
                              {op.status}
                            </span>
                          </div>
                        </div>
                        <div className="mt-1 font-mono text-[10px] text-slate-500 truncate">
                          Key: {op.idempotency_key}
                        </div>
                        <div className="mt-0.5 text-[10px] text-slate-400">
                          {op.endpoint} · {op.attempts} attempt(s)
                        </div>
                      </div>
                    ))}
                  </div>
                )}
              </div>

              <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
                <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-500">
                  Shipment Timeline ({detail.timeline.length})
                </h3>
                <ol className="mt-3 space-y-3 border-l border-slate-200 pl-3">
                  {detail.timeline.map((ev) => (
                    <li key={ev.id} className="relative">
                      <span className="absolute -left-[16.5px] top-1 h-2 w-2 rounded-full bg-emerald-500 ring-2 ring-white" />
                      <div className="flex items-center justify-between gap-2">
                        <span className="font-mono text-[10px] font-semibold text-slate-700">
                          {ev.event_type}
                        </span>
                        <span className="text-[10px] text-slate-400">
                          {formatDateTime(ev.created_at)}
                        </span>
                      </div>
                      <p className="mt-0.5 text-[11px] text-slate-600">
                        {ev.summary}
                      </p>
                    </li>
                  ))}
                </ol>
              </div>
            </>
          )}

          {/* Compact Reason Breakdown Chart */}
          {reasonChartData.length > 0 && (
            <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
              <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-500">
                NDR Volume by Reason
              </h3>
              <div className="mt-2 h-36 w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={reasonChartData}>
                    <XAxis
                      dataKey="name"
                      tick={{ fontSize: 10, fill: "#64748b" }}
                      axisLine={false}
                      tickLine={false}
                    />
                    <YAxis hide allowDecimals={false} />
                    <Tooltip
                      contentStyle={{ fontSize: 11, borderRadius: 8 }}
                    />
                    <Bar
                      dataKey="count"
                      fill="#10b981"
                      radius={[4, 4, 0, 0]}
                    />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>
          )}
        </section>
      </div>

      <NewDemoNdrModal
        open={showDemoModal}
        onClose={() => setShowDemoModal(false)}
        onCreated={async (id) => {
          await loadListAndMetrics();
          setSelectedId(id);
          flash("New NDR conversation launched");
        }}
      />
    </div>
  );
}

function KpiCard({
  label,
  value,
  sub,
  icon: Icon,
  tone,
}: {
  label: string;
  value: string;
  sub: string;
  icon: React.ComponentType<{ className?: string }>;
  tone: "slate" | "emerald" | "rose" | "sky" | "amber";
}) {
  const toneCls = {
    slate: "bg-slate-100 text-slate-700",
    emerald: "bg-emerald-50 text-emerald-700",
    rose: "bg-rose-50 text-rose-700",
    sky: "bg-sky-50 text-sky-700",
    amber: "bg-amber-50 text-amber-700",
  }[tone];

  return (
    <div className="rounded-xl border border-slate-200 bg-white px-3.5 py-3 shadow-sm">
      <div className="flex items-center justify-between">
        <span className="text-[11px] font-medium text-slate-500">{label}</span>
        <span className={`rounded-md p-1 ${toneCls}`}>
          <Icon className="h-3.5 w-3.5" />
        </span>
      </div>
      <div className="mt-1.5 text-xl font-bold tracking-tight text-slate-900">
        {value}
      </div>
      <div className="mt-0.5 text-[10px] text-slate-400">{sub}</div>
    </div>
  );
}
