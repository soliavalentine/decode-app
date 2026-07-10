"use client";

import {
  Radar,
  RadarChart,
  PolarGrid,
  PolarAngleAxis,
  ResponsiveContainer,
  Tooltip,
} from "recharts";
import type { BiasCategory, CategoryScore } from "@/lib/api";

const CATEGORY_LABELS: Record<BiasCategory, string> = {
  credential_inflation: "Credential Inflation",
  exclusionary_language: "Exclusionary Language",
  socioeconomic_gatekeeping: "Socioeconomic Gatekeeping",
  gendered_language: "Gendered Language",
  hidden_qualifiers: "Hidden Qualifiers",
};

interface Props {
  categoryScores: Record<BiasCategory, CategoryScore>;
}

export default function BiasRadarChart({ categoryScores }: Props) {
  const data = (Object.keys(categoryScores) as BiasCategory[]).map((key) => ({
    category: CATEGORY_LABELS[key],
    score: categoryScores[key].score,
    fullMark: 10,
  }));

  return (
    <ResponsiveContainer width="100%" height={300}>
      <RadarChart data={data} margin={{ top: 10, right: 20, bottom: 10, left: 20 }}>
        <PolarGrid stroke="rgba(255,255,255,0.1)" />
        <PolarAngleAxis
          dataKey="category"
          tick={{ fill: "rgba(255,255,255,0.55)", fontSize: 11 }}
          tickLine={false}
        />
        <Tooltip
          contentStyle={{
            background: "#111",
            border: "1px solid rgba(255,255,255,0.15)",
            borderRadius: 8,
            fontSize: 12,
          }}
          labelStyle={{ color: "#fff" }}
          formatter={(value: number) => [`${value}/10`, "Bias score"]}
        />
        <Radar
          name="Bias"
          dataKey="score"
          stroke="#6366f1"
          fill="#6366f1"
          fillOpacity={0.35}
          dot={{ r: 3, fill: "#6366f1" }}
        />
      </RadarChart>
    </ResponsiveContainer>
  );
}
