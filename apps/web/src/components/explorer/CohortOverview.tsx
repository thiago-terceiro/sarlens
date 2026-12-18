import { useState } from "react";
import {
  ALL_COHORT_COMPOUNDS,
  type CompoundViewModel,
  DEFAULT_FILTER_STATE,
  type ExplorerFilterState,
  type ProtocolFilter,
  type QuickFlagFilter,
  STEREO_STATUS_LABELS,
  type StereoFilter,
  edge25Fixture,
  filterCompounds,
  formatEdgeCaseTag,
  getAllUniqueEdgeCaseTags,
} from "../../data/moonshotEdge25";
import { ProtocolEvidencePanel } from "./ProtocolEvidencePanel";
import { StatusBadge } from "./StatusBadge";
import { StereoProvenancePanel } from "./StereoProvenancePanel";
import { StructurePreview } from "./StructurePreview";

interface CohortOverviewProps {
  readonly selectedCompoundId: string | null;
  readonly onInspectCompound: (compoundId: string, triggerElement: HTMLButtonElement) => void;
}

const QUICK_FLAGS: readonly { readonly id: QuickFlagFilter; readonly label: string }[] = [
  { id: "cid_mismatch", label: "CID Mismatch (7)" },
  { id: "suspected_override", label: "Suspected Override (6)" },
  { id: "censored", label: "Censored Bounds" },
  { id: "conflict", label: "Replicate Conflict" },
  { id: "unconvertible", label: "Unconvertible Text" },
  { id: "covalent_contradiction", label: "Covalent Contradiction" },
];

const UNIQUE_TAGS = getAllUniqueEdgeCaseTags();

