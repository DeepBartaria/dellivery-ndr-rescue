"use client";

import { useState } from "react";
import Link from "next/link";
import { ArrowRight, TrendingDown } from "lucide-react";

export function RoiCalculator() {
  const [monthlyCod, setMonthlyCod] = useState(50000);
  const [ndrRate, setNdrRate] = useState(18);
  const [rtoCost, setRtoCost] = useState(175);

  const ndrOrders = Math.round((monthlyCod * ndrRate) / 100);
  // Manual calling desk reaches ~35%; pilot targets RTO from 31% down to <24%
  const manualRtos = Math.round(ndrOrders * 0.31);
  const aiRtos = Math.round(ndrOrders * 0.21); // illustrative 10pp reduction target band
  const rescuedIncrement = Math.max(0, manualRtos - aiRtos);
  const grossSavings = rescuedIncrement * rtoCost;
  const aiRescueCost = Math.round(ndrOrders * 0.25); // conservative blended infra/msg estimate
  const netMonthlySavings = Math.max(0, grossSavings - aiRescueCost);
  const annualSavings = netMonthlySavings * 12;

  return (
    <section id="roi" className="py-20 lg:py-24">
      <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
        <div className="max-w-2xl">
          <h2 className="font-display text-3xl font-bold tracking-tight text-[#0B1F1B] sm:text-4xl">
            Model your RTO freight savings
          </h2>
          <p className="mt-3 text-base text-[#0B1F1B]/65">
            Every avoided Return-to-Origin saves ₹150–₹200 in two-way freight. Adjust the sliders to estimate monthly impact versus Dellivery&rsquo;s 31% manual baseline.
          </p>
        </div>

        <div className="mt-10 grid grid-cols-1 gap-8 lg:grid-cols-12 items-start">
          {/* Controls */}
          <div className="space-y-6 rounded-2xl border border-[#0B1F1B]/10 bg-white p-6 shadow-sm lg:col-span-5">
            <SliderField
              label="Monthly COD shipments"
              value={monthlyCod}
              display={monthlyCod.toLocaleString("en-IN")}
              min={10000}
              max={250000}
              step={5000}
              onChange={setMonthlyCod}
            />
            <SliderField
              label="First-attempt NDR rate"
              value={ndrRate}
              display={`${ndrRate}%`}
              min={10}
              max={30}
              step={1}
              onChange={setNdrRate}
            />
            <SliderField
              label="Two-way RTO cost per order"
              value={rtoCost}
              display={`₹${rtoCost}`}
              min={150}
              max={200}
              step={5}
              onChange={setRtoCost}
            />

            <div className="pt-2 text-xs text-[#0B1F1B]/55 border-t border-[#0B1F1B]/8">
              Illustrative model comparing 31% baseline RTO rate vs. 21% rescued scenario at ₹0.25 blended session/infra cost per NDR. Actual savings depend on brand category and courier SLAs.
            </div>
          </div>

          {/* Output */}
          <div className="rounded-2xl bg-[#0B1F1B] p-7 text-white shadow-xl pine-grid lg:col-span-7">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div>
                <div className="text-xs font-medium text-emerald-300">
                  Estimated monthly net savings
                </div>
                <div className="mt-1 font-display text-4xl font-bold tracking-tight tabular-nums sm:text-5xl">
                  ₹{netMonthlySavings.toLocaleString("en-IN")}
                </div>
                <div className="mt-1 text-xs text-white/65 tabular-nums">
                  ≈ ₹{annualSavings.toLocaleString("en-IN")} annualized freight protected
                </div>
              </div>
              <div className="flex items-center gap-1.5 rounded-full bg-emerald-500/15 px-3 py-1.5 text-xs font-semibold text-emerald-300 ring-1 ring-emerald-400/30">
                <TrendingDown className="h-3.5 w-3.5" />
                {rescuedIncrement.toLocaleString("en-IN")} fewer RTOs / mo
              </div>
            </div>

            <div className="mt-8 space-y-4">
              <CompareBar
                label="Manual calling desk (31% RTO)"
                value={`${manualRtos.toLocaleString("en-IN")} returns`}
                pct={100}
                color="bg-rose-400/80"
              />
              <CompareBar
                label="With Dellivery NDR Rescue (21% target scenario)"
                value={`${aiRtos.toLocaleString("en-IN")} returns`}
                pct={Math.round((aiRtos / Math.max(manualRtos, 1)) * 100)}
                color="bg-emerald-400"
              />
            </div>

            <div className="mt-8 grid grid-cols-3 gap-4 border-t border-white/10 pt-5 text-xs">
              <div>
                <div className="text-white/55">NDR volume / mo</div>
                <div className="mt-0.5 font-mono text-base font-semibold tabular-nums">
                  {ndrOrders.toLocaleString("en-IN")}
                </div>
              </div>
              <div>
                <div className="text-white/55">Blended AI cost</div>
                <div className="mt-0.5 font-mono text-base font-semibold tabular-nums text-emerald-300">
                  ₹{aiRescueCost.toLocaleString("en-IN")}
                </div>
              </div>
              <div>
                <div className="text-white/55">Gross freight saved</div>
                <div className="mt-0.5 font-mono text-base font-semibold tabular-nums">
                  ₹{grossSavings.toLocaleString("en-IN")}
                </div>
              </div>
            </div>

            <div className="mt-6">
              <Link
                href="/console"
                className="inline-flex items-center gap-1.5 rounded-lg bg-emerald-400 px-4 py-2.5 text-sm font-semibold text-[#0B1F1B] transition hover:bg-emerald-300"
              >
                Inspect live metrics in Ops Console
                <ArrowRight className="h-4 w-4" />
              </Link>
            </div>
          </div>
        </div>
      </div>
    </section>
  );
}

function SliderField({
  label,
  value,
  display,
  min,
  max,
  step,
  onChange,
}: {
  label: string;
  value: number;
  display: string;
  min: number;
  max: number;
  step: number;
  onChange: (n: number) => void;
}) {
  return (
    <div>
      <div className="flex items-center justify-between text-sm">
        <span className="font-medium text-[#0B1F1B]">{label}</span>
        <span className="font-mono text-sm font-semibold text-emerald-800 tabular-nums">
          {display}
        </span>
      </div>
      <input
        type="range"
        min={min}
        max={max}
        step={step}
        value={value}
        onChange={(e) => onChange(Number(e.target.value))}
        className="mt-2.5 h-2 w-full cursor-pointer appearance-none rounded-lg bg-[#0B1F1B]/10 accent-emerald-700"
      />
    </div>
  );
}

function CompareBar({
  label,
  value,
  pct,
  color,
}: {
  label: string;
  value: string;
  pct: number;
  color: string;
}) {
  return (
    <div>
      <div className="mb-1.5 flex items-center justify-between text-xs">
        <span className="text-white/80">{label}</span>
        <span className="font-mono font-semibold tabular-nums text-white">{value}</span>
      </div>
      <div className="h-2.5 w-full overflow-hidden rounded-full bg-white/10">
        <div
          className={`h-full rounded-full transition-all duration-500 ${color}`}
          style={{ width: `${Math.max(8, Math.min(100, pct))}%` }}
        />
      </div>
    </div>
  );
}
