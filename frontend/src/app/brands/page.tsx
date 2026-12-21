"use client";

import { useEffect, useMemo, useState } from "react";
import { Check, Search, ShieldCheck, SlidersHorizontal } from "lucide-react";
import { fetchBrands, updateBrand } from "@/lib/api";
import type { BrandConfigOut } from "@/lib/types";

const ALL_ACTIONS = [
  { id: "reattempt", label: "Re-attempt" },
  { id: "address_update", label: "Address Update" },
  { id: "prepaid", label: "Prepaid Switch" },
  { id: "rto", label: "Confirm RTO" },
];
const ALL_LANGS = [
  { id: "en", label: "EN" },
  { id: "hinglish", label: "Hinglish" },
  { id: "hi", label: "हिन्दी" },
  { id: "ta", label: "தமிழ்" },
];

function previewOpening(brand: string, tone: string): string {
  if (tone === "formal") {
    return `Dear Customer, our courier couldn't reach you for your ${brand} order. Please share a preferred day & slot.`;
  }
  if (tone === "concise") {
    return `Hi! Missed your ${brand} delivery? Want to pick a new slot (morning/afternoon/evening)?`;
  }
  return `Hi! Our courier couldn't reach you for your ${brand} order. Would you like to schedule a re-attempt?`;
}

export default function BrandConfigPage() {
  const [brands, setBrands] = useState<BrandConfigOut[]>([]);
  const [search, setSearch] = useState("");
  const [savedId, setSavedId] = useState<string | null>(null);

  useEffect(() => {
    fetchBrands().then(setBrands).catch(() => {});
  }, []);

  const filtered = useMemo(() => {
    if (!search.trim()) return brands;
    const q = search.toLowerCase();
    return brands.filter((b) => b.name.toLowerCase().includes(q));
  }, [brands, search]);

  async function save(b: BrandConfigOut, patch: Partial<BrandConfigOut>) {
    const updated = await updateBrand(b.id, patch);
    setBrands((prev) => prev.map((x) => (x.id === b.id ? updated : x)));
    setSavedId(b.id);
    setTimeout(() => setSavedId(null), 1800);
  }

  function toggleItem(list: string[], item: string): string[] {
    return list.includes(item) ? list.filter((x) => x !== item) : [...list, item];
  }

  return (
    <div className="mx-auto w-full max-w-6xl px-4 py-8 sm:px-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <div className="flex items-center gap-2">
            <SlidersHorizontal className="h-5 w-5 text-emerald-700" />
            <h1 className="font-display text-2xl font-bold tracking-tight text-[#0B1F1B]">
              Brand Agent Configuration
            </h1>
          </div>
          <p className="mt-1 text-xs text-[#0B1F1B]/60">
            Configure tone, allowed rescue actions, and enabled scripts per D2C brand. Changes apply live to the next agent turn.
          </p>
        </div>

        <div className="inline-flex items-center gap-1.5 rounded-full border border-emerald-200 bg-emerald-50 px-3 py-1.5 text-[11px] font-semibold text-emerald-800">
          <ShieldCheck className="h-3.5 w-3.5" />
          Anti-spam cap locked: max 1 reminder
        </div>
      </div>

      {/* Search bar */}
      <div className="relative mt-6 max-w-sm">
        <Search className="absolute left-3 top-2.5 h-3.5 w-3.5 text-[#0B1F1B]/40" />
        <input
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          placeholder="Search brands…"
          className="w-full rounded-xl border border-[#0B1F1B]/12 bg-white py-2 pl-9 pr-3 text-xs focus:border-emerald-600"
        />
      </div>

      <div className="mt-5 grid grid-cols-1 gap-4 md:grid-cols-2">
        {filtered.map((b) => (
          <div
            key={b.id}
            className="rounded-2xl border border-[#0B1F1B]/10 bg-white p-5 shadow-sm transition hover:border-[#0B1F1B]/20"
          >
            <div className="flex items-center justify-between gap-2 pb-3 border-b border-[#0B1F1B]/8">
              <div>
                <h2 className="font-display text-base font-bold text-[#0B1F1B]">
                  {b.name}
                </h2>
                <p className="text-[11px] text-[#0B1F1B]/50">
                  {b.allowed_actions.length}/4 actions · {b.languages.length}/4 languages
                </p>
              </div>
              {savedId === b.id && (
                <span className="inline-flex items-center gap-1 rounded-full bg-emerald-50 px-2.5 py-1 text-[10.5px] font-semibold text-emerald-800 ring-1 ring-emerald-200">
                  <Check className="h-3 w-3" /> Saved
                </span>
              )}
            </div>

            <div className="mt-4 space-y-3.5">
              <div>
                <label className="text-[11px] font-semibold text-[#0B1F1B]/70">
                  Conversation Tone
                </label>
                <div className="mt-1.5 flex gap-1.5">
                  {(["warm", "concise", "formal"] as const).map((tone) => (
                    <button
                      key={tone}
                      onClick={() => save(b, { tone })}
                      className={`flex-1 rounded-lg border py-1.5 text-xs font-semibold capitalize transition ${
                        b.tone === tone
                          ? "border-[#0B1F1B] bg-[#0B1F1B] text-white"
                          : "border-[#0B1F1B]/12 text-[#0B1F1B]/65 hover:bg-[#FAFAF7]"
                      }`}
                    >
                      {tone}
                    </button>
                  ))}
                </div>
              </div>

              {/* Live preview bubble */}
              <div className="rounded-xl bg-[#ECE5DD] px-3 py-2">
                <div className="rounded-lg bg-white px-2.5 py-1.5 text-[11px] leading-relaxed text-[#0B1F1B] shadow-sm">
                  {previewOpening(b.name, b.tone)}
                </div>
              </div>

              <div>
                <label className="text-[11px] font-semibold text-[#0B1F1B]/70">
                  Allowed Rescue Actions
                </label>
                <div className="mt-1.5 flex flex-wrap gap-1.5">
                  {ALL_ACTIONS.map((act) => {
                    const on = b.allowed_actions.includes(act.id);
                    return (
                      <button
                        key={act.id}
                        onClick={() =>
                          save(b, {
                            allowed_actions: toggleItem(b.allowed_actions, act.id),
                          })
                        }
                        className={`rounded-full border px-2.5 py-1 text-[11px] font-medium transition ${
                          on
                            ? "border-emerald-300 bg-emerald-50 text-emerald-800"
                            : "border-[#0B1F1B]/10 bg-[#FAFAF7] text-[#0B1F1B]/40 line-through"
                        }`}
                      >
                        {act.label}
                      </button>
                    );
                  })}
                </div>
              </div>

              <div>
                <label className="text-[11px] font-semibold text-[#0B1F1B]/70">
                  Enabled Languages
                </label>
                <div className="mt-1.5 flex flex-wrap gap-1.5">
                  {ALL_LANGS.map((lang) => {
                    const on = b.languages.includes(lang.id);
                    return (
                      <button
                        key={lang.id}
                        onClick={() =>
                          save(b, { languages: toggleItem(b.languages, lang.id) })
                        }
                        className={`rounded-lg border px-2.5 py-1 text-[11px] font-semibold transition ${
                          on
                            ? "border-[#0B1F1B]/20 bg-white text-[#0B1F1B] shadow-sm"
                            : "border-[#0B1F1B]/8 bg-[#FAFAF7] text-[#0B1F1B]/35"
                        }`}
                      >
                        {lang.label}
                      </button>
                    );
                  })}
                </div>
              </div>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
