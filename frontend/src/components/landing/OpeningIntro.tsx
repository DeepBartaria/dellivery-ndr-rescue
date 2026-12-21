"use client";

import { useEffect, useState } from "react";
import { AnimatePresence, motion } from "framer-motion";
import { PackageCheck } from "lucide-react";

const EASE = [0.16, 1, 0.3, 1] as const;

export function OpeningIntro() {
  const [visible, setVisible] = useState(true);

  useEffect(() => {
    const timer = window.setTimeout(() => setVisible(false), 680);
    return () => window.clearTimeout(timer);
  }, []);

  return (
    <AnimatePresence>
      {visible && (
        <motion.div
          key="opening-curtain"
          initial={{ clipPath: "inset(0% 0% 0% 0%)" }}
          exit={{ clipPath: "inset(0% 0% 100% 0%)" }}
          transition={{ duration: 0.58, ease: EASE }}
          aria-hidden="true"
          className="fixed inset-0 z-[100] flex items-center justify-center bg-[#0B1F1B] pine-grid text-white pointer-events-none"
        >
          <div className="flex flex-col items-center gap-3.5">
            <motion.div
              initial={{ scale: 0.8, opacity: 0, y: 10 }}
              animate={{ scale: 1, opacity: 1, y: 0 }}
              transition={{ duration: 0.36, ease: EASE }}
              className="flex h-14 w-14 items-center justify-center rounded-2xl bg-emerald-500/15 ring-1 ring-emerald-400/40 text-emerald-400 shadow-lg"
            >
              <PackageCheck className="h-7 w-7" />
            </motion.div>
            <motion.div
              initial={{ opacity: 0, y: 8 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.34, delay: 0.08, ease: EASE }}
              className="font-display text-2xl font-bold tracking-tight"
            >
              Dellivery <span className="text-emerald-400">NDR Rescue</span>
            </motion.div>
            <motion.div
              initial={{ scaleX: 0 }}
              animate={{ scaleX: 1 }}
              transition={{ duration: 0.45, delay: 0.1, ease: EASE }}
              className="h-0.5 w-32 origin-left rounded-full bg-emerald-400"
            />
          </div>
        </motion.div>
      )}
    </AnimatePresence>
  );
}
