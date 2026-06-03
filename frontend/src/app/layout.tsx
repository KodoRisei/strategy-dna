import type { Metadata } from "next";
import "./globals.css";
import { SessionProvider } from "next-auth/react";
import { TokenSync } from "@/components/TokenSync";

export const metadata: Metadata = {
  title: "StrategyDNA — Trading Strategy Forensics",
  description:
    "Probabilistic analysis of trading strategies from equity curves, backtest reports, and performance charts.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" className="dark">
      <body className="min-h-screen antialiased">
        <SessionProvider>
          <TokenSync />
          {children}
        </SessionProvider>
      </body>
    </html>
  );
}
