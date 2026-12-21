"use client";

import { useEffect, useState } from "react";
import { AnimatePresence, motion } from "framer-motion";
import { MessageCircle, X, Sparkles, ArrowRight } from "lucide-react";
import { createDemoNdr } from "@/lib/api";

const REASONS = [
  { value: "CUSTOMER_NOT_REACHABLE", label: "Customer Not Reachable" },
  { value: "ADDRESS_ISSUE", label: "Address Issue (test pincode validation)" },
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
  onCreated: (conversationId: string, openInChat?: boolean) => void;
}) {
  const [reason, setReason] = useState("ADDRESS_ISSUE");
  const [language, setLanguage] = useState("hinglish");
  const [brand, setBrand] = useState("Snitch");
  const [customerName, setCustomerName] = useState("Aarav Sharma");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!open) return;
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") onClose();
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [open, onClose]);

  async function submit(openInChat: boolean) {
    setLoading(true);
    setError(null);
    try {
      const res = await createDemoNdr({
        reason_code: reason,
        language,
        brand,
        customer_name: customerName,
      });
      onCreated(res.conversation_id, openInChat);
      onClose();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to create NDR");
    } finally {
      setLoading(false);
    }
  }

  return (
    <AnimatePresence>
      {open && (
        <motion.div
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          exit={{ opacity: 0 }}
          transition={{ duration: 0.16 }}
          onClick={onClose}
          className="fixed inset-0 z-50 flex items-center justify-center bg-[#0B1F1B]/45 p-4 backdrop-blur-[2px]"
        >
          <motion.div
            initial={{ opacity: 0, scale: 0.96, y: 12 }}
            animate={{ opacity: 1, scale: 1, y: 0 }}
            exit={{ opacity: 0, scale: 0.96, y: 8 }}
            transition={{ duration: 0.22, ease: [0.16, 1, 0.3, 1] }}
            onClick={(e) => e.stopPropagation()}
            className="w-full max-w-md overflow-hidden rounded-2xl border border-[#0B1F1B]/12 bg-white shadow-2xl"
          >
            <div className="flex items-center justify-between border-b border-[#0B1F1B]/8 bg-[#FAFAF7] px-5 py-4">
              <div className="flex items-center gap-2.5">
                <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-[#0B1F1B] text-emerald-400">
                  <Sparkles className="h-4 w-4" />
                </div>
                <div>
                  <h2 className="font-display text-sm font-bold text-[#0B1F1B]">
                    Simulate Failed Delivery (NDR)
                  </h2>
                  <p className="text-[11px] text-[#0B1F1B]/55">
                    Creates a live shipment and triggers the opening message
                  </p>
                </div>
              </div>
              <button
                onClick={onClose}
                aria-label="Close modal"
                className="rounded-lg p-1.5 text-[#0B1F1B]/45 hover:bg-[#0B1F1B]/5 hover:text-[#0B1F1B]"
              >
                <X className="h-4 w-4" />
              </button>
            </div>

            <div className="space-y-4 p-5">
              <div>
                <label className="mb-1.5 block text-xs font-semibold text-[#0B1F1B]">
                  Failure Reason
                </label>
                <select
                  value={reason}
                  onChange={(e) => setReason(e.target.value)}
                  className="w-full rounded-xl border border-[#0B1F1B]/15 bg-white px-3 py-2.5 text-sm text-[#0B1F1B] focus:border-emerald-600"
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
                  <label className="mb-1.5 block text-xs font-semibold text-[#0B1F1B]">
                    Customer Language
                  </label>
                  <select
                    value={language}
                    onChange={(e) => setLanguage(e.target.value)}
                    className="w-full rounded-xl border border-[#0B1F1B]/15 bg-white px-3 py-2.5 text-sm text-[#0B1F1B] focus:border-emerald-600"
                  >
                    {LANGS.map((l) => (
                      <option key={l.value} value={l.value}>
                        {l.label}
                      </option>
                    ))}
                  </select>
                </div>
                <div>
                  <label className="mb-1.5 block text-xs font-semibold text-[#0B1F1B]">
                    Brand
                  </label>
                  <select
                    value={brand}
                    onChange={(e) => setBrand(e.target.value)}
                    className="w-full rounded-xl border border-[#0B1F1B]/15 bg-white px-3 py-2.5 text-sm text-[#0B1F1B] focus:border-emerald-600"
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
                <label className="mb-1.5 block text-xs font-semibold text-[#0B1F1B]">
                  Customer Name
                  <span className="ml-1.5 font-normal text-[#0B1F1B]/45">
                    (tokenized before LLM &amp; logs)
                  </span>
                </label>
                <input
                  value={customerName}
                  onChange={(e) => setCustomerName(e.target.value)}
                  className="w-full rounded-xl border border-[#0B1F1B]/15 bg-white px-3 py-2.5 text-sm text-[#0B1F1B] focus:border-emerald-600"
                />
              </div>

              {error && (
                <div className="rounded-xl border border-rose-200 bg-rose-50 px-3 py-2 text-xs text-rose-700">
                  {error}
                </div>
              )}

              <div className="flex flex-wrap items-center justify-end gap-2 pt-2 border-t border-[#0B1F1B]/8">
                <button
                  type="button"
                  disabled={loading}
                  onClick={() => submit(true)}
                  className="inline-flex items-center gap-1.5 rounded-xl border border-[#0B1F1B]/15 bg-white px-3.5 py-2.5 text-xs font-semibold text-[#0B1F1B] hover:border-emerald-600 hover:bg-emerald-50 disabled:opacity-60"
                >
                  <MessageCircle className="h-3.5 w-3.5 text-emerald-700" />
                  Open as Customer
                </button>
                <button
                  type="button"
                  disabled={loading}
                  onClick={() => submit(false)}
                  className="inline-flex items-center gap-1.5 rounded-xl bg-[#0B1F1B] px-4 py-2.5 text-xs font-semibold text-white hover:bg-emerald-800 disabled:opacity-60"
                >
                  {loading ? "Launching…" : "Launch in Console"}
                  <ArrowRight className="h-3.5 w-3.5" />
                </button>
              </div>
            </div>
          </motion.div>
        </motion.div>
      )}
    </AnimatePresence>
  );
}
