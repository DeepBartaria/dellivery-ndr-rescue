"use client";

import { useState } from "react";
import { X, Sparkles } from "lucide-react";
import { createDemoNdr } from "@/lib/api";

const REASONS = [
  { value: "CUSTOMER_NOT_REACHABLE", label: "Customer Not Reachable" },
  { value: "ADDRESS_ISSUE", label: "Address Issue (test pincode check)" },
  { value: "FUTURE_DELIVERY_REQUESTED", label: "Future Delivery Requested" },
  { value: "CUSTOMER_REFUSED", label: "Customer Refused / Not Ordered" },
  { value: "COD_NOT_READY", label: "COD Not Ready (prepaid switch)" },
];

const LANGS = [
  { value: "en", label: "English" },
  { value: "hinglish", label: "Hinglish (Roman)" },
  { value: "hi", label: "Hindi (हिन्दी script)" },
  { value: "ta", label: "Tamil (தமிழ் script)" },
];

const BRANDS = [
  "Wakefit",
  "Plum",
  "Bewakoof",
  "boAt",
  "Snitch",
  "Mamaearth",
  "Sugar Cosmetics",
  "The Souled Store",
  "Bombay Shaving Co",
  "Lenskart Lite",
];

export function NewDemoNdrModal({
  open,
  onClose,
  onCreated,
}: {
  open: boolean;
  onClose: () => void;
  onCreated: (conversationId: string) => void;
}) {
  const [reason, setReason] = useState("ADDRESS_ISSUE");
  const [language, setLanguage] = useState("hinglish");
  const [brand, setBrand] = useState("Snitch");
  const [customerName, setCustomerName] = useState("Aarav Sharma");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  if (!open) return null;

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setLoading(true);
    setError(null);
    try {
      const res = await createDemoNdr({
        reason_code: reason,
        language,
        brand,
        customer_name: customerName,
      });
      onCreated(res.conversation_id);
      onClose();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to create NDR");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/40 p-4 backdrop-blur-[1px]">
      <div className="w-full max-w-md rounded-xl border border-slate-200 bg-white shadow-xl">
        <div className="flex items-center justify-between border-b border-slate-100 px-5 py-3.5">
          <div className="flex items-center gap-2">
            <Sparkles className="h-4 w-4 text-emerald-600" />
            <h2 className="text-sm font-semibold text-slate-900">
              Simulate New Failed Delivery (NDR)
            </h2>
          </div>
          <button
            onClick={onClose}
            className="rounded-lg p-1 text-slate-400 hover:bg-slate-100 hover:text-slate-600"
          >
            <X className="h-4 w-4" />
          </button>
        </div>
        <form onSubmit={handleSubmit} className="space-y-4 p-5">
          <div>
            <label className="mb-1 block text-xs font-medium text-slate-700">
              Failure Reason
            </label>
            <select
              value={reason}
              onChange={(e) => setReason(e.target.value)}
              className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm focus:border-emerald-500 focus:outline-none focus:ring-2 focus:ring-emerald-100"
            >
              {REASONS.map((r) => (
                <option key={r.value} value={r.value}>
                  {r.label}
                </option>
              ))}
            </select>
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="mb-1 block text-xs font-medium text-slate-700">
                Customer Language
              </label>
              <select
                value={language}
                onChange={(e) => setLanguage(e.target.value)}
                className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm focus:border-emerald-500 focus:outline-none focus:ring-2 focus:ring-emerald-100"
              >
                {LANGS.map((l) => (
                  <option key={l.value} value={l.value}>
                    {l.label}
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label className="mb-1 block text-xs font-medium text-slate-700">
                Brand
              </label>
              <select
                value={brand}
                onChange={(e) => setBrand(e.target.value)}
                className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm focus:border-emerald-500 focus:outline-none focus:ring-2 focus:ring-emerald-100"
              >
                {BRANDS.map((b) => (
                  <option key={b} value={b}>
                    {b}
                  </option>
                ))}
              </select>
            </div>
          </div>
          <div>
            <label className="mb-1 block text-xs font-medium text-slate-700">
              Customer Name (masked before LLM &amp; logs)
            </label>
            <input
              value={customerName}
              onChange={(e) => setCustomerName(e.target.value)}
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-emerald-500 focus:outline-none focus:ring-2 focus:ring-emerald-100"
            />
          </div>
          {error && (
            <div className="rounded-lg bg-rose-50 px-3 py-2 text-xs text-rose-700">
              {error}
            </div>
          )}
          <div className="flex justify-end gap-2 pt-2">
            <button
              type="button"
              onClick={onClose}
              className="rounded-lg border border-slate-200 px-3.5 py-2 text-xs font-medium text-slate-700 hover:bg-slate-50"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={loading}
              className="rounded-lg bg-emerald-600 px-4 py-2 text-xs font-semibold text-white hover:bg-emerald-700 disabled:opacity-60"
            >
              {loading ? "Starting..." : "Launch NDR Chat"}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
