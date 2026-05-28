import Link from "next/link";

export default function LandingPage() {
  return (
    <main className="min-h-screen flex flex-col">
      {/* Nav */}
      <nav className="border-b border-gray-800 px-6 py-4 flex items-center justify-between">
        <span className="font-mono font-bold text-lg text-brand-500 tracking-tight">
          StrategyDNA
        </span>
        <div className="flex gap-4 text-sm">
          <Link href="/dashboard" className="text-gray-400 hover:text-white transition-colors">
            Dashboard
          </Link>
          <Link
            href="/analyze"
            className="bg-brand-600 hover:bg-brand-700 text-white px-4 py-1.5 rounded-md transition-colors"
          >
            Analyze
          </Link>
        </div>
      </nav>

      {/* Hero */}
      <section className="flex-1 flex flex-col items-center justify-center px-6 py-24 text-center">
        <div className="inline-flex items-center gap-2 bg-brand-50/10 border border-brand-500/30 rounded-full px-3 py-1 text-xs text-brand-500 mb-8 font-mono">
          <span className="w-1.5 h-1.5 rounded-full bg-brand-500 animate-pulse" />
          Probabilistic Forensic Analysis
        </div>

        <h1 className="text-4xl md:text-6xl font-bold tracking-tight text-white max-w-3xl leading-tight mb-6">
          Decode Any Trading{" "}
          <span className="text-brand-500">Strategy Fingerprint</span>
        </h1>

        <p className="text-gray-400 text-lg max-w-xl mb-10 leading-relaxed">
          Upload equity curves, backtest screenshots, or CSV data. StrategyDNA probabilistically
          infers strategy type, risk characteristics, and fraud signals — never claiming certainty.
        </p>

        <div className="flex gap-4">
          <Link
            href="/analyze"
            className="bg-brand-600 hover:bg-brand-700 text-white px-6 py-3 rounded-lg font-medium transition-colors"
          >
            Start Analysis
          </Link>
          <Link
            href="/dashboard"
            className="border border-gray-700 hover:border-gray-500 text-gray-300 px-6 py-3 rounded-lg font-medium transition-colors"
          >
            View Dashboard
          </Link>
        </div>

        {/* Feature grid */}
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mt-20 w-full max-w-4xl">
          {FEATURES.map((f) => (
            <div key={f.title} className="panel p-4 text-left">
              <div className="text-brand-500 text-xl mb-2">{f.icon}</div>
              <div className="font-medium text-sm text-white mb-1">{f.title}</div>
              <div className="text-xs text-gray-500">{f.desc}</div>
            </div>
          ))}
        </div>
      </section>

      <footer className="border-t border-gray-800 px-6 py-4 text-center text-xs text-gray-600">
        StrategyDNA — Outputs are probabilistic estimates, not financial advice.
      </footer>
    </main>
  );
}

const FEATURES = [
  { icon: "🔬", title: "Computer Vision", desc: "Extract data from any chart image" },
  { icon: "📊", title: "Feature Engineering", desc: "256-dimensional strategy fingerprint" },
  { icon: "🤖", title: "ML Classification", desc: "Identify likely strategy family" },
  { icon: "⚠️", title: "Fraud Detection", desc: "Spot suspicious patterns" },
];
