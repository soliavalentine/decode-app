interface Props {
  score: number;
}

function scoreColor(score: number): string {
  if (score < 40) return "#22c55e";  // green
  if (score < 70) return "#eab308";  // yellow
  return "#ef4444";                  // red
}

function scoreLabel(score: number): string {
  if (score < 40) return "Low Bias";
  if (score < 70) return "Moderate Bias";
  return "High Bias";
}

export default function OverallScore({ score }: Props) {
  const color = scoreColor(score);
  const label = scoreLabel(score);

  return (
    <div className="flex items-center gap-5">
      <span
        className="text-7xl font-black tabular-nums leading-none"
        style={{ color }}
      >
        {score}
      </span>
      <div className="flex flex-col gap-1">
        <span className="text-xs text-white/40 uppercase tracking-wider">Overall Bias Score</span>
        <span
          className="text-sm font-semibold px-2 py-0.5 rounded-md"
          style={{ background: `${color}22`, color }}
        >
          {label}
        </span>
        <span className="text-xs text-white/30">out of 100</span>
      </div>
    </div>
  );
}
