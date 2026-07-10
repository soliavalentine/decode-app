"use client";

import { useState } from "react";
import { DEMO_JDS } from "@/lib/demoJDs";

interface Props {
  onAnalyze: (jdText: string, companyName: string) => void;
  loading: boolean;
}

export default function InputPanel({ onAnalyze, loading }: Props) {
  const [jdText, setJdText] = useState("");
  const [companyName, setCompanyName] = useState("");
  const [demoOpen, setDemoOpen] = useState(false);

  function loadDemo(index: number) {
    setJdText(DEMO_JDS[index].jd);
    setCompanyName(DEMO_JDS[index].company);
    setDemoOpen(false);
  }

  function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    if (!jdText.trim()) return;
    onAnalyze(jdText, companyName);
  }

  const charCount = jdText.length;

  return (
    <form onSubmit={handleSubmit} className="flex flex-col gap-4 p-6 h-full">
      <div className="flex items-center justify-between">
        <h2 className="text-sm font-semibold text-white/60 uppercase tracking-wider">
          Job Description
        </h2>

        {/* Demo Mode */}
        <div className="relative">
          <button
            type="button"
            onClick={() => setDemoOpen((o) => !o)}
            className="text-xs px-3 py-1.5 rounded-md bg-indigo-600 hover:bg-indigo-500 transition-colors font-medium"
          >
            Demo Mode ↓
          </button>
          {demoOpen && (
            <div className="absolute right-0 top-8 z-10 bg-[#1a1a1a] border border-white/10 rounded-lg shadow-xl w-48 overflow-hidden">
              {DEMO_JDS.map((d, i) => (
                <button
                  key={d.company}
                  type="button"
                  onClick={() => loadDemo(i)}
                  className="w-full text-left px-4 py-2.5 text-sm hover:bg-white/5 transition-colors"
                >
                  {d.company}
                </button>
              ))}
            </div>
          )}
        </div>
      </div>

      {/* Company name */}
      <input
        type="text"
        value={companyName}
        onChange={(e) => setCompanyName(e.target.value)}
        placeholder="Company name (optional)"
        className="w-full bg-white/5 border border-white/10 rounded-lg px-4 py-2.5 text-sm placeholder-white/30 focus:outline-none focus:border-indigo-500 transition-colors"
      />

      {/* JD textarea */}
      <textarea
        value={jdText}
        onChange={(e) => setJdText(e.target.value)}
        placeholder="Paste the full job description here…"
        className="flex-1 min-h-[320px] w-full bg-white/5 border border-white/10 rounded-lg px-4 py-3 text-sm placeholder-white/30 focus:outline-none focus:border-indigo-500 transition-colors resize-none font-mono leading-relaxed"
      />

      <div className="flex items-center justify-between">
        <span className="text-xs text-white/30">{charCount.toLocaleString()} characters</span>
        <button
          type="submit"
          disabled={loading || !jdText.trim()}
          className="px-6 py-2.5 rounded-lg bg-indigo-600 hover:bg-indigo-500 disabled:opacity-40 disabled:cursor-not-allowed transition-colors font-semibold text-sm"
        >
          {loading ? "Analyzing…" : "Decode JD →"}
        </button>
      </div>
    </form>
  );
}
