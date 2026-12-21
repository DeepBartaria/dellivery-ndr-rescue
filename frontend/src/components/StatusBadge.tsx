"use client";

export const STATUS_STYLES: Record<string, { label: string; cls: string }> = {
  OPEN: { label: "Open", cls: "bg-sky-50 text-sky-700 border-sky-200" },
  AWAITING_CONFIRMATION: {
    label: "Awaiting Confirm",
    cls: "bg-amber-50 text-amber-700 border-amber-200",
  },
  RESOLVED: { label: "Rescued", cls: "bg-emerald-50 text-emerald-700 border-emerald-200" },
  RTO_CONFIRMED: { label: "RTO", cls: "bg-rose-50 text-rose-700 border-rose-200" },
  OPTED_OUT: { label: "Opted Out", cls: "bg-slate-100 text-slate-700 border-slate-300" },
  CLOSED_POLITELY: {
    label: "Closed (Abuse)",
    cls: "bg-purple-50 text-purple-700 border-purple-200",
  },
  NEEDS_OPS: { label: "Needs Ops", cls: "bg-orange-50 text-orange-700 border-orange-200" },
  HUMAN_TAKEOVER: {
    label: "Human Takeover",
    cls: "bg-indigo-50 text-indigo-700 border-indigo-200",
  },
};

export const LANG_LABELS: Record<string, string> = {
  en: "EN",
  hinglish: "Hinglish",
  hi: "हिन्दी",
  ta: "தமிழ்",
};

export const REASON_LABELS: Record<string, string> = {
  CUSTOMER_NOT_REACHABLE: "Not Reachable",
  ADDRESS_ISSUE: "Address Issue",
  FUTURE_DELIVERY_REQUESTED: "Future Slot",
  CUSTOMER_REFUSED: "Refused",
  COD_NOT_READY: "COD Not Ready",
};

export function StatusBadge({ status }: { status: string }) {
  const s = STATUS_STYLES[status] || {
    label: status,
    cls: "bg-slate-50 text-slate-600 border-slate-200",
  };
  return (
    <span
      className={`inline-flex items-center rounded-full border px-2 py-0.5 text-[10px] font-semibold tracking-wide whitespace-nowrap ${s.cls}`}
    >
      {s.label}
    </span>
  );
}

export function LangBadge({ lang }: { lang: string }) {
  return (
    <span className="inline-flex items-center rounded border border-slate-200 bg-slate-50 px-1.5 py-0.5 text-[10px] font-medium text-slate-600">
      {LANG_LABELS[lang] || lang}
    </span>
  );
}

export function formatTime(iso?: string | null): string {
  if (!iso) return "";
  try {
    return new Date(iso).toLocaleTimeString("en-IN", {
      hour: "2-digit",
      minute: "2-digit",
    });
  } catch {
    return "";
  }
}

export function formatDateTime(iso?: string | null): string {
  if (!iso) return "—";
  try {
    return new Date(iso).toLocaleString("en-IN", {
      day: "2-digit",
      month: "short",
      hour: "2-digit",
      minute: "2-digit",
    });
  } catch {
    return "—";
  }
}
