import type { Metadata } from "next";
import { Bricolage_Grotesque, Inter, JetBrains_Mono } from "next/font/google";
import "./globals.css";
import { TopNav } from "@/components/TopNav";
import { MotionProvider } from "@/components/MotionProvider";

const inter = Inter({ subsets: ["latin"], variable: "--font-inter" });
const bricolage = Bricolage_Grotesque({
  subsets: ["latin"],
  weight: ["500", "600", "700", "800"],
  variable: "--font-display",
});
const jetbrains = JetBrains_Mono({
  subsets: ["latin"],
  weight: ["400", "500", "600"],
  variable: "--font-mono",
});

export const metadata: Metadata = {
  title: "Dellivery NDR Rescue — Save Failed COD Deliveries on WhatsApp",
  description:
    "Multilingual AI NDR rescue engine with PII masking, idempotent TMS write-backs, and real-time Gurugram ops takeover.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html
      lang="en"
      className={`${inter.variable} ${bricolage.variable} ${jetbrains.variable}`}
    >
      <body className="min-h-screen flex flex-col font-sans bg-[#FAFAF7] text-[#0B1F1B] selection:bg-emerald-200 selection:text-[#0B1F1B]">
        <MotionProvider>
          <TopNav />
          <main className="flex-1 flex flex-col">{children}</main>
        </MotionProvider>
      </body>
    </html>
  );
}