export function CohortOverview({ selectedCompoundId, onInspectCompound }: CohortOverviewProps) {
  const [filter, setFilter] = useState<ExplorerFilterState>(DEFAULT_FILTER_STATE);
  const [showAuditSummary, setShowAuditSummary] = useState<boolean>(false);

  const filteredCompounds: readonly CompoundViewModel[] = filterCompounds(
    ALL_COHORT_COMPOUNDS,
    filter,
  );
  const mainAudit = edge25Fixture.dataset_audit_summary["covid_submissions_all_info.csv"];
  const suspAudit = edge25Fixture.dataset_audit_summary["suspected_SMILES.csv"];
  const solAudit = edge25Fixture.dataset_audit_summary["lib/scr/solubility_data.json"];
  const asapAudit =
    edge25Fixture.dataset_audit_summary["cdd_noncovalent_dates_2023_10_18_filt.csv"];

  function toggleQuickFlag(flag: QuickFlagFilter) {
    setFilter((prev) => {
      const exists = prev.quickFlags.includes(flag);
      return {
        ...prev,
        quickFlags: exists
          ? prev.quickFlags.filter((item) => item !== flag)
          : [...prev.quickFlags, flag],
      };
    });
  }

  return (
    <div className="space-y-6">
      {/* Non-representative edge-case disclaimer */}
      <section
        aria-labelledby="cohort-disclaimer-heading"
        className="rounded-xl border-2 border-amber-700 bg-amber-50 p-4 sm:p-5"
      >
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div className="space-y-1.5">
            <div className="flex flex-wrap items-center gap-2">
              <StatusBadge
                label="Non-Representative 25-Compound Edge-Case Cohort"
                tone="caution"
                symbol="▲"
              />
              <StatusBadge label="extrapolation_prohibited: true" tone="neutral" symbol="ℹ" />
            </div>
            <h2 id="cohort-disclaimer-heading" className="text-base font-bold text-slate-950">
              Deterministic Stratified Test Cohort — Not the Full COVID Moonshot Dataset
            </h2>
            <p className="max-w-4xl text-sm leading-relaxed text-slate-900">
              {edge25Fixture.sampling_methodology.notes}
            </p>
          </div>
          <button
            type="button"
            aria-expanded={showAuditSummary}
            onClick={() => setShowAuditSummary((prev) => !prev)}
            className="min-h-[44px] min-w-[44px] rounded-lg border border-slate-700 bg-white px-4 py-2 text-xs font-bold text-slate-950 hover:bg-slate-100"
          >
            {showAuditSummary
              ? "Hide Full-Dataset Audit Context"
              : "Show Full-Dataset Audit Context"}
          </button>
        </div>

        {showAuditSummary ? (
          <div className="mt-4 rounded-lg border border-slate-300 bg-white p-4">
            <h3 className="text-xs font-bold uppercase tracking-wide text-slate-800">
              Full-Dataset Empirical Audit Summary (Kept Separate from 25-Compound Cohort Counts)
            </h3>
            <dl className="mt-3 grid grid-cols-1 gap-3 text-xs sm:grid-cols-2 lg:grid-cols-4">
              <div className="rounded border border-slate-200 bg-slate-50 p-3">
                <dt className="font-semibold text-slate-700">Main CSV Rows / Unique CIDs</dt>
                <dd className="mt-1 font-mono font-bold text-slate-900">
                  {mainAudit.total_data_rows.toLocaleString()} /{" "}
                  {mainAudit.unique_cids.toLocaleString()}
                </dd>
              </div>
              <div className="rounded border border-slate-200 bg-slate-50 p-3">
                <dt className="font-semibold text-slate-700">
                  Fluorescence / RapidFire / Dual CIDs
                </dt>
                <dd className="mt-1 font-mono font-bold text-slate-900">
                  {mainAudit.f_avg_ic50_nonempty_rows.toLocaleString()} /{" "}
                  {mainAudit.r_avg_ic50_nonempty_rows.toLocaleString()} /{" "}
                  {mainAudit.dual_f_and_r_ic50_cids.toLocaleString()}
                </dd>
              </div>
              <div className="rounded border border-slate-200 bg-slate-50 p-3">
                <dt className="font-semibold text-slate-700">
                  Chiral Batch/Fraction Provenance Rows
                </dt>
                <dd className="mt-1 font-mono font-bold text-slate-900">
                  {suspAudit.chiral_separation_batch_fraction_provenance_rows} (0 structured rows)
                </dd>
              </div>
              <div className="rounded border border-slate-200 bg-slate-50 p-3">
                <dt className="font-semibold text-slate-700">
                  Solubility JSON / ASAP-Covalent Overlap
                </dt>
                <dd className="mt-1 font-mono font-bold text-slate-900">
                  {solAudit.total_records.toLocaleString()} recs /{" "}
                  {asapAudit.overlap_with_postera_covalent_warhead_flags} overlap IDs
                </dd>
              </div>
            </dl>
          </div>
        ) : null}
      </section>

      {/* Local Search & Filtering */}
      <section
        aria-labelledby="filter-controls-heading"
        className="rounded-xl border border-slate-300 bg-white p-4 shadow-xs sm:p-5"
      >
        <div className="flex flex-wrap items-center justify-between gap-3">
          <h2 id="filter-controls-heading" className="text-base font-bold text-slate-900">
            Local Cohort Search &amp; Edge-Case Filters
          </h2>
          <p aria-live="polite" className="font-mono text-xs font-semibold text-slate-900">
            Showing {filteredCompounds.length} of {ALL_COHORT_COMPOUNDS.length} audited compounds
          </p>
        </div>

        <div className="mt-4 grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-4">
          <div>
            <label htmlFor="compound-search" className="block text-xs font-bold text-slate-800">
              Search ID, InChIKey, or Tag
            </label>
            <input
              id="compound-search"
              type="search"
              value={filter.query}
              onChange={(event) => setFilter((prev) => ({ ...prev, query: event.target.value }))}
              placeholder="e.g. JON-UIO, LON-WEI, #12"
              className="mt-1 min-h-[44px] w-full rounded-lg border border-slate-400 bg-white px-3 text-sm text-slate-900 placeholder:text-slate-600"
            />
          </div>

          <div>
            <label htmlFor="tag-filter" className="block text-xs font-bold text-slate-800">
              Edge-Case Tag
            </label>
            <select
              id="tag-filter"
              value={filter.tag}
              onChange={(event) => setFilter((prev) => ({ ...prev, tag: event.target.value }))}
              className="mt-1 min-h-[44px] w-full rounded-lg border border-slate-400 bg-white px-3 text-sm text-slate-900"
            >
              <option value="all">All edge-case tags ({UNIQUE_TAGS.length})</option>
              {UNIQUE_TAGS.map((tag) => (
                <option key={tag} value={tag}>
                  {formatEdgeCaseTag(tag)}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label htmlFor="protocol-filter" className="block text-xs font-bold text-slate-800">
              Protocol Availability
            </label>
            <select
              id="protocol-filter"
              value={filter.protocol}
              onChange={(event) =>
                setFilter((prev) => ({
                  ...prev,
                  protocol: event.target.value as ProtocolFilter,
                }))
              }
              className="mt-1 min-h-[44px] w-full rounded-lg border border-slate-400 bg-white px-3 text-sm text-slate-900"
            >
              <option value="all">All protocols (25)</option>
              <option value="dual">Both Fluorescence &amp; RapidFire (15)</option>
              <option value="fluorescence">Has Fluorescence evidence</option>
              <option value="rapidfire">Has RapidFire evidence</option>
              <option value="nephelometry">Has Nephelometry 20/100 µM</option>
            </select>
          </div>

          <div>
            <label htmlFor="stereo-filter" className="block text-xs font-bold text-slate-800">
              Stereochemistry Status
            </label>
            <select
              id="stereo-filter"
              value={filter.stereo}
              onChange={(event) =>
                setFilter((prev) => ({
                  ...prev,
                  stereo: event.target.value as StereoFilter,
                }))
              }
              className="mt-1 min-h-[44px] w-full rounded-lg border border-slate-400 bg-white px-3 text-sm text-slate-900"
            >
              <option value="all">All stereo statuses (25)</option>
              <option value="achiral">{STEREO_STATUS_LABELS.achiral}</option>
              <option value="defined_single_isomer">
                {STEREO_STATUS_LABELS.defined_single_isomer}
              </option>
              <option value="known_relative_stereo">
                {STEREO_STATUS_LABELS.known_relative_stereo}
              </option>
              <option value="unknown_absolute_stereo">
                {STEREO_STATUS_LABELS.unknown_absolute_stereo}
              </option>
              <option value="unresolved_mixture_racemate">
                {STEREO_STATUS_LABELS.unresolved_mixture_racemate}
              </option>
              <option value="excluded_invalid">Excluded (invalid_smiles)</option>
            </select>
          </div>
        </div>

        <div className="mt-4 flex flex-wrap items-center gap-2">
          {QUICK_FLAGS.map((item) => {
            const active = filter.quickFlags.includes(item.id);
            return (
              <button
                key={item.id}
                type="button"
                aria-pressed={active}
                onClick={() => toggleQuickFlag(item.id)}
                className={`min-h-[44px] rounded-lg border px-3 py-2 text-xs font-bold transition-colors ${
                  active
                    ? "border-slate-950 bg-slate-900 text-white"
                    : "border-slate-400 bg-slate-50 text-slate-900 hover:bg-slate-200"
                }`}
              >
                {item.label}
              </button>
            );
          })}
          <button
            type="button"
            onClick={() => setFilter(DEFAULT_FILTER_STATE)}
            className="min-h-[44px] rounded-lg border border-slate-400 bg-white px-3 py-2 text-xs font-bold text-slate-900 hover:bg-slate-100"
          >
            Reset Filters
          </button>
        </div>
      </section>

      {/* Compound Grid */}
      {filteredCompounds.length === 0 ? (
        <section className="rounded-xl border border-slate-300 bg-white p-8 text-center">
          <h3 className="text-base font-bold text-slate-900">
            No cohort compounds match the active filters
          </h3>
          <p className="mt-2 text-sm text-slate-700">
            Clear or adjust the search query, protocol, or edge-case filters to view the 25 audited
            compounds.
          </p>
          <button
            type="button"
            onClick={() => setFilter(DEFAULT_FILTER_STATE)}
            className="mt-4 min-h-[44px] rounded-lg border border-slate-900 bg-slate-900 px-4 py-2 text-sm font-bold text-white hover:bg-slate-800"
          >
            Reset All Filters
          </button>
        </section>
      ) : (
        <section aria-label="25 Audited Moonshot Compounds">
          <ul className="grid grid-cols-1 gap-4 lg:grid-cols-2">
            {filteredCompounds.map((compound) => {
              const {
                identity,
                edge_case_tags: tags,
                contract_evaluation: evalBlock,
              } = compound.record;
              const isSelected = selectedCompoundId === identity.compound_id;

              return (
                <li
                  key={identity.compound_id}
                  data-testid={`compound-card-${identity.source_compound_id}`}
                  className={`flex flex-col justify-between rounded-xl border bg-white p-4 shadow-xs ${
                    isSelected ? "border-2 border-slate-950" : "border-slate-300"
                  }`}
                >
                  <div className="space-y-3">
                    {/* Identity Header */}
                    <div className="flex flex-wrap items-start justify-between gap-2 border-b border-slate-200 pb-3">
                      <div className="min-w-0 space-y-1">
                        <div className="flex flex-wrap items-center gap-2">
                          <span className="rounded bg-slate-900 px-2 py-0.5 font-mono text-xs font-bold text-white">
                            #{String(compound.cohortIndex).padStart(2, "0")}
                          </span>
                          <h3 className="font-mono text-sm font-bold text-slate-950">
                            {identity.source_compound_id}
                          </h3>
                          {compound.hasCanonicalCidMismatch ? (
                            <StatusBadge label="CID ≠ source ID" tone="info" symbol="≠" />
                          ) : null}
                        </div>
                        <dl className="space-y-0.5 text-xs">
                          <div>
                            <dt className="inline font-semibold text-slate-700">Record ID: </dt>
                            <dd className="inline font-mono text-slate-900 break-all">
                              {identity.compound_id}
                            </dd>
                          </div>
                          <div>
                            <dt className="inline font-semibold text-slate-700">canonical_cid: </dt>
                            <dd className="inline font-mono text-slate-900">
                              {identity.canonical_cid ?? "null"}
                            </dd>
                          </div>
                        </dl>
                      </div>

                      <button
                        type="button"
                        onClick={(event) =>
                          onInspectCompound(identity.compound_id, event.currentTarget)
                        }
                        className="min-h-[44px] min-w-[44px] rounded-lg border border-slate-900 bg-slate-900 px-3.5 py-2 text-xs font-bold text-white hover:bg-slate-800"
                      >
                        Inspect #{String(compound.cohortIndex).padStart(2, "0")}{" "}
                        {identity.source_compound_id}
                      </button>
                    </div>

                    {/* Structure Preview */}
                    <StructurePreview
                      sourceCompoundId={identity.source_compound_id}
                      svgUrl={compound.svgUrl}
                      selection={evalBlock.structure_selection}
                      compact
                    />

                    {/* Inclusion Tags */}
                    <div className="flex flex-wrap gap-1.5">
                      {tags.map((tag) => (
                        <StatusBadge key={tag} label={formatEdgeCaseTag(tag)} tone="neutral" />
                      ))}
                      {compound.hasCovalentVsAsapContradiction ? (
                        <StatusBadge
                          label="Cross-source mechanism contradiction"
                          tone="danger"
                          symbol="!"
                        />
                      ) : null}
                    </div>

                    {/* Separated Fluorescence & RapidFire Summaries */}
                    <ProtocolEvidencePanel compound={compound} compact />

                    {/* Stereo & D-10a Chiral Provenance */}
                    <StereoProvenancePanel
                      effectiveStereoStatus={evalBlock.effective_stereo_status}
                      excludedReason={evalBlock.structure_selection.excluded_reason}
                      chiralProvenance={compound.record.observed_chiral_provenance}
                      compact
                    />
                  </div>
                </li>
              );
            })}
          </ul>
        </section>
      )}
    </div>
  );
}
