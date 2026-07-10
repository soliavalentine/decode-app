"use client";

import { useState } from "react";
import InputPanel from "./InputPanel";
import ResultsPanel from "./ResultsPanel";
import { analyzeJD, type AnalysisResult } from "@/lib/api";

export default function DecodePage() {
  const [result, setResult] = useState<AnalysisResult | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function handleAnalyze(jdText: string, companyName: string) {
    setLoading(true);
    setError(null);
    setResult(null);
    try {
      const data = await analyzeJD(jdText, companyName);
      setResult(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Something went wrong");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="min-h-screen bg-[#0a0a0a] text-white">
      {/* Header */}
      <header className="border-b border-white/10 px-6 py-4 flex items-center gap-3">
        <span className="text-2xl font-bold tracking-tight">Decode</span>
        <span className="text-xs text-white/40 mt-1">JD Bias Decoder for underrepresented tech candidates</span>
      </header>

      {/* Two-column layout */}
      <main className="flex flex-col lg:flex-row h-[calc(100vh-57px)]">
        <div className="lg:w-[45%] border-r border-white/10 overflow-y-auto">
          <InputPanel onAnalyze={handleAnalyze} loading={loading} />
        </div>
        <div className="lg:w-[55%] overflow-y-auto">
          <ResultsPanel result={result} loading={loading} error={error} />
        </div>
      </main>
    </div>
  );
}
