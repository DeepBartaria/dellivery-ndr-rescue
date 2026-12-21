"use client";

import { useState } from "react";
import { Lock, ShieldAlert, Ban, CheckCircle2 } from "lucide-react";

const RAW_TEXT =
  "Hi, I am Kavya Sharma. Call me at +91 98765 43210 or email kavya@example.com about 108, Civil Lines. Deliver tomorrow evening.";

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

            <ul className="mt-6 space-y-3 text-sm text-[#0B1F1B]/85">
              <li className="flex items-start gap-2.5">
                <Lock className="mt-0.5 h-4 w-4 shrink-0 text-emerald-700" />
                <span>
                  <strong className="font-semibold">Reversible token vault:</strong> re-hydrates values strictly when writing to Dellivery&rsquo;s TMS.
                </span>
              </li>
              <li className="flex items-start gap-2.5">
                <ShieldAlert className="mt-0.5 h-4 w-4 shrink-0 text-emerald-700" />
                <span>
                  <strong className="font-semibold">No-promise output guardrail:</strong> blocks unauthorized discounts, refunds, or free delivery across EN/Hinglish/HI/TA.
                </span>
              </li>
              <li className="flex items-start gap-2.5">
                <Ban className="mt-0.5 h-4 w-4 shrink-0 text-emerald-700" />
                <span>
                  <strong className="font-semibold">Instant STOP opt-out:</strong> calls TMS opt-out, confirms once, and suppresses every future message or reminder.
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

              <div className="mt-3 flex items-center justify-between text-[11px]">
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

              <div className="mt-4 grid grid-cols-2 gap-2.5 border-t border-[#0B1F1B]/10 pt-4 text-[11px]">
                <div className="rounded-lg bg-white p-2.5 border border-[#0B1F1B]/8">
                  <div className="font-semibold text-[#0B1F1B]">No-Promise Check</div>
                  <div className="mt-0.5 text-[#0B1F1B]/60">
                    &ldquo;Discount do toh le lunga&rdquo; → declined safely, offers reschedule or RTO
                  </div>
                </div>
                <div className="rounded-lg bg-white p-2.5 border border-[#0B1F1B]/8">
                  <div className="font-semibold text-[#0B1F1B]">Opt-Out Check</div>
                  <div className="mt-0.5 text-[#0B1F1B]/60">
                    &ldquo;STOP&rdquo; / &ldquo;band karo&rdquo; → TMS opt-out + 0 follow-up messages
                  </div>
                </div>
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
