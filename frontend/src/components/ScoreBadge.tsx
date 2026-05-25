interface ScoreBadgeProps {
  score: number | null | undefined;
  label?: string;
}

export default function ScoreBadge({ score, label }: ScoreBadgeProps) {
  if (score === null || score === undefined) {
    return (
      <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-slate-700 text-slate-400">
        N/A
      </span>
    );
  }

  const colorClass =
    score >= 75
      ? 'bg-emerald-500/20 text-emerald-400 border-emerald-500/30'
      : score >= 60
      ? 'bg-yellow-500/20 text-yellow-400 border-yellow-500/30'
      : 'bg-red-500/20 text-red-400 border-red-500/30';

  return (
    <span
      className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-semibold border ${colorClass}`}
    >
      {label && <span className="mr-1 opacity-70">{label}</span>}
      {score}
    </span>
  );
}
