"use client";

import Link from "next/link";
import { motion } from "framer-motion";
import {
  ArrowRight,
  CheckCircle2,
  Database,
  Globe,
  Headphones,
  KeyRound,
  Lock,
  MapPin,
  MessageCircle,
  RefreshCw,
  ShieldCheck,
  Sparkles,
  UserCheck,
  Zap,
} from "lucide-react";
import { OpeningIntro } from "@/components/landing/OpeningIntro";
import { ScrollProgress } from "@/components/landing/ScrollProgress";
import { HeroPhoneDemo } from "@/components/landing/HeroPhoneDemo";
import { TrustedBrandsMarquee } from "@/components/landing/TrustedBrandsMarquee";
import { RoiCalculator } from "@/components/landing/RoiCalculator";
import { PiiSafetyShowcase } from "@/components/landing/PiiSafetyShowcase";

const EASE = [0.16, 1, 0.3, 1] as const;

const TRUST_MARKERS = [
  { icon: Lock, label: "Zero PII sent to LLM logs" },
  { icon: KeyRound, label: "Persistent Idempotency-Key outbox" },
  { icon: RefreshCw, label: "Reconcile-on-timeout TMS writes" },
  { icon: ShieldCheck, label: "No-promise discount guardrail" },
  { icon: Globe, label: "EN · Hinglish · हिन्दी · தமிழ்" },
  { icon: Zap, label: "26 RPM token-bucket rate shield" },
];

const PIPELINE = [
  {
    icon: Database,
    title: "TMS NDR Feed",
    desc: "Paginated polling (50/page) as source of truth, plus best-effort webhook acceleration.",
  },
  {
    icon: RefreshCw,
    title: "Resilient Client",
    desc: "26 RPM per-key rate limiter, Retry-After on 429, exponential backoff with jitter on 5xx.",
  },
  {
    icon: ShieldCheck,
    title: "Safety & PII Vault",
    desc: "STOP opt-out, abuse closure, and reversible masking of phone, name, email & address.",
  },
  {
    icon: Sparkles,
    title: "Multilingual Agent",
    desc: "Handles 5 NDR reasons in 4 scripts, checks pincodes & IST slots, confirms before writing.",
  },
  {
    icon: KeyRound,
    title: "Idempotent Write-Back",
    desc: "Persists Idempotency-Key before POST and reconciles shipment state on dropped responses.",
  },
  {
    icon: UserCheck,
    title: "Gurugram Ops Console",
    desc: "Live queue, timeline audit, one-click human takeover, max 1 reminder & voice escalation.",
  },
];

