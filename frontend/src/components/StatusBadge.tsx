"use client";

export const STATUS_STYLES: Record<
  string,
  { label: string; cls: string; dot: string }
> = {
  OPEN: {
    label: "Open",
    cls: "bg-sky-50 text-sky-800 border-sky-200/80",
    dot: "bg-sky-500",
  },
  AWAITING_CONFIRMATION: {
    label: "Awaiting",
    cls: "bg-amber-50 text-amber-800 border-amber-200/80",
    dot: "bg-amber-500",
  },
  RESOLVED: {
    label: "Rescued",
    cls: "bg-emerald-50 text-emerald-800 border-emerald-200/80",
    dot: "bg-emerald-600",
  },
  RTO_CONFIRMED: {
    label: "RTO",
    cls: "bg-rose-50 text-rose-800 border-rose-200/80",
    dot: "bg-rose-500",
  },
  OPTED_OUT: {
    label: "Opted Out",
    cls: "bg-slate-100 text-slate-700 border-slate-300/80",
    dot: "bg-slate-500",
  },
  CLOSED_POLITELY: {
    label: "Closed",
    cls: "bg-purple-50 text-purple-800 border-purple-200/80",
    dot: "bg-purple-500",
  },
  NEEDS_OPS: {
    label: "Needs Ops",
    cls: "bg-orange-50 text-orange-800 border-orange-200/80",
    dot: "bg-orange-500",
  },
  HUMAN_TAKEOVER: {
    label: "Takeover",
    cls: "bg-indigo-50 text-indigo-800 border-indigo-200/80",
    dot: "bg-indigo-600",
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
    dot: "bg-slate-400",
  };
  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full border px-2 py-0.5 text-[10.5px] font-semibold tracking-tight whitespace-nowrap ${s.cls}`}
    >
      <span className={`h-1.5 w-1.5 rounded-full ${s.dot}`} />
      {s.label}
    </span>
  );
}

export function LangBadge({ lang }: { lang: string }) {
  return (
    <span className="inline-flex items-center rounded-md border border-[#0B1F1B]/10 bg-[#FAFAF7] px-1.5 py-0.5 text-[10.5px] font-medium text-[#0B1F1B]/75">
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

export function formatRelativeTime(iso?: string | null): string {
  if (!iso) return "";
  const ms = Date.now() - new Date(iso).getTime();
  const min = Math.floor(ms / 60000);
  if (min < 1) return "just now";
  if (min < 60) return `${min}m ago`;
  const hr = Math.floor(min / 60);
  if (hr < 24) return `${hr}h ago`;
  return `${Math.floor(hr / 24)}d ago`;
}
