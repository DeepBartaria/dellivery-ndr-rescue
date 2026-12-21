"use client";

import { useState } from "react";
import { ArrowRight, Ban, CheckCircle2, Lock, ShieldAlert } from "lucide-react";

const RAW_TEXT =
  "Hi, I am Kavya Sharma. Call me at +91 98765 43210 or email kavya@example.com about 108, Civil Lines. Deliver tomorrow evening.";

const ENTITY_MAP = [
  { raw: "Kavya Sharma", token: "<NAME_1>" },
  { raw: "+91 98765 43210", token: "<PHONE_1>" },
  { raw: "kavya@example.com", token: "<EMAIL_1>" },
  { raw: "108, Civil Lines", token: "<ADDR_1>" },
];

export function PiiSafetyShowcase() {
  const [masked, setMasked] = useState(true);

  return (
    <section id="trust" className="border-t border-[#0B1F1B]/8 bg-white py-20 lg:py-24">
      <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
        <div className="grid grid-cols-1 gap-12 lg:grid-cols-12 items-center">
          <div className="lg:col-span-6">
            <h2 className="font-display text-3xl font-bold tracking-tight text-[#0B1F1B] sm:text-4xl">
              Zero customer PII ever reaches a third-party AI log
            </h2>
            <p className="mt-3 text-base text-[#0B1F1B]/65">
              Every incoming message passes through a deterministic reversible vault before LLM inference, and an automatic redaction filter strips phone numbers, emails, and API keys from application logs.
            </p>

            <ul className="mt-6 space-y-3.5 text-sm text-[#0B1F1B]/85">
              <li className="flex items-start gap-3">
                <span className="mt-0.5 flex h-7 w-7 shrink-0 items-center justify-center rounded-lg bg-emerald-50 text-emerald-700 ring-1 ring-emerald-200/80">
                  <Lock className="h-3.5 w-3.5" />
                </span>
                <span>
                  <strong className="font-semibold text-[#0B1F1B]">Reversible token vault:</strong> re-hydrates values strictly when writing to Dellivery&rsquo;s TMS.
                </span>
              </li>
              <li className="flex items-start gap-3">
                <span className="mt-0.5 flex h-7 w-7 shrink-0 items-center justify-center rounded-lg bg-emerald-50 text-emerald-700 ring-1 ring-emerald-200/80">
                  <ShieldAlert className="h-3.5 w-3.5" />
                </span>
                <span>
                  <strong className="font-semibold text-[#0B1F1B]">No-promise output guardrail:</strong> blocks unauthorized discounts, refunds, or free delivery across EN/Hinglish/HI/TA.
                </span>
              </li>
              <li className="flex items-start gap-3">
                <span className="mt-0.5 flex h-7 w-7 shrink-0 items-center justify-center rounded-lg bg-emerald-50 text-emerald-700 ring-1 ring-emerald-200/80">
                  <Ban className="h-3.5 w-3.5" />
                </span>
                <span>
                  <strong className="font-semibold text-[#0B1F1B]">Instant STOP opt-out:</strong> calls TMS opt-out, confirms once, and suppresses every future message or reminder.
                </span>
              </li>
            </ul>
          </div>

          <div className="lg:col-span-6">
            <div className="rounded-2xl border border-[#0B1F1B]/12 bg-[#FAFAF7] p-5 shadow-sm">
              <div className="flex flex-wrap items-center justify-between gap-2 pb-4 border-b border-[#0B1F1B]/10">
                <span className="font-mono text-xs font-semibold text-[#0B1F1B]">
                  {masked ? "Payload sent to openrouter/free" : "Original customer message"}
                </span>
                <div className="inline-flex rounded-lg border border-[#0B1F1B]/12 bg-white p-0.5 text-xs">
                  <button
                    onClick={() => setMasked(false)}
                    className={`rounded-md px-2.5 py-1 font-medium transition ${
                      !masked ? "bg-rose-600 text-white" : "text-[#0B1F1B]/65 hover:text-[#0B1F1B]"
                    }`}
                  >
                    Raw
                  </button>
                  <button
                    onClick={() => setMasked(true)}
                    className={`rounded-md px-2.5 py-1 font-medium transition ${
                      masked ? "bg-[#0B1F1B] text-white" : "text-[#0B1F1B]/65 hover:text-[#0B1F1B]"
                    }`}
                  >
                    LLM-Masked
                  </button>
                </div>
              </div>

              <div className="mt-4 rounded-xl bg-[#0B1F1B] p-4 font-mono text-xs leading-relaxed text-emerald-100">
                {masked ? (
                  <>
                    <span className="text-white/50">&ldquo;</span>
                    Hi, I am <Token>&lt;NAME_1&gt;</Token>. Call me at{" "}
                    <Token>&lt;PHONE_1&gt;</Token> or email{" "}
                    <Token>&lt;EMAIL_1&gt;</Token> about <Token>&lt;ADDR_1&gt;</Token>. Deliver tomorrow evening.
                    <span className="text-white/50">&rdquo;</span>
                  </>
                ) : (
                  <span className="text-rose-200">&ldquo;{RAW_TEXT}&rdquo;</span>
                )}
              </div>

              {/* Vault mapping preview */}
              <div className="mt-3 grid grid-cols-1 gap-1.5 sm:grid-cols-2">
                {ENTITY_MAP.map((item) => (
                  <div
                    key={item.token}
                    className="flex items-center justify-between gap-2 rounded-lg border border-[#0B1F1B]/8 bg-white px-2.5 py-1.5 font-mono text-[10.5px]"
                  >
                    <span className={`truncate ${masked ? "text-[#0B1F1B]/40 line-through" : "text-rose-700"}`}>
                      {item.raw}
                    </span>
                    <ArrowRight className="h-3 w-3 shrink-0 text-[#0B1F1B]/30" />
                    <span className="font-semibold text-emerald-800">{item.token}</span>
                  </div>
                ))}
              </div>

              <div className="mt-3 flex items-center justify-between text-[11px] pt-2.5 border-t border-[#0B1F1B]/8">
                <span className="inline-flex items-center gap-1.5 font-medium text-emerald-800">
                  <CheckCircle2 className="h-3.5 w-3.5" />
                  {masked
                    ? "4 PII entities tokenized · 0 leaked"
                    : "Blocked — never transmitted raw to LLM"}
                </span>
                <span className="font-mono text-[#0B1F1B]/45">
                  app/safety/pii.py
                </span>
              </div>
            </div>
          </div>
        </div>
      </div>
    </section>
  );
}

function Token({ children }: { children: React.ReactNode }) {
  return (
    <span className="rounded bg-emerald-500/25 px-1 py-0.5 font-semibold text-emerald-300 ring-1 ring-emerald-400/30">
      {children}
    </span>
  );
}
