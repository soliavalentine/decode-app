"use client";

import type { MLDiscoveryResult, CategoryAlignment } from "@/lib/api";

const CATEGORY_LABELS: Record<string, string> = {
  credential_inflation: "Credential Inflation",
  exclusionary_language: "Exclusionary Language",
  socioeconomic_gatekeeping: "Socioeconomic Gatekeeping",
  gendered_language: "Gendered Language",
  hidden_qualifiers: "Hidden Qualifiers",
};

const STATUS_CONFIG = {
  agrees: {
    icon: "✓",
    color: "#22c55e",
    bg: "bg-green-500/10",
    border: "border-green-500/20",
    label: "Agrees",
    description: "ML cluster matches our category definition",
  },
  diverges: {
    icon: "~",
    color: "#eab308",
    bg: "bg-yellow-500/10",
    border: "border-yellow-500/20",
    label: "Diverges",
    description: "Signals split across multiple clusters — may overlap with another category",
  },
  noise: {
    icon: "·",
    color: "#6b7280",
    bg: "bg-white/5",
    border: "border-white/10",
    label: "Noise",
    description: "Signals not strongly grouped by ML",
  },
  insufficient: {
    icon: "—",
    color: "#4b5563",
    bg: "bg-white/[0.02]",
    border: "border-white/5",
    label: "No signals",
    description: "No signals extracted for this category",
  },
};

// Distinct muted colors for cluster chips
const CLUSTER_COLORS = [
  "#6366f1", // indigo
  "#0ea5e9", // sky
  "#a855f7", // purple
  "#f59e0b", // amber
  "#10b981", // emerald
  "#ef4444", // red
];

function clusterColor(id: number) {
  return CLUSTER_COLORS[id % CLUSTER_COLORS.length];
}

interface Props {
  ml: MLDiscoveryResult;
}

export default function MLDiscoveryPanel({ ml }: Props) {
  const hasInsight = ml.clusters.length > 0;

  return (
    <section className="bg-white/[0.02] border border-white/10 rounded-xl p-5 flex flex-col gap-5">
      {/* Header */}
      <div className="flex items-start justify-between gap-3">
        <div>
          <h3 className="text-xs font-semibold text-white/50 uppercase tracking-wider">
            ML-Discovered Signals
          </h3>
          <p className="text-[11px] text-white/25 mt-0.5">
            {ml.model_used} · BERTopic · {ml.total_signals} signals embedded locally
          </p>
        </div>
        <span className="text-[10px] px-2 py-0.5 rounded-full bg-violet-500/15 text-violet-400 border border-violet-500/20 whitespace-nowrap">
          No API
        </span>
      </div>

      {!hasInsight ? (
        <p className="text-xs text-white/30 italic">
          Too few signals extracted to cluster — try a longer JD.
        </p>
      ) : (
        <>
          {/* Discovered clusters */}
          <div className="flex flex-col gap-2">
            <p className="text-[11px] text-white/30 uppercase tracking-wider font-medium">
              Discovered Clusters
            </p>
            {ml.clusters.map((cluster) => {
              const color = clusterColor(cluster.cluster_id);
              return (
                <div
                  key={cluster.cluster_id}
                  className="bg-white/[0.03] border border-white/8 rounded-lg p-3"
                >
                  <div className="flex items-center gap-2 mb-2">
                    <span
                      className="text-[10px] font-bold px-1.5 py-0.5 rounded font-mono"
                      style={{ background: `${color}22`, color }}
                    >
                      C{cluster.cluster_id}
                    </span>
                    <span className="text-xs text-white/60 truncate">
                      "{cluster.label}"
                    </span>
                    <span className="text-[10px] text-white/25 ml-auto shrink-0">
                      {cluster.signals.length} signal{cluster.signals.length !== 1 ? "s" : ""}
                    </span>
                  </div>

                  {/* Signal chips */}
                  <div className="flex flex-wrap gap-1 mb-2">
                    {cluster.signals.map((sig) => (
                      <span
                        key={sig}
                        className="text-[10px] px-1.5 py-0.5 rounded font-mono"
                        style={{ background: `${color}15`, color: `${color}cc` }}
                      >
                        {sig}
                      </span>
                    ))}
                  </div>

                  {/* Source categories */}
                  <div className="flex flex-wrap gap-1">
                    {cluster.source_categories.map((cat) => (
                      <span
                        key={cat}
                        className="text-[9px] px-1.5 py-0.5 rounded bg-white/5 text-white/30"
                      >
                        {CATEGORY_LABELS[cat] ?? cat}
                      </span>
                    ))}
                  </div>
                </div>
              );
            })}
          </div>

          {/* Agreement / Divergence */}
          <div className="flex flex-col gap-2">
            <p className="text-[11px] text-white/30 uppercase tracking-wider font-medium">
              Agreement with Predefined Categories
            </p>
            {ml.category_alignments.map((a: CategoryAlignment) => {
              const cfg = STATUS_CONFIG[a.status] ?? STATUS_CONFIG.insufficient;
              return (
                <div
                  key={a.category}
                  className={`flex items-start gap-3 rounded-lg p-2.5 border ${cfg.bg} ${cfg.border}`}
                >
                  <span
                    className="text-sm font-bold w-4 text-center shrink-0 mt-px"
                    style={{ color: cfg.color }}
                  >
                    {cfg.icon}
                  </span>
                  <div className="flex-1 min-w-0">
                    <div className="flex items-center gap-2">
                      <span className="text-xs text-white/70">
                        {CATEGORY_LABELS[a.category] ?? a.category}
                      </span>
                      <span
                        className="text-[9px] px-1.5 py-0.5 rounded font-semibold uppercase tracking-wider"
                        style={{ background: `${cfg.color}22`, color: cfg.color }}
                      >
                        {cfg.label}
                      </span>
                      {a.cluster_ids.length > 0 && (
                        <div className="flex gap-1 ml-auto">
                          {a.cluster_ids.map((cid) => (
                            <span
                              key={cid}
                              className="text-[9px] font-mono px-1 py-0.5 rounded"
                              style={{
                                background: `${clusterColor(cid)}22`,
                                color: clusterColor(cid),
                              }}
                            >
                              C{cid}
                            </span>
                          ))}
                        </div>
                      )}
                    </div>
                    <p className="text-[10px] text-white/25 mt-0.5">{cfg.description}</p>
                  </div>
                </div>
              );
            })}
          </div>
        </>
      )}
    </section>
  );
}
