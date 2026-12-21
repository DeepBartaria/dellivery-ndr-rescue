"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import {
  Activity,
  ArrowRight,
  BarChart3,
  MessageCircle,
  PackageCheck,
  SlidersHorizontal,
} from "lucide-react";

const APP_NAV_ITEMS = [
  { href: "/console", label: "Ops Console", icon: Activity },
  { href: "/chat", label: "WhatsApp Simulator", icon: MessageCircle },
  { href: "/brands", label: "Brand Config", icon: SlidersHorizontal },
  { href: "/eval", label: "Eval & Cost", icon: BarChart3 },
];

const LANDING_LINKS = [
  { href: "#how-it-works", label: "How it works" },
  { href: "#trust", label: "Trust & Safety" },
  { href: "#roi", label: "ROI Calculator" },
  { href: "/eval", label: "Eval Report" },
];

export function TopNav() {
  const pathname = usePathname();
  const isLanding = pathname === "/";

  if (isLanding) {
    return (
      <header className="sticky top-0 z-40 border-b border-[#0B1F1B]/8 bg-[#FAFAF7]/90 backdrop-blur-md">
        <div className="mx-auto flex h-16 max-w-7xl items-center justify-between px-4 sm:px-6 lg:px-8">
          <Link href="/" className="flex items-center gap-2.5 group">
            <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-[#0B1F1B] text-emerald-400 shadow-sm transition-transform duration-300 group-hover:scale-105">
              <PackageCheck className="h-5 w-5" />
            </div>
            <div className="leading-none">
              <span className="font-display text-base font-bold tracking-tight text-[#0B1F1B]">
                Dellivery
              </span>
              <span className="ml-1.5 font-display text-base font-semibold text-emerald-700">
                NDR Rescue
              </span>
            </div>
          </Link>

          <nav className="hidden md:flex items-center gap-7">
            {LANDING_LINKS.map((item) =>
              item.href.startsWith("#") ? (
                <a
                  key={item.href}
                  href={item.href}
                  className="text-sm font-medium text-[#0B1F1B]/70 transition-colors hover:text-[#0B1F1B]"
                >
                  {item.label}
                </a>
              ) : (
                <Link
                  key={item.href}
                  href={item.href}
                  className="text-sm font-medium text-[#0B1F1B]/70 transition-colors hover:text-[#0B1F1B]"
                >
                  {item.label}
                </Link>
              )
            )}
          </nav>

          <div className="flex items-center gap-2.5">
            <Link
              href="/chat"
              className="hidden sm:inline-flex items-center gap-1.5 rounded-lg px-3.5 py-2 text-sm font-medium text-[#0B1F1B] hover:bg-[#0B1F1B]/5 transition-colors"
            >
              <MessageCircle className="h-4 w-4 text-emerald-700" />
              Try Chat
            </Link>
            <Link
              href="/console"
              className="inline-flex items-center gap-1.5 rounded-lg bg-[#0B1F1B] px-4 py-2 text-sm font-semibold text-white shadow-sm transition-all hover:bg-emerald-800 hover:-translate-y-0.5"
            >
              Ops Console
              <ArrowRight className="h-4 w-4" />
            </Link>
          </div>
        </div>
      </header>
    );
  }

  return (
    <header className="sticky top-0 z-30 border-b border-slate-200 bg-white/95 backdrop-blur">
      <div className="mx-auto flex h-14 max-w-[1600px] items-center justify-between px-4 sm:px-6">
        <Link href="/" className="flex items-center gap-2.5">
          <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-[#0B1F1B] text-emerald-400 shadow-sm">
            <PackageCheck className="h-4.5 w-4.5" />
          </div>
          <div className="leading-tight">
            <div className="font-display text-sm font-bold tracking-tight text-[#0B1F1B]">
              Dellivery <span className="text-emerald-700">NDR Rescue</span>
            </div>
            <div className="text-[11px] text-slate-500">
              Gurugram Last-Mile Ops · Live Pilot
            </div>
          </div>
        </Link>

        <nav className="flex items-center gap-1">
          {APP_NAV_ITEMS.map(({ href, label, icon: Icon }) => {
            const active = pathname.startsWith(href);
            return (
              <Link
                key={href}
                href={href}
                className={`flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-xs font-medium transition-colors ${
                  active
                    ? "bg-emerald-50 text-emerald-800 ring-1 ring-emerald-200/80"
                    : "text-slate-600 hover:bg-slate-100 hover:text-slate-900"
                }`}
              >
                <Icon className="h-3.5 w-3.5" />
                <span className="hidden sm:inline">{label}</span>
              </Link>
            );
          })}
        </nav>

        <div className="hidden md:flex items-center gap-2 text-[11px] font-medium text-emerald-800 bg-emerald-50 px-2.5 py-1 rounded-full border border-emerald-200/70">
          <span className="h-1.5 w-1.5 rounded-full bg-emerald-600 animate-pulse" />
          Guardrails &amp; PII Masking On
        </div>
      </div>
    </header>
  );
}
