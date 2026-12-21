"use client";

import { useEffect, useState } from "react";
import { AnimatePresence, motion } from "framer-motion";
import {
  BadgeCheck,
  CheckCheck,
  CheckCircle2,
  RotateCcw,
  ShieldCheck,
  Sparkles,
} from "lucide-react";

type LangKey = "hinglish" | "en" | "hi" | "ta";

interface DemoMessage {
  from: "agent" | "customer";
  text: string;
  time: string;
  tag?: string;
}

interface LangScenario {
  label: string;
  brand: string;
  awb: string;
  amount: number;
  tmsEvent: string;
  tmsDetail: string;
  messages: DemoMessage[];
}

const SCENARIOS: Record<LangKey, LangScenario> = {
  hinglish: {
    label: "Hinglish",
    brand: "Snitch",
    awb: "DLV653110482",
    amount: 749,
    tmsEvent: "ADDRESS_UPDATED",
    tmsDetail: "Flat 302, SBI ATM, 110016 · Idempotency-Key verified",
    messages: [
      {
        from: "agent",
        text: "Namaste! Address issue ke karan aapka Snitch order (COD ₹749) deliver nahi ho paaya. House/flat number, landmark aur 6-digit pincode bhejein.",
        time: "14:02",
      },
      {
        from: "customer",
        text: "Flat 302, Shanti Apartments, SBI ATM ke paas, pincode 11001",
        time: "14:03",
      },
      {
        from: "agent",
        text: "Pincode '11001' valid 6-digit nahi hai. Kripya sahi pincode bhejein.",
        time: "14:03",
        tag: "PINCODE_REJECTED",
      },
      {
        from: "customer",
        text: "Sorry, 110016 hai",
        time: "14:04",
      },
      {
        from: "agent",
        text: "Address update ho gaya! Order DLV653110482 ab Flat 302, Shanti Apartments, near SBI ATM, 110016 par deliver hoga.",
        time: "14:04",
        tag: "TMS_WRITE_SUCCEEDED",
      },
    ],
  },
  en: {
    label: "English",
    brand: "Wakefit",
    awb: "DLV653110219",
    amount: 1299,
    tmsEvent: "REATTEMPT_SCHEDULED",
    tmsDetail: "Tomorrow, evening slot (4–8 PM IST) · 0 duplicates",
    messages: [
      {
        from: "agent",
        text: "Hi! Our courier couldn't reach you for your Wakefit order (COD ₹1,299). Which day (today to 3 days, no Sundays) & slot works best?",
        time: "14:05",
      },
      {
        from: "customer",
        text: "I was in a meeting. Tomorrow evening works!",
        time: "14:06",
      },
      {
        from: "agent",
        text: "Please confirm: reschedule your delivery for tomorrow, evening (4–8 PM)?",
        time: "14:06",
      },
      {
        from: "customer",
        text: "Yes, correct",
        time: "14:06",
      },
      {
        from: "agent",
        text: "Confirmed! Shipment DLV653110219 is rescheduled for tomorrow, evening (4–8 PM).",
        time: "14:06",
        tag: "TMS_WRITE_SUCCEEDED",
      },
    ],
  },
  hi: {
    label: "हिन्दी",
    brand: "Plum",
    awb: "DLV653110733",
    amount: 549,
    tmsEvent: "PREPAID_LINK_SENT",
    tmsDetail: "payment_mode → PREPAID_PENDING · Link relayed",
    messages: [
      {
        from: "agent",
        text: "नमस्ते! नकद तैयार न होने के कारण आपका Plum ऑर्डर (COD ₹549) डिलीवर नहीं हुआ। क्या आप ऑनलाइन प्रीपेड भुगतान पर स्विच करना चाहेंगे?",
        time: "14:10",
      },
      {
        from: "customer",
        text: "हाँ, क्या मैं ऑनलाइन भुगतान कर सकता हूँ?",
        time: "14:11",
      },
      {
        from: "agent",
        text: "कृपया पुष्टि करें: क्या मैं ₹549 का ऑर्डर ऑनलाइन प्रीपेड में बदल दूँ?",
        time: "14:11",
      },
      {
        from: "customer",
        text: "हाँ, सही है",
        time: "14:11",
      },
      {
        from: "agent",
        text: "पुष्टि हो गई! यहाँ भुगतान करें: https://pay.dellivery.example/DLV653110733",
        time: "14:11",
        tag: "TMS_WRITE_SUCCEEDED",
      },
    ],
  },
  ta: {
    label: "தமிழ்",
    brand: "boAt",
    awb: "DLV653110904",
    amount: 999,
    tmsEvent: "REATTEMPT_SCHEDULED",
    tmsDetail: "Tomorrow, evening slot · Tamil script mirrored",
    messages: [
      {
        from: "agent",
        text: "வணக்கம்! உங்கள் boAt ஆர்டரை (COD ₹999) டெலிவரி செய்ய முடியவில்லை. எந்த நாள் மற்றும் நேரம் (காலை/மதியம்/மாலை) வசதியாக இருக்கும்?",
        time: "14:15",
      },
      {
        from: "customer",
        text: "ஆம் வேண்டும். நாளை மாலை வாருங்கள்.",
        time: "14:16",
      },
      {
        from: "agent",
        text: "தயவுசெய்து உறுதிப்படுத்தவும்: நாளை, மாலை (4–8 மணி) நேரத்திற்கு மாற்றட்டுமா?",
        time: "14:16",
      },
      {
        from: "customer",
        text: "ஆம், சரி",
        time: "14:16",
      },
      {
        from: "agent",
        text: "உறுதி செய்யப்பட்டது! உங்கள் ஆர்டர் DLV653110904 நாளை மாலைக்கு மாற்றப்பட்டுள்ளது.",
        time: "14:16",
        tag: "TMS_WRITE_SUCCEEDED",
      },
    ],
  },
};

