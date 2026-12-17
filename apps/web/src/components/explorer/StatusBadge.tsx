export type BadgeTone = "neutral" | "verified" | "caution" | "danger" | "info" | "excluded";

interface StatusBadgeProps {
  readonly label: string;
  readonly tone?: BadgeTone;
  readonly symbol?: string;
  readonly title?: string;
}

const TONE_CLASSES: Readonly<Record<BadgeTone, string>> = {
  neutral: "border-slate-400 bg-slate-100 text-slate-900",
  verified: "border-emerald-700 bg-emerald-50 text-emerald-950",
  caution: "border-amber-700 bg-amber-50 text-amber-950",
  danger: "border-rose-800 bg-rose-50 text-rose-950",
  info: "border-sky-800 bg-sky-50 text-sky-950",
  excluded: "border-slate-700 bg-slate-200 text-slate-950",
};

const DEFAULT_SYMBOLS: Readonly<Record<BadgeTone, string>> = {
  neutral: "•",
  verified: "✓",
  caution: "▲",
  danger: "!",
  info: "ℹ",
  excluded: "∅",
};

export function StatusBadge({ label, tone = "neutral", symbol, title }: StatusBadgeProps) {
  const prefix = symbol ?? DEFAULT_SYMBOLS[tone];

  return (
    <span
      title={title}
      className={`inline-flex items-center gap-1 rounded-md border px-2 py-0.5 text-xs font-semibold leading-tight ${TONE_CLASSES[tone]}`}
    >
      <span aria-hidden="true" className="font-mono font-bold">
        {prefix}
      </span>
      <span>{label}</span>
    </span>
  );
}
