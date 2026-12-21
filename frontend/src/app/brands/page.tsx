"use client";

import { useEffect, useState } from "react";
import { Check, SlidersHorizontal } from "lucide-react";
import { fetchBrands, updateBrand } from "@/lib/api";
import type { BrandConfigOut } from "@/lib/types";

const ALL_ACTIONS = ["reattempt", "address_update", "prepaid", "rto"];
const ALL_LANGS = ["en", "hinglish", "hi", "ta"];

export default function BrandConfigPage() {
  const [brands, setBrands] = useState<BrandConfigOut[]>([]);
  const [savedId, setSavedId] = useState<string | null>(null);

  useEffect(() => {
    fetchBrands().then(setBrands).catch(() => {});
  }, []);

  async function save(b: BrandConfigOut, patch: Partial<BrandConfigOut>) {
    const updated = await updateBrand(b.id, patch);
    setBrands((prev) => prev.map((x) => (x.id === b.id ? updated : x)));
    setSavedId(b.id);
    setTimeout(() => setSavedId(null), 2000);
  }

  function toggleItem(list: string[], item: string): string[] {
    return list.includes(item)
      ? list.filter((x) => x !== item)
      : [...list, item];
  }

  return (
    <div className="mx-auto w-full max-w-5xl px-4 py-8">
      <div className="flex items-center gap-2">
        <SlidersHorizontal className="h-5 w-5 text-emerald-600" />
        <h1 className="text-xl font-semibold text-slate-900">
          Per-Brand Agent Configuration
        </h1>
      </div>
      <p className="mt-1 text-xs text-slate-500">
        Customize tone, allowed rescue actions, and enabled languages per D2C brand. Max reminder count is hard-capped at 1 to prevent spam.
      </p>

      <div className="mt-6 grid grid-cols-1 gap-4 md:grid-cols-2">
        {brands.map((b) => (
          <div
            key={b.id}
            className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm"
          >
            <div className="flex items-center justify-between">
              <h2 className="text-sm font-semibold text-slate-900">{b.name}</h2>
              {savedId === b.id && (
                <span className="inline-flex items-center gap-1 rounded-full bg-emerald-50 px-2 py-0.5 text-[10px] font-semibold text-emerald-700">
                  <Check className="h-3 w-3" /> Saved
                </span>
              )}
            </div>

            <div className="mt-3">
              <label className="text-[10px] font-semibold uppercase tracking-wide text-slate-500">
                Tone
              </label>
              <div className="mt-1 flex gap-1.5">
                {(["warm", "concise", "formal"] as const).map((tone) => (
                  <button
                    key={tone}
                    onClick={() => save(b, { tone })}
                    className={`rounded-md border px-2.5 py-1 text-xs capitalize ${
                      b.tone === tone
                        ? "border-emerald-500 bg-emerald-50 font-semibold text-emerald-700"
                        : "border-slate-200 text-slate-600 hover:bg-slate-50"
                    }`}
                  >
                    {tone}
                  </button>
                ))}
              </div>
            </div>

            <div className="mt-3">
              <label className="text-[10px] font-semibold uppercase tracking-wide text-slate-500">
                Allowed Actions
              </label>
              <div className="mt-1 flex flex-wrap gap-1.5">
                {ALL_ACTIONS.map((act) => {
                  const on = b.allowed_actions.includes(act);
                  return (
                    <button
                      key={act}
                      onClick={() =>
                        save(b, {
                          allowed_actions: toggleItem(b.allowed_actions, act),
                        })
                      }
                      className={`rounded-full border px-2.5 py-0.5 text-[11px] ${
                        on
                          ? "border-slate-800 bg-slate-900 text-white"
                          : "border-slate-200 bg-slate-50 text-slate-400"
                      }`}
                    >
                      {act}
                    </button>
                  );
                })}
              </div>
            </div>

            <div className="mt-3">
              <label className="text-[10px] font-semibold uppercase tracking-wide text-slate-500">
                Languages
              </label>
              <div className="mt-1 flex flex-wrap gap-1.5">
                {ALL_LANGS.map((lang) => {
                  const on = b.languages.includes(lang);
                  return (
                    <button
                      key={lang}
                      onClick={() =>
                        save(b, { languages: toggleItem(b.languages, lang) })
                      }
                      className={`rounded border px-2 py-0.5 text-[11px] font-medium ${
                        on
                          ? "border-emerald-300 bg-emerald-50 text-emerald-700"
                          : "border-slate-200 text-slate-400"
                      }`}
                    >
                      {lang}
                    </button>
                  );
                })}
              </div>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