const LANG_ORDER: LangKey[] = ["hinglish", "en", "hi", "ta"];
const STAGES = ["Detect", "Mask PII", "Verify", "TMS Write"];

export function HeroPhoneDemo() {
  const [lang, setLang] = useState<LangKey>("hinglish");
  const [runKey, setRunKey] = useState(0);
  const [visibleCount, setVisibleCount] = useState(1);

  const scenario = SCENARIOS[lang];

  useEffect(() => {
    setVisibleCount(1);
    const ids: number[] = [];
    scenario.messages.forEach((_, idx) => {
      if (idx === 0) return;
      ids.push(
        window.setTimeout(() => {
          setVisibleCount(idx + 1);
        }, idx * 780)
      );
    });
    return () => ids.forEach((id) => window.clearTimeout(id));
  }, [lang, runKey, scenario.messages]);

  const isComplete = visibleCount >= scenario.messages.length;
  const activeStage = isComplete
    ? 3
    : visibleCount >= 4
      ? 2
      : visibleCount >= 2
        ? 1
        : 0;

  return (
    <div className="relative mx-auto w-full max-w-[412px]">
      {/* Language switcher tabs + replay */}
      <div className="mb-2.5 flex items-center gap-1.5">
        <div className="flex flex-1 items-center gap-1 rounded-xl border border-[#0B1F1B]/10 bg-white p-1 shadow-sm">
          {LANG_ORDER.map((key) => {
            const active = key === lang;
            return (
              <button
                key={key}
                onClick={() => setLang(key)}
                className={`relative flex-1 rounded-lg px-2 py-1.5 text-xs font-semibold transition-colors ${
                  active ? "text-white" : "text-[#0B1F1B]/65 hover:text-[#0B1F1B]"
                }`}
              >
                {active && (
                  <motion.span
                    layoutId="hero-lang-pill"
                    transition={{ type: "spring", stiffness: 420, damping: 32 }}
                    className="absolute inset-0 rounded-lg bg-[#0B1F1B]"
                  />
                )}
                <span className="relative z-10">{SCENARIOS[key].label}</span>
              </button>
            );
          })}
        </div>
        <button
          onClick={() => setRunKey((k) => k + 1)}
          title="Replay rescue conversation"
          aria-label="Replay demo"
          className="flex h-[38px] w-[38px] shrink-0 items-center justify-center rounded-xl border border-[#0B1F1B]/10 bg-white text-[#0B1F1B]/60 shadow-sm transition hover:border-emerald-500 hover:text-emerald-700"
        >
          <RotateCcw className="h-3.5 w-3.5" />
        </button>
      </div>

      {/* Pipeline micro-stepper */}
      <div className="mb-3 grid grid-cols-4 gap-1.5 px-0.5">
        {STAGES.map((stage, i) => {
          const done = i < activeStage || isComplete;
          const current = i === activeStage && !isComplete;
          return (
            <div key={stage} className="space-y-1">
              <div className="h-1 w-full overflow-hidden rounded-full bg-[#0B1F1B]/10">
                <motion.div
                  initial={false}
                  animate={{ width: done ? "100%" : current ? "55%" : "0%" }}
                  transition={{ duration: 0.35 }}
                  className={`h-full rounded-full ${
                    done ? "bg-emerald-600" : "bg-amber-500"
                  }`}
                />
              </div>
              <div
                className={`text-center text-[10px] font-medium transition-colors ${
                  done
                    ? "text-emerald-800"
                    : current
                      ? "text-amber-700"
                      : "text-[#0B1F1B]/35"
                }`}
              >
                {stage}
              </div>
            </div>
          );
        })}
      </div>

      {/* Handset Frame */}
      <div className="overflow-hidden rounded-[26px] border border-[#0B1F1B]/15 bg-white shadow-[0_28px_64px_-22px_rgba(11,31,27,0.32)]">
        {/* WhatsApp-style header */}
        <div className="flex items-center justify-between bg-[#075E54] px-4 py-3 text-white">
          <div className="flex items-center gap-2.5">
            <div className="flex h-9 w-9 items-center justify-center rounded-full bg-[#128C7E] font-display text-sm font-bold ring-1 ring-white/15">
              D
            </div>
            <div>
              <div className="flex items-center gap-1 text-[13px] font-semibold leading-tight">
                Dellivery Support
                <BadgeCheck className="h-3.5 w-3.5 text-[#25D366]" />
              </div>
              <div className="font-mono text-[10px] text-emerald-100/85">
                {scenario.brand} · {scenario.awb}
              </div>
            </div>
          </div>
          <span className="rounded-full bg-white/15 px-2.5 py-0.5 text-[10.5px] font-semibold tabular-nums">
            ₹{scenario.amount}
          </span>
        </div>

        {/* Messages canvas */}
        <div className="wa-wallpaper flex h-[360px] flex-col gap-2 overflow-y-auto p-3.5 scrollbar-thin">
          <div className="mx-auto mb-0.5 flex items-center gap-1 rounded-md bg-[#FFF8DC] px-2.5 py-1 text-[10px] font-medium text-[#7A5D12] border border-[#F0E2A8]">
            <ShieldCheck className="h-3 w-3 shrink-0" />
            PII masked · No discounts promised
          </div>

          <AnimatePresence initial={false}>
            {scenario.messages.slice(0, visibleCount).map((m, idx) => {
              const isCust = m.from === "customer";
              return (
                <motion.div
                  key={`${lang}-${runKey}-${idx}`}
                  initial={{ opacity: 0, y: 10, scale: 0.97 }}
                  animate={{ opacity: 1, y: 0, scale: 1 }}
                  transition={{ duration: 0.28, ease: [0.16, 1, 0.3, 1] }}
                  className={`flex ${isCust ? "justify-end" : "justify-start"}`}
                >
                  <div
                    className={`max-w-[85%] rounded-xl px-3 py-2 text-[11.5px] leading-relaxed shadow-sm ${
                      isCust
                        ? "rounded-tr-sm bg-[#D9FDD3] text-[#0B1F1B]"
                        : "rounded-tl-sm bg-white text-[#0B1F1B]"
                    }`}
                  >
                    <p className="break-words">{m.text}</p>
                    <div className="mt-1 flex items-center justify-between gap-2">
                      {m.tag ? (
                        <span
                          className={`rounded px-1.5 py-0.5 font-mono text-[9px] font-semibold ${
                            m.tag === "PINCODE_REJECTED"
                              ? "bg-amber-100 text-amber-800"
                              : "bg-emerald-100 text-emerald-800"
                          }`}
                        >
                          {m.tag}
                        </span>
                      ) : (
                        <span />
                      )}
                      <span className="inline-flex items-center gap-0.5 text-[9.5px] text-slate-400">
                        {m.time}
                        {isCust && <CheckCheck className="h-3 w-3 text-sky-500" />}
                      </span>
                    </div>
                  </div>
                </motion.div>
              );
            })}
          </AnimatePresence>

          {!isComplete && (
            <motion.div
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              className="flex justify-start"
            >
              <div className="inline-flex items-center gap-1 rounded-xl bg-white px-3 py-2 shadow-sm">
                <span className="h-1.5 w-1.5 animate-bounce rounded-full bg-emerald-600/60 [animation-delay:-0.2s]" />
                <span className="h-1.5 w-1.5 animate-bounce rounded-full bg-emerald-600/60 [animation-delay:-0.1s]" />
                <span className="h-1.5 w-1.5 animate-bounce rounded-full bg-emerald-600/60" />
              </div>
            </motion.div>
          )}
        </div>
      </div>

      {/* TMS Write-Back confirmation pill */}
      <AnimatePresence mode="wait">
        <motion.div
          key={`${lang}-${runKey}-${isComplete ? "done" : "wait"}`}
          initial={{ opacity: 0, y: 8 }}
          animate={{ opacity: 1, y: 0 }}
          exit={{ opacity: 0, y: -6 }}
          transition={{ duration: 0.25 }}
          className={`mt-3 flex items-center gap-2.5 rounded-xl border px-3.5 py-2.5 shadow-sm ${
            isComplete
              ? "border-emerald-300 bg-emerald-50 text-emerald-950"
              : "border-[#0B1F1B]/10 bg-white text-[#0B1F1B]/75"
          }`}
        >
          {isComplete ? (
            <CheckCircle2 className="h-4.5 w-4.5 shrink-0 text-emerald-600" />
          ) : (
            <Sparkles className="h-4 w-4 shrink-0 text-amber-600" />
          )}
          <div className="min-w-0">
            <div className="font-mono text-[10.5px] font-semibold">
              {isComplete ? `TMS · ${scenario.tmsEvent}` : "Orchestrating turn…"}
            </div>
            <div className="truncate text-[11px] opacity-80">
              {isComplete
                ? scenario.tmsDetail
                : "Running PII masker, pincode check & guardrails"}
            </div>
          </div>
        </motion.div>
      </AnimatePresence>
    </div>
  );
}
