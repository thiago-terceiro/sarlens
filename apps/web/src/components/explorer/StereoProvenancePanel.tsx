import {
  type EffectiveStereoStatus,
  type ObservedChiralProvenance,
  STEREO_STATUS_LABELS,
  describeChiralSeparationState,
} from "../../data/moonshotEdge25";
import { type BadgeTone, StatusBadge } from "./StatusBadge";

interface StereoProvenancePanelProps {
  readonly effectiveStereoStatus: EffectiveStereoStatus | null;
  readonly excludedReason: string | null;
  readonly chiralProvenance: ObservedChiralProvenance;
  readonly compact?: boolean;
}

function getStereoBadgeSpec(
  status: EffectiveStereoStatus | null,
  excludedReason: string | null,
): {
  readonly label: string;
  readonly tone: BadgeTone;
  readonly symbol: string;
} {
  if (status === null) {
    return {
      label:
        excludedReason === "invalid_smiles"
          ? "Unavailable (excluded: invalid_smiles)"
          : "Unavailable",
      tone: "excluded",
      symbol: "∅",
    };
  }
  switch (status) {
    case "achiral":
      return { label: STEREO_STATUS_LABELS.achiral, tone: "neutral", symbol: "○" };
    case "defined_single_isomer":
      return { label: STEREO_STATUS_LABELS.defined_single_isomer, tone: "verified", symbol: "✓" };
    case "known_relative_stereo":
      return { label: STEREO_STATUS_LABELS.known_relative_stereo, tone: "info", symbol: "&1" };
    case "unknown_absolute_stereo":
      return {
        label: STEREO_STATUS_LABELS.unknown_absolute_stereo,
        tone: "caution",
        symbol: "or1",
      };
    case "unresolved_mixture_racemate":
      return {
        label: STEREO_STATUS_LABELS.unresolved_mixture_racemate,
        tone: "caution",
        symbol: "±",
      };
  }
}

export function StereoProvenancePanel({
  effectiveStereoStatus,
  excludedReason,
  chiralProvenance,
  compact = false,
}: StereoProvenancePanelProps) {
  const stereoBadge = getStereoBadgeSpec(effectiveStereoStatus, excludedReason);
  const chiralState = describeChiralSeparationState(chiralProvenance.chiral_separation_performed);

  if (compact) {
    return (
      <div className="flex flex-wrap items-center gap-1.5">
        <StatusBadge
          label={`Stereo: ${stereoBadge.label}`}
          tone={stereoBadge.tone}
          symbol={stereoBadge.symbol}
        />
        <StatusBadge
          label={`Chiral sep: ${chiralState.shortLabel}`}
          tone={chiralState.tone}
          symbol={
            chiralState.stateCode === "null" ? "?" : chiralState.stateCode === "true" ? "✓" : "✕"
          }
        />
      </div>
    );
  }

  return (
    <section
      aria-labelledby="stereo-provenance-heading"
      className="rounded-lg border border-slate-300 bg-slate-50 p-4"
    >
      <h3 id="stereo-provenance-heading" className="text-sm font-bold text-slate-900">
        Stereochemistry &amp; D-10a Chiral-Separation Provenance
      </h3>

      <div className="mt-3 flex flex-wrap items-center gap-2">
        <StatusBadge
          label={`Stereo: ${stereoBadge.label}`}
          tone={stereoBadge.tone}
          symbol={stereoBadge.symbol}
        />
        <StatusBadge
          label={`Chiral separation: ${chiralState.shortLabel}`}
          tone={chiralState.tone}
          symbol={
            chiralState.stateCode === "null" ? "?" : chiralState.stateCode === "true" ? "✓" : "✕"
          }
        />
        <StatusBadge
          label={`Confidence: ${chiralProvenance.chiral_provenance_confidence}`}
          tone={chiralProvenance.chiral_provenance_confidence === "none" ? "caution" : "verified"}
          symbol="ℹ"
        />
      </div>

      <p className="mt-2 text-xs leading-relaxed text-slate-800">{chiralState.detailLabel}</p>

      <dl className="mt-3 grid grid-cols-1 gap-2 text-xs sm:grid-cols-2">
        <div className="rounded border border-slate-200 bg-white p-2.5">
          <dt className="font-semibold text-slate-700">chiral_separation_performed</dt>
          <dd
            data-testid="chiral-separation-performed-value"
            className="mt-0.5 font-mono font-semibold text-slate-900"
          >
            {chiralProvenance.chiral_separation_performed === null
              ? "null (unknown / unrecorded)"
              : String(chiralProvenance.chiral_separation_performed)}
          </dd>
        </div>
        <div className="rounded border border-slate-200 bg-white p-2.5">
          <dt className="font-semibold text-slate-700">Batch ID / Fraction Label Available</dt>
          <dd className="mt-0.5 font-mono text-slate-900">
            batch_id={String(chiralProvenance.chiral_separation_batch_id_available)} · fraction=
            {String(chiralProvenance.enantiomer_fraction_label_available)}
          </dd>
        </div>
        <div className="rounded border border-slate-200 bg-white p-2.5">
          <dt className="font-semibold text-slate-700">eligible_for_chirality_cliff_unknown_abs</dt>
          <dd className="mt-0.5 font-mono text-slate-900">
            {String(chiralProvenance.eligible_for_chirality_cliff_unknown_abs)}
          </dd>
        </div>
        <div className="rounded border border-slate-200 bg-white p-2.5">
          <dt className="font-semibold text-slate-700">CDD ID / Observed Batch Numbers</dt>
          <dd className="mt-0.5 font-mono text-slate-900">
            {chiralProvenance.cdd_id ?? "Unavailable"} · batches:{" "}
            {chiralProvenance.batch_numbers.length > 0
              ? chiralProvenance.batch_numbers.join(", ")
              : "None"}
          </dd>
        </div>
      </dl>

      <p className="mt-3 rounded border border-slate-200 bg-white p-2.5 text-xs leading-relaxed text-slate-800">
        <span className="font-semibold text-slate-900">Evidence Note: </span>
        {chiralProvenance.evidence_note}
      </p>
    </section>
  );
}
