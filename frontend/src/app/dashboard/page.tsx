import Link from "next/link";

export default function DashboardPage() {
  return (
    <main className="min-h-screen">
      <nav className="border-b border-gray-800 px-6 py-4 flex items-center justify-between">
        <Link href="/" className="font-mono font-bold text-lg text-brand-500 tracking-tight">
          StrategyDNA
        </Link>
        <Link
          href="/analyze"
          className="bg-brand-600 hover:bg-brand-700 text-white px-4 py-1.5 rounded-md text-sm transition-colors"
        >
          + New Analysis
        </Link>
      </nav>

      <div className="max-w-5xl mx-auto px-6 py-12">
        <h1 className="text-2xl font-bold text-white mb-8">Analysis History</h1>

        <div className="panel p-12 text-center text-gray-500">
          <div className="text-4xl mb-4">📋</div>
          <p className="text-sm">No analyses yet.</p>
          <Link
            href="/analyze"
            className="inline-block mt-4 bg-brand-600 hover:bg-brand-700 text-white px-4 py-2 rounded-md text-sm transition-colors"
          >
            Start your first analysis
          </Link>
        </div>
      </div>
    </main>
  );
}
