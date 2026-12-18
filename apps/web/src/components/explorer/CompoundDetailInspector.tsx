import { type SyntheticEvent, useEffect, useRef } from "react";
import {
  type CompoundViewModel,
  formatEdgeCaseTag,
  sourceProvenanceFixture,
} from "../../data/moonshotEdge25";
import { ProtocolEvidencePanel } from "./ProtocolEvidencePanel";
import { StatusBadge } from "./StatusBadge";
import { StereoProvenancePanel } from "./StereoProvenancePanel";
import { StructurePreview } from "./StructurePreview";

interface CompoundDetailInspectorProps {
  readonly compound: CompoundViewModel | null;
  readonly totalCount: number;
  readonly onClose: () => void;
  readonly onSelectIndex: (nextCohortIndex: number) => void;
}

const FOCUSABLE_SELECTOR = [
  "a[href]",
  "button:not([disabled])",
  "input:not([disabled])",
  "select:not([disabled])",
  "textarea:not([disabled])",
  '[tabindex]:not([tabindex="-1"])',
].join(", ");

export function CompoundDetailInspector({
  compound,
  totalCount,
  onClose,
  onSelectIndex,
}: CompoundDetailInspectorProps) {
  const dialogRef = useRef<HTMLDialogElement>(null);
  const closeButtonRef = useRef<HTMLButtonElement>(null);
  const isOpen = compound !== null;
  const activeCohortIndex = compound?.cohortIndex ?? null;

  useEffect(() => {
    const dialog = dialogRef.current;
    if (!isOpen || dialog === null) {
      return;
    }

    if (!dialog.open) {
      dialog.showModal();
    }
    closeButtonRef.current?.focus();

    return () => {
      if (dialog.open) {
        dialog.close();
      }
    };
  }, [isOpen]);

  useEffect(() => {
    const dialog = dialogRef.current;
    if (!isOpen || activeCohortIndex === null || dialog === null) {
      return;
    }
    const active = document.activeElement;
    const isDisabledButton = active instanceof HTMLButtonElement && active.disabled;
    if (!(active instanceof Node) || !dialog.contains(active) || isDisabledButton) {
      closeButtonRef.current?.focus();
    }
  }, [isOpen, activeCohortIndex]);

  useEffect(() => {
    const dialog = dialogRef.current;
    if (!isOpen || dialog === null) {
      return;
    }

    function handleBackdropClick(event: MouseEvent) {
      if (event.target === dialog) {
        onClose();
      }
    }

    function handleTabTrap(event: KeyboardEvent) {
      if (event.key !== "Tab" || dialog === null) {
        return;
      }
      const focusable = Array.from(dialog.querySelectorAll<HTMLElement>(FOCUSABLE_SELECTOR));
      const first = focusable[0];
      const last = focusable[focusable.length - 1];
      if (!first || !last) {
        event.preventDefault();
        return;
      }
      if (event.shiftKey) {
        if (document.activeElement === first || !dialog.contains(document.activeElement)) {
          event.preventDefault();
          last.focus();
        }
      } else if (document.activeElement === last || !dialog.contains(document.activeElement)) {
        event.preventDefault();
        first.focus();
      }
    }

    dialog.addEventListener("click", handleBackdropClick);
    dialog.addEventListener("keydown", handleTabTrap);
    return () => {
      dialog.removeEventListener("click", handleBackdropClick);
      dialog.removeEventListener("keydown", handleTabTrap);
    };
  }, [isOpen, onClose]);

  function handleCancel(event: SyntheticEvent<HTMLDialogElement>) {
    event.preventDefault();
    onClose();
  }

  if (compound === null) {
    return null;
  }

  const { record, cohortIndex, resolvedTraces, limitations } = compound;
  const { identity, observed_structures: obs, observed_mechanism_flags: mech } = record;
  const selection = record.contract_evaluation.structure_selection;

  const activeWarheadFlags = [
    ["covalent_warhead_col28", mech.covalent_warhead_col28],
    ["covalent_warhead_col249", mech.covalent_warhead_col249],
    ["covalent_fragment", mech.covalent_fragment],
    ["acrylamide", mech.acrylamide],
    ["acrylamide_adduct", mech.acrylamide_adduct],
    ["chloroacetamide", mech.chloroacetamide],
    ["chloroacetamide_adduct", mech.chloroacetamide_adduct],
    ["vinylsulfonamide", mech.vinylsulfonamide],
    ["nitrile", mech.nitrile],
  ] as const;

  return (
    <dialog
      ref={dialogRef}
      aria-labelledby="inspector-dialog-title"
      onCancel={handleCancel}
      className="m-auto max-h-[92vh] w-[calc(100%-1rem)] max-w-5xl overflow-y-auto rounded-xl border-2 border-slate-900 bg-white p-0 text-slate-900 shadow-2xl backdrop:bg-slate-950/70"
    >
      {/* Sticky Inspector Header */}
      <div className="sticky top-0 z-10 flex flex-wrap items-center justify-between gap-3 border-b border-slate-300 bg-white px-4 py-3 sm:px-6">
        <div className="min-w-0">
          <div className="flex flex-wrap items-center gap-2">
            <span className="rounded bg-slate-900 px-2 py-0.5 font-mono text-xs font-bold text-white">
              #{String(cohortIndex).padStart(2, "0")} / {totalCount}
            </span>
            <h2
              id="inspector-dialog-title"
              className="font-mono text-base font-bold text-slate-950 sm:text-lg"
            >
              {identity.source_compound_id}
            </h2>
          </div>
          <p className="mt-0.5 font-mono text-xs text-slate-700">{identity.compound_id}</p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <button
            type="button"
            disabled={cohortIndex <= 1}
            onClick={() => onSelectIndex(cohortIndex - 1)}
            className="min-h-[44px] min-w-[44px] rounded-lg border border-slate-400 bg-white px-3 py-2 text-xs font-bold text-slate-900 hover:bg-slate-100 disabled:cursor-not-allowed disabled:opacity-40"
          >
            Previous
          </button>
          <button
            type="button"
            disabled={cohortIndex >= totalCount}
            onClick={() => onSelectIndex(cohortIndex + 1)}
            className="min-h-[44px] min-w-[44px] rounded-lg border border-slate-400 bg-white px-3 py-2 text-xs font-bold text-slate-900 hover:bg-slate-100 disabled:cursor-not-allowed disabled:opacity-40"
          >
            Next
          </button>
          <button
            ref={closeButtonRef}
            type="button"
            onClick={onClose}
            className="min-h-[44px] min-w-[44px] rounded-lg border border-slate-900 bg-slate-900 px-4 py-2 text-xs font-bold text-white hover:bg-slate-800"
          >
            Close Inspector
          </button>
        </div>
      </div>

      {/* Inspector Content */}
      <div className="space-y-6 p-4 sm:p-6">
        {/* Identity Separation & Tags */}
        <section
          aria-labelledby="identity-triplet-heading"
          className="rounded-lg border border-slate-300 bg-slate-50 p-4"
        >
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h3 id="identity-triplet-heading" className="text-sm font-bold text-slate-900">
              Identity Separation (D-06 / PC-08) &amp; Cohort Strata
            </h3>
            {compound.hasCanonicalCidMismatch ? (
              <StatusBadge label="source_compound_id ≠ canonical_cid" tone="info" symbol="≠" />
            ) : null}
          </div>

          <dl className="mt-3 grid grid-cols-1 gap-2 text-xs sm:grid-cols-3">
            <div className="rounded border border-slate-200 bg-white p-2.5">
              <dt className="font-semibold text-slate-700">Record Primary Key (compound_id)</dt>
              <dd className="mt-0.5 font-mono font-bold text-slate-900 break-all">
                {identity.compound_id}
              </dd>
            </div>
            <div className="rounded border border-slate-200 bg-white p-2.5">
              <dt className="font-semibold text-slate-700">
                Source-Native ID (source_compound_id)
              </dt>
              <dd className="mt-0.5 font-mono font-bold text-slate-900">
                {identity.source_compound_id}
              </dd>
            </div>
            <div className="rounded border border-slate-200 bg-white p-2.5">
              <dt className="font-semibold text-slate-700">Chemical Grouping (canonical_cid)</dt>
              <dd className="mt-0.5 font-mono font-bold text-slate-900">
                {identity.canonical_cid ?? "null"}
              </dd>
            </div>
          </dl>

          <div className="mt-3 flex flex-wrap gap-1.5">
            {record.edge_case_tags.map((tag) => (
              <StatusBadge key={tag} label={formatEdgeCaseTag(tag)} tone="neutral" />
            ))}
          </div>
        </section>

        {/* Structure Selection & Verbatim SMILES Comparison */}
        <section
          aria-labelledby="structure-comparison-heading"
          className="grid grid-cols-1 gap-4 rounded-lg border border-slate-300 bg-white p-4 lg:grid-cols-5"
        >
          <div className="lg:col-span-2">
            <h3 id="structure-comparison-heading" className="mb-2 text-sm font-bold text-slate-900">
              2D Depiction &amp; Selection Status
            </h3>
            <StructurePreview
              sourceCompoundId={identity.source_compound_id}
              svgUrl={compound.svgUrl}
              selection={selection}
            />
          </div>

          <div className="space-y-2.5 text-xs lg:col-span-3">
            <h4 className="text-sm font-bold text-slate-900">
              Verbatim Raw SMILES &amp; PC-09a Selection Rationale
            </h4>
            <dl className="space-y-2">
              <div className="rounded border border-slate-200 bg-slate-50 p-2.5">
                <dt className="font-semibold text-slate-700">structure_selection_rationale</dt>
                <dd className="mt-0.5 font-mono font-semibold text-slate-900">
                  {selection.structure_selection_rationale} (source:{" "}
                  {selection.structure_source ?? "none"})
                </dd>
              </div>
              <div className="rounded border border-slate-200 bg-slate-50 p-2.5">
                <dt className="font-semibold text-slate-700">registration_smiles_raw</dt>
                <dd className="mt-0.5 font-mono text-slate-900 break-all">
                  {obs.registration_smiles_raw ?? "Unavailable"}
                </dd>
              </div>
              <div className="rounded border border-slate-200 bg-slate-50 p-2.5">
                <dt className="font-semibold text-slate-700">
                  suspected_smiles_raw ({obs.why_suspected_smiles ?? "absent"})
                </dt>
                <dd className="mt-0.5 font-mono text-slate-900 break-all">
                  {obs.suspected_smiles_raw ?? "Unavailable (null)"}
                </dd>
              </div>
              <div className="rounded border border-slate-200 bg-slate-50 p-2.5">
                <dt className="font-semibold text-slate-700">InChIKey / Structure ID</dt>
                <dd className="mt-0.5 font-mono text-slate-900">
                  {obs.inchikey_raw ?? "Unavailable"} · structure_id:{" "}
                  {obs.structure_id_raw ?? "Unavailable"}
                </dd>
              </div>
            </dl>
          </div>
        </section>

        {/* Separated Protocol Evidence */}
        <ProtocolEvidencePanel compound={compound} />

        {/* Stereochemistry & D-10a Chiral Provenance */}
        <StereoProvenancePanel
          effectiveStereoStatus={record.contract_evaluation.effective_stereo_status}
          excludedReason={selection.excluded_reason}
          chiralProvenance={record.observed_chiral_provenance}
        />

        {/* Mechanism Flags & Cross-Source Contradictions */}
        <section
          aria-labelledby="mechanism-flags-heading"
          className="rounded-lg border border-slate-300 bg-slate-50 p-4"
        >
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h3 id="mechanism-flags-heading" className="text-sm font-bold text-slate-900">
              Mechanism Flags &amp; Cross-Source Contradiction Audit
            </h3>
            {compound.hasCovalentVsAsapContradiction ? (
              <StatusBadge
                label="PostEra Covalent Flag vs. ASAP Non-Covalent Contradiction"
                tone="danger"
                symbol="!"
              />
            ) : null}
          </div>

          <dl className="mt-3 grid grid-cols-1 gap-2 text-xs sm:grid-cols-3">
            <div className="rounded border border-slate-200 bg-white p-2.5">
              <dt className="font-semibold text-slate-700">covalent_linkage_status_from_csv</dt>
              <dd className="mt-0.5 font-mono font-bold text-slate-900">
                {mech.covalent_linkage_status_from_csv}
              </dd>
            </div>
            <div className="rounded border border-slate-200 bg-white p-2.5">
              <dt className="font-semibold text-slate-700">present_in_asap_cdd_noncovalent</dt>
              <dd className="mt-0.5 font-mono font-bold text-slate-900">
                {String(mech.present_in_asap_cdd_noncovalent)}
              </dd>
            </div>
            <div className="rounded border border-slate-200 bg-white p-2.5">
              <dt className="font-semibold text-slate-700">Crystallographic Bond Confirmation</dt>
              <dd className="mt-0.5 text-slate-800">
                Unavailable from CSV alone (deferred to T06).
              </dd>
            </div>
          </dl>

          <dl className="mt-3 grid grid-cols-2 gap-2 text-xs sm:grid-cols-3">
            {activeWarheadFlags.map(([flagName, flagValue]) => (
              <div key={flagName} className="rounded border border-slate-200 bg-white p-2">
                <dt className="font-mono text-[11px] text-slate-700">{flagName}</dt>
                <dd className="mt-0.5 font-mono font-semibold text-slate-900">
                  {flagValue ?? "null"}
                </dd>
              </div>
            ))}
          </dl>
        </section>

        {/* Source Trace & Pinned Provenance */}
        <section
          aria-labelledby="source-trace-heading"
          className="rounded-lg border border-slate-300 bg-white p-4"
        >
          <h3 id="source-trace-heading" className="text-sm font-bold text-slate-900">
            Pinned Source File &amp; Row Traceability
          </h3>
          <p className="mt-1 text-xs text-slate-700">
            {sourceProvenanceFixture.upstream_checksum_policy.notes}
          </p>
          <div className="mt-3 overflow-x-auto">
            <table className="min-w-full border-collapse text-left text-xs">
              <thead>
                <tr className="border-b border-slate-300 bg-slate-100 text-slate-900">
                  <th className="px-3 py-2 font-bold">Filename</th>
                  <th className="px-3 py-2 font-bold">Row / Record</th>
                  <th className="px-3 py-2 font-bold">Key</th>
                  <th className="px-3 py-2 font-bold">Pinned Commit SHA &amp; License</th>
                  <th className="px-3 py-2 font-bold">File SHA-256</th>
                </tr>
              </thead>
              <tbody>
                {resolvedTraces.map((trace, idx) => (
                  <tr
                    key={`${trace.filename}-${trace.csv_data_row_index ?? trace.json_record_index ?? idx}`}
                    className="border-b border-slate-200 align-top text-slate-900"
                  >
                    <td className="px-3 py-2 font-mono">{trace.filename}</td>
                    <td className="px-3 py-2 font-mono">
                      {trace.csv_data_row_index !== undefined
                        ? `csv row ${trace.csv_data_row_index}`
                        : trace.json_record_index !== undefined
                          ? `json idx ${trace.json_record_index}`
                          : "Unavailable"}
                    </td>
                    <td className="px-3 py-2 font-mono">
                      {trace.key_column}={trace.key_value}
                    </td>
                    <td className="px-3 py-2 font-mono text-[11px] break-all">
                      {trace.gitCommitSha ?? "Unavailable"} ({trace.licenseSpdx ?? "?"})
                    </td>
                    <td className="px-3 py-2 font-mono text-[11px] break-all">
                      {trace.fileSha256 ?? "Unavailable"}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>

        {/* Record-Level Limitations */}
        <section
          aria-labelledby="limitations-heading"
          className="rounded-lg border border-slate-300 bg-slate-50 p-4"
        >
          <h3 id="limitations-heading" className="text-sm font-bold text-slate-900">
            Record-Level Epistemic Limitations
          </h3>
          <ul className="mt-2 list-disc space-y-1 pl-5 text-xs leading-relaxed text-slate-900">
            {limitations.map((note) => (
              <li key={note}>{note}</li>
            ))}
          </ul>
        </section>
      </div>
    </dialog>
  );
}