export default function LandingPage() {
  return (
    <div className="flex flex-col">
      <OpeningIntro />
      <ScrollProgress />

      {/* HERO */}
      <section className="relative overflow-hidden hero-grid border-b border-[#0B1F1B]/8">
        <div className="mx-auto grid max-w-7xl grid-cols-1 items-center gap-12 px-4 py-14 sm:px-6 lg:grid-cols-12 lg:px-8 lg:py-20">
          <div className="lg:col-span-7">
            <motion.h1
              initial={{ opacity: 0, y: 22 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.7, delay: 0.5, ease: EASE }}
              className="font-display text-4xl font-extrabold tracking-[-0.03em] text-[#0B1F1B] leading-[1.04] sm:text-5xl lg:text-[3.85rem] text-balance"
            >
              Save failed COD deliveries before they become returns.
            </motion.h1>

            <motion.p
              initial={{ opacity: 0, y: 18 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.65, delay: 0.62, ease: EASE }}
              className="mt-5 max-w-[58ch] text-base leading-relaxed text-[#0B1F1B]/72 sm:text-lg"
            >
              Dellivery&rsquo;s AI NDR rescue agent reaches customers on WhatsApp in English, Hinglish, Hindi, and Tamil, validates pincodes and IST delivery slots, and writes idempotent outcomes back to your TMS—with zero double-bookings and zero PII leaked to LLMs.
            </motion.p>

            <motion.div
              initial={{ opacity: 0, y: 16 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.6, delay: 0.74, ease: EASE }}
              className="mt-8 flex flex-wrap items-center gap-3"
            >
              <Link
                href="/console"
                className="inline-flex items-center gap-2 rounded-xl bg-[#0B1F1B] px-6 py-3.5 text-sm font-semibold text-white shadow-lg shadow-[#0B1F1B]/15 transition-all hover:bg-emerald-800 hover:-translate-y-0.5"
              >
                Launch Ops Console
                <ArrowRight className="h-4 w-4" />
              </Link>
              <Link
                href="/chat"
                className="inline-flex items-center gap-2 rounded-xl border border-[#0B1F1B]/15 bg-white px-5 py-3.5 text-sm font-semibold text-[#0B1F1B] shadow-sm transition-all hover:border-emerald-600 hover:bg-emerald-50"
              >
                <MessageCircle className="h-4 w-4 text-emerald-700" />
                Try WhatsApp Simulator
              </Link>
            </motion.div>

            {/* Compact Hero Proof Row */}
            <motion.dl
              initial={{ opacity: 0, y: 14 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.6, delay: 0.86, ease: EASE }}
              className="mt-10 grid max-w-xl grid-cols-3 gap-6 border-t border-[#0B1F1B]/10 pt-6"
            >
              <div>
                <dt className="text-xs font-medium text-[#0B1F1B]/55">Eval accuracy</dt>
                <dd className="mt-1 font-display text-2xl font-bold text-[#0B1F1B] tabular-nums">
                  300/300
                </dd>
              </div>
              <div>
                <dt className="text-xs font-medium text-[#0B1F1B]/55">Cost / rescue</dt>
                <dd className="mt-1 font-display text-2xl font-bold text-emerald-700 tabular-nums">
                  ₹0.13
                </dd>
              </div>
              <div>
                <dt className="text-xs font-medium text-[#0B1F1B]/55">Safety violations</dt>
                <dd className="mt-1 font-display text-2xl font-bold text-[#0B1F1B] tabular-nums">
                  0
                </dd>
              </div>
            </motion.dl>
          </div>

          <motion.div
            initial={{ opacity: 0, y: 26, scale: 0.97 }}
            animate={{ opacity: 1, y: 0, scale: 1 }}
            transition={{ duration: 0.8, delay: 0.58, ease: EASE }}
            className="lg:col-span-5"
          >
            <HeroPhoneDemo />
          </motion.div>
        </div>
      </section>

      {/* TRUSTED D2C BRANDS MARQUEE */}
      <TrustedBrandsMarquee />

      {/* DEEP PINE PROOF & TRUST MARKERS BAND */}
      <section className="bg-[#0B1F1B] text-white pine-grid py-16">
        <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
          <div className="grid grid-cols-2 gap-8 md:grid-cols-4 pb-12 border-b border-white/10">
            <BandStat value="18%" label="COD orders failing attempt #1" />
            <BandStat value="₹150–₹200" label="Freight lost per RTO shipment" />
            <BandStat value="31% → <24%" label="4-week pilot RTO reduction goal" />
            <BandStat value="< ₹10" label="Target cost per rescued order" />
          </div>

          <div className="mt-10 grid grid-cols-1 gap-x-8 gap-y-5 sm:grid-cols-2 lg:grid-cols-3">
            {TRUST_MARKERS.map(({ icon: Icon, label }) => (
              <div
                key={label}
                className="flex items-center gap-3 text-sm font-medium text-emerald-50/90"
              >
                <span className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-emerald-500/15 text-emerald-300 ring-1 ring-emerald-400/25">
                  <Icon className="h-4 w-4" />
                </span>
                {label}
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* HOW IT WORKS */}
      <section id="how-it-works" className="py-20 lg:py-24">
        <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
          <div className="max-w-2xl">
            <h2 className="font-display text-3xl font-bold tracking-tight text-[#0B1F1B] sm:text-4xl">
              Engineered for legacy TMS chaos and real Indian customers
            </h2>
            <p className="mt-3 text-base text-[#0B1F1B]/65">
              From flaky 500s and dropped write responses to Hinglish typos and unserviceable pincodes, every stage is deterministic where it matters and conversational where it helps.
            </p>
          </div>

          <div className="mt-12 grid grid-cols-1 gap-x-8 gap-y-10 sm:grid-cols-2 lg:grid-cols-3">
            {PIPELINE.map(({ icon: Icon, title, desc }, i) => (
              <motion.div
                key={title}
                initial={{ opacity: 0, y: 18 }}
                whileInView={{ opacity: 1, y: 0 }}
                viewport={{ once: true, amount: 0.25 }}
                transition={{ duration: 0.45, delay: i * 0.05, ease: EASE }}
                className="border-t border-[#0B1F1B]/12 pt-5"
              >
                <div className="flex items-center gap-2.5 text-[#0B1F1B]">
                  <Icon className="h-5 w-5 text-emerald-700" />
                  <h3 className="font-display text-lg font-bold tracking-tight">
                    {title}
                  </h3>
                </div>
                <p className="mt-2.5 text-sm leading-relaxed text-[#0B1F1B]/68">
                  {desc}
                </p>
              </motion.div>
            ))}
          </div>

          {/* Bonus capabilities strip */}
          <div className="mt-12 flex flex-wrap items-center gap-6 rounded-2xl border border-[#0B1F1B]/10 bg-white px-6 py-4 text-xs font-medium text-[#0B1F1B]/80 shadow-sm">
            <span className="inline-flex items-center gap-1.5">
              <CheckCircle2 className="h-4 w-4 text-emerald-700" />
              Bonus: Hindi Devanagari &amp; Tamil script replies
            </span>
            <span className="inline-flex items-center gap-1.5">
              <MapPin className="h-4 w-4 text-emerald-700" />
              Bonus: Live pincode serviceability check + cache
            </span>
            <span className="inline-flex items-center gap-1.5">
              <Headphones className="h-4 w-4 text-emerald-700" />
              Bonus: Outbound voice escalation adapter for no-reply orders
            </span>
          </div>
        </div>
      </section>

      {/* TRUST & PII SAFETY */}
      <PiiSafetyShowcase />

      {/* ROI CALCULATOR */}
      <RoiCalculator />

      {/* CLOSING CTA */}
      <section className="border-t border-[#0B1F1B]/8 bg-white py-20">
        <div className="mx-auto max-w-5xl px-4 text-center sm:px-6">
          <h2 className="font-display text-3xl font-bold tracking-tight text-[#0B1F1B] sm:text-4xl text-balance">
            See every conversation, every idempotent TMS write, and every rupee saved.
          </h2>
          <p className="mx-auto mt-3 max-w-xl text-base text-[#0B1F1B]/65">
            20 seeded multilingual NDR conversations are live right now. Simulate a failed delivery, test bad pincodes, or trigger human takeover.
          </p>
          <div className="mt-8 flex flex-wrap items-center justify-center gap-3">
            <Link
              href="/console"
              className="inline-flex items-center gap-2 rounded-xl bg-[#0B1F1B] px-6 py-3.5 text-sm font-semibold text-white shadow-lg shadow-[#0B1F1B]/15 transition hover:bg-emerald-800"
            >
              Open Live Ops Console
              <ArrowRight className="h-4 w-4" />
            </Link>
            <Link
              href="/brands"
              className="inline-flex items-center gap-2 rounded-xl border border-[#0B1F1B]/15 bg-[#FAFAF7] px-5 py-3.5 text-sm font-semibold text-[#0B1F1B] hover:border-emerald-600 hover:bg-emerald-50"
            >
              Configure Brands
            </Link>
            <Link
              href="/eval"
              className="inline-flex items-center gap-2 rounded-xl border border-[#0B1F1B]/15 bg-[#FAFAF7] px-5 py-3.5 text-sm font-semibold text-[#0B1F1B] hover:border-emerald-600 hover:bg-emerald-50"
            >
              View 300-Conv Eval
            </Link>
          </div>
        </div>
      </section>

      {/* FOOTER */}
      <footer className="border-t border-[#0B1F1B]/10 bg-[#FAFAF7] py-8">
        <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-4 px-4 text-xs text-[#0B1F1B]/55 sm:px-6 lg:px-8">
          <div>
            <span className="font-display font-bold text-[#0B1F1B]">Dellivery NDR Rescue</span>
            <span className="mx-2">·</span>
            Forward Deployed Engineering Pilot
          </div>
          <div className="flex flex-wrap items-center gap-5">
            <Link href="/console" className="hover:text-[#0B1F1B]">Ops Console</Link>
            <Link href="/chat" className="hover:text-[#0B1F1B]">WhatsApp Simulator</Link>
            <Link href="/brands" className="hover:text-[#0B1F1B]">Brand Config</Link>
            <Link href="/eval" className="hover:text-[#0B1F1B]">Eval &amp; Cost</Link>
          </div>
        </div>
      </footer>
    </div>
  );
}

function BandStat({ value, label }: { value: string; label: string }) {
  return (
    <div>
      <div className="font-display text-3xl font-bold tracking-tight text-emerald-300 tabular-nums sm:text-4xl">
        {value}
      </div>
      <div className="mt-1.5 text-xs text-white/70">{label}</div>
    </div>
  );
}
