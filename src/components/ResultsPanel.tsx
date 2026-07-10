"use client";

import type { AnalysisResult, BiasCategory, CategoryScore } from "@/lib/api";
import OverallScore from "./OverallScore";
import BiasRadarChart from "./BiasRadarChart";
import MLDiscoveryPanel from "./MLDiscoveryPanel";

interface Props {
  result: AnalysisResult | null;
  loading: boolean;
  error: string | null;
}

const CATEGORY_LABELS: Record<BiasCategory, string> = {
  credential_inflation: "Credential Inflation",
  exclusionary_language: "Exclusionary Language",
  socioeconomic_gatekeeping: "Socioeconomic Gatekeeping",
  gendered_language: "Gendered Language",
  hidden_qualifiers: "Hidden Qualifiers",
};

function scoreBar(score: number) {
  const pct = (score / 10) * 100;
  const color = score < 4 ? "#22c55e" : score < 7 ? "#eab308" : "#ef4444";
  return (
    <div className="h-1.5 w-full bg-white/10 rounded-full overflow-hidden">
      <div
        className="h-full rounded-full transition-all duration-700"
        style={{ width: `${pct}%`, background: color }}
      />
    </div>
  );
}

export default function ResultsPanel({ result, loading, error }: Props) {
  if (loading) {
    return (
      <div className="flex flex-col items-center justify-center h-full gap-4 text-white/30 p-6">
        <div className="w-8 h-8 border-2 border-indigo-500 border-t-transparent rounded-full animate-spin" />
        <p className="text-sm">Running dual-pipeline analysis…</p>
        <p className="text-xs">Rule-based classifier + Claude API</p>
      </div>
    );
  }

  if (error) {
    return (
      <div className="flex items-center justify-center h-full p-6">
        <div className="bg-red-500/10 border border-red-500/30 rounded-xl p-5 text-center max-w-md">
          <p className="text-red-400 font-semibold mb-1">Analysis failed</p>
          <p className="text-sm text-white/50">{error}</p>
        </div>
      </div>
    );
  }

  if (!result) {
    return (
      <div className="flex flex-col items-center justify-center h-full gap-3 text-white/20 p-6 text-center">
        <span className="text-5xl">🔍</span>
        <p className="text-sm">Paste a job description and click Decode JD →</p>
        <p className="text-xs text-white/15">
          Two parallel pipelines: rule-based + Claude API
        </p>
      </div>
    );
  }

  const categories = Object.keys(result.category_scores) as BiasCategory[];

  return (
    <div className="p-6 flex flex-col gap-6">
      {/* Overall score */}
      <section className="bg-white/[0.03] border border-white/10 rounded-xl p-5">
        <OverallScore score={result.overall_bias_score} />
        <p className="text-xs text-white/30 mt-3">
          Weighted merge — rule-based:{" "}
          <span className="text-white/50">
            {(result.pipeline_weights.rule_based * 100).toFixed(0)}%
          </span>{" "}
          · Claude API:{" "}
          <span className="text-white/50">
            {(result.pipeline_weights.llm * 100).toFixed(0)}%
          </span>
        </p>
      </section>

      {/* Radar chart */}
      <section className="bg-white/[0.03] border border-white/10 rounded-xl p-5">
        <h3 className="text-xs font-semibold text-white/50 uppercase tracking-wider mb-4">
          Bias Breakdown
        </h3>
        <BiasRadarChart categoryScores={result.category_scores} />

        {/* Category score bars */}
        <div className="flex flex-col gap-3 mt-4">
          {categories.map((cat) => {
            const s: CategoryScore = result.category_scores[cat];
            return (
              <div key={cat}>
                <div className="flex justify-between mb-1">
                  <span className="text-xs text-white/60">
                    {CATEGORY_LABELS[cat]}
                  </span>
                  <span className="text-xs font-mono text-white/40">
                    {s.score}/10
                  </span>
                </div>
                {scoreBar(s.score)}
                {s.signals.length > 0 && (
                  <div className="flex flex-wrap gap-1 mt-1.5">
                    {s.signals.slice(0, 4).map((sig) => (
                      <span
                        key={sig}
                        className="text-[10px] px-1.5 py-0.5 bg-white/5 rounded text-white/40 font-mono"
                      >
                        {sig}
                      </span>
                    ))}
                    {s.signals.length > 4 && (
                      <span className="text-[10px] text-white/30">
                        +{s.signals.length - 4} more
                      </span>
                    )}
                  </div>
                )}
              </div>
            );
          })}
        </div>
      </section>

      {/* You actually qualify */}
      <section className="bg-indigo-500/10 border border-indigo-500/30 rounded-xl p-5">
        <h3 className="text-xs font-semibold text-indigo-400 uppercase tracking-wider mb-2">
          You Actually Qualify If…
        </h3>
        <p className="text-sm text-white/80 leading-relaxed">
          {result.you_actually_qualify}
        </p>
      </section>

      {/* Most egregious signal */}
      <section className="bg-red-500/10 border border-red-500/20 rounded-xl p-5">
        <h3 className="text-xs font-semibold text-red-400 uppercase tracking-wider mb-2">
          Most Egregious Signal
        </h3>
        <p className="text-sm text-white/80">{result.most_egregious_signal}</p>
      </section>

      {/* Positive signals */}
      {result.positive_signals.length > 0 && (
        <section className="bg-green-500/10 border border-green-500/20 rounded-xl p-5">
          <h3 className="text-xs font-semibold text-green-400 uppercase tracking-wider mb-3">
            Inclusivity Signals
          </h3>
          <ul className="flex flex-col gap-1.5">
            {result.positive_signals.map((sig) => (
              <li key={sig} className="flex items-start gap-2 text-sm text-white/70">
                <span className="text-green-400 mt-0.5">✓</span>
                {sig}
              </li>
            ))}
          </ul>
        </section>
      )}

      {/* ML-Discovered Signals */}
      {result.ml_discovery && (
        <MLDiscoveryPanel ml={result.ml_discovery} />
      )}
    </div>
  );
}
