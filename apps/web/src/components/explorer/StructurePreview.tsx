import { STRUCTURE_STATUS_LABELS, type StructureSelection } from "../../data/moonshotEdge25";
import { type BadgeTone, StatusBadge } from "./StatusBadge";

interface StructurePreviewProps {
  readonly sourceCompoundId: string;
  readonly svgUrl: string | null;
  readonly selection: StructureSelection;
  readonly compact?: boolean;
}

function getStructureStatusBadge(selection: StructureSelection): {
  readonly label: string;
  readonly tone: BadgeTone;
  readonly symbol: string;
} {
  if (selection.excluded_reason === "invalid_smiles") {
    return {
      label: "Excluded (invalid_smiles)",
      tone: "excluded",
      symbol: "∅",
    };
  }
  switch (selection.structure_identity_status) {
    case "confirmed":
      return {
        label: STRUCTURE_STATUS_LABELS.confirmed,
        tone: "verified",
        symbol: "✓",
      };
    case "suspected_override":
      return {
        label: STRUCTURE_STATUS_LABELS.suspected_override,
        tone: "caution",
        symbol: "▲",
      };
    case "registration_only":
      return {
        label: STRUCTURE_STATUS_LABELS.registration_only,
        tone: "info",
        symbol: "ℹ",
      };
    default:
      return {
        label: "Unavailable",
        tone: "excluded",
        symbol: "∅",
      };
  }
}

export function StructurePreview({
  sourceCompoundId,
  svgUrl,
  selection,
  compact = false,
}: StructurePreviewProps) {
  const statusBadge = getStructureStatusBadge(selection);
  const frameHeightClass = compact ? "h-36" : "h-52";

  return (
    <div className="space-y-2">
      <div className="flex flex-wrap items-center gap-1.5">
        <StatusBadge
          label={`Structure: ${statusBadge.label}`}
          tone={statusBadge.tone}
          symbol={statusBadge.symbol}
        />
        {selection.structure_disagreement_flag ? (
          <StatusBadge label="Reg vs. Suspected Disagreement" tone="caution" symbol="≠" />
        ) : null}
      </div>

      {selection.excluded_reason === "invalid_smiles" || svgUrl === null ? (
        <div
          role="img"
          aria-label={`Excluded invalid SMILES placeholder for ${sourceCompoundId}`}
          className={`flex ${frameHeightClass} w-full flex-col items-center justify-center rounded-lg border-2 border-dashed border-slate-500 bg-slate-100 px-4 text-center`}
        >
          <span className="font-mono text-xs font-bold uppercase tracking-wide text-slate-900">
            ∅ Invalid SMILES Excluded
          </span>
          <p className="mt-1 text-xs text-slate-800">
            {selection.excluded_reason === "invalid_smiles"
              ? `No 2D depiction generated (${selection.excluded_reason}).`
              : "Static 2D SVG unavailable."}
          </p>
        </div>
      ) : (
        <div
          className={`flex ${frameHeightClass} w-full items-center justify-center overflow-hidden rounded-lg border border-slate-300 bg-white p-2`}
        >
          <img
            src={svgUrl}
            alt={`2D chemical structure depiction for ${sourceCompoundId} (${selection.structure_source ?? "selected"} SMILES)`}
            className="max-h-full max-w-full object-contain"
            loading="lazy"
          />
        </div>
      )}
    </div>
  );
}
