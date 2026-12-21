"use client";

const BRANDS = [
  { name: "Wakefit", style: "font-display font-bold tracking-tight" },
  { name: "boAt", style: "font-display font-extrabold tracking-tighter" },
  { name: "Bewakoof", style: "font-display font-bold tracking-tight" },
  { name: "SNITCH", style: "font-display font-extrabold tracking-[0.18em] text-[17px]" },
  { name: "plum", style: "font-display font-bold lowercase tracking-tight text-[22px]" },
  { name: "mamaearth", style: "font-display font-semibold tracking-tight lowercase" },
  { name: "SUGAR", style: "font-display font-extrabold tracking-[0.22em] text-[16px]" },
  { name: "The Souled Store", style: "font-display font-semibold tracking-tight text-[17px]" },
  { name: "Bombay Shaving Co", style: "font-display font-medium tracking-tight text-[17px]" },
  { name: "Lenskart Lite", style: "font-display font-bold tracking-tight text-[18px]" },
];

export function TrustedBrandsMarquee() {
  const doubled = [...BRANDS, ...BRANDS];
  return (
    <section className="border-y border-[#0B1F1B]/8 bg-white py-9 overflow-hidden">
      <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
        <p className="text-center text-xs font-medium text-[#0B1F1B]/55">
          Built for Dellivery&rsquo;s 2,000 D2C brands — validated on 2,000 NDR events across these pilot dataset brands
        </p>
      </div>
      <div className="relative mt-6 overflow-hidden">
        <div className="pointer-events-none absolute inset-y-0 left-0 z-10 w-24 bg-gradient-to-r from-white to-transparent" />
        <div className="pointer-events-none absolute inset-y-0 right-0 z-10 w-24 bg-gradient-to-l from-white to-transparent" />
        <div className="flex w-max items-center gap-14 animate-marquee">
          {doubled.map((b, i) => (
            <span
              key={`${b.name}-${i}`}
              className={`whitespace-nowrap text-xl text-[#0B1F1B]/40 transition-colors duration-200 hover:text-[#0B1F1B] select-none ${b.style}`}
            >
              {b.name}
            </span>
          ))}
        </div>
      </div>
    </section>
  );
}
