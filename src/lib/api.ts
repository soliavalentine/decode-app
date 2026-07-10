export type BiasCategory =
  | "credential_inflation"
  | "exclusionary_language"
  | "socioeconomic_gatekeeping"
  | "gendered_language"
  | "hidden_qualifiers";

export interface CategoryScore {
  score: number;
  signals: string[];
  rule_score: number;
  llm_score: number;
}

// ML Discovery types
export interface DiscoveredCluster {
  cluster_id: number;
  label: string;
  signals: string[];
  source_categories: string[];
}

export interface CategoryAlignment {
  category: string;
  status: "agrees" | "diverges" | "noise" | "insufficient";
  cluster_ids: number[];
}

export interface MLDiscoveryResult {
  clusters: DiscoveredCluster[];
  category_alignments: CategoryAlignment[];
  total_signals: number;
  model_used: string;
}

export interface AnalysisResult {
  overall_bias_score: number;
  category_scores: Record<BiasCategory, CategoryScore>;
  you_actually_qualify: string;
  most_egregious_signal: string;
  positive_signals: string[];
  pipeline_weights: { rule_based: number; llm: number };
  ml_discovery: MLDiscoveryResult | null;
}

export async function analyzeJD(
  jd_text: string,
  company_name: string
): Promise<AnalysisResult> {
  const res = await fetch("/api/analyze", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ jd_text, company_name }),
  });

  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err.detail ?? "Analysis failed");
  }

  return res.json();
}
