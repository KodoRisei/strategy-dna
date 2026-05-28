import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "StrategyDNA — Trading Strategy Forensics",
  description:
    "Probabilistic analysis of trading strategies from equity curves, backtest reports, and performance charts.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" className="dark">
      <body className="min-h-screen antialiased">{children}</body>
    </html>
  );
}
