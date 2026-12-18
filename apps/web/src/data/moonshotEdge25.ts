import edge25Raw from "../../../../etl/fixtures/moonshot_edge_25.json";
import provenanceRaw from "../../../../etl/fixtures/moonshot_source_provenance.json";
import { getStructureSvgUrl } from "./structureSvgs";

export type EffectiveStereoStatus =
  | "achiral"
  | "defined_single_isomer"
  | "known_relative_stereo"
  | "unknown_absolute_stereo"
  | "unresolved_mixture_racemate";

export type StructureIdentityStatus = "confirmed" | "suspected_override" | "registration_only";

export type ChiralProvenanceConfidence =
  | "verified_experimental"
  | "curated_metadata"
  | "unverified"
  | "none";

export interface CompoundIdentity {
  readonly campaign_id: string;
  readonly campaign_slug: string;
  readonly source_compound_id: string;
  readonly compound_id: string;
  readonly canonical_cid: string | null;
  readonly identity_scheme: string;
}

export interface SourceTracePointer {
  readonly source_id: string;
  readonly filename: string;
  readonly csv_data_row_index?: number;
  readonly json_record_index?: number;
  readonly key_column: string;
  readonly key_value: string;
}

export interface ObservedStructures {
  readonly main_csv_smiles_raw: string;
  readonly registration_smiles_raw: string | null;
  readonly suspected_smiles_raw: string | null;
  readonly shipment_smiles_raw: string | null;
  readonly why_suspected_smiles: string | null;
  readonly inchikey_raw: string | null;
  readonly structure_id_raw: string | null;
}

export interface ObservedChiralProvenance {
  readonly batch_numbers: readonly string[];
  readonly batch_ids: readonly string[];
  readonly cdd_id: string | null;
  readonly chiral_separation_performed: boolean | null;
  readonly chiral_separation_batch_id_available: boolean;
  readonly enantiomer_fraction_label_available: boolean;
  readonly chiral_provenance_confidence: ChiralProvenanceConfidence;
  readonly eligible_for_chirality_cliff_unknown_abs: boolean;
  readonly evidence_note: string;
}

export interface ObservedMechanismFlags {
  readonly covalent_fragment: string | null;
  readonly covalent_warhead_col28: string | null;
  readonly covalent_warhead_col249: string | null;
  readonly acrylamide: string | null;
  readonly acrylamide_adduct: string | null;
  readonly chloroacetamide: string | null;
  readonly chloroacetamide_adduct: string | null;
  readonly vinylsulfonamide: string | null;
  readonly nitrile: string | null;
  readonly present_in_asap_cdd_noncovalent: boolean;
  readonly covalent_linkage_status_from_csv: string;
}

export interface WeizmannRow {
  readonly csv_data_row_index: number;
  readonly weizmann_ic50_uM_raw: string | null;
  readonly weizmann_avg_ic50_uM_raw: string | null;
  readonly weizmann_avg_pic50_raw: string | null;
}

export interface AsapNoncovalentRow {
  readonly csv_data_row_index: number;
  readonly ic50_uM_raw: string;
  readonly semiquant_raw: string;
  readonly hill_slope_raw: string | null;
  readonly cdd_curve_class_raw: string | null;
}

export interface SolubilityRecord {
  readonly json_record_index: number;
  readonly cdd_record_id: number;
  readonly molecule: number;
  readonly batch: number;
  readonly run: number;
  readonly test_concentration_uM: number;
  readonly readout_555388_value: number;
  readonly readout_555388_note: string | null;
  readonly qualitative_554989_value: string | null;
}

export interface ObservedRawMeasurements {
  readonly moonshot_fluorescence_mpro: {
    readonly main_csv_f_avg_ic50_raw: number | null;
    readonly main_csv_f_avg_pic50_raw: number | null;
    readonly main_csv_f_curve_ic50_raw: string | null;
    readonly suspected_csv_weizmann_rows: readonly WeizmannRow[];
    readonly asap_noncovalent_rows: readonly AsapNoncovalentRow[];
  };
  readonly moonshot_rapidfire_mpro: {
    readonly main_csv_r_avg_ic50_raw: number | null;
    readonly main_csv_r_curve_ic50_raw: string | null;
    readonly r_curve_ic50_parsed_list: readonly number[];
  };
  readonly nephelometry_solubility: {
    readonly main_csv_rel_sol_20_uM_raw: number | null;
    readonly main_csv_rel_sol_100_uM_raw: number | null;
    readonly cdd_mol_id: string | null;
    readonly solubility_data_json_records: readonly SolubilityRecord[];
  };
  readonly counter_and_biophysical: {
    readonly trypsin_ic50_raw: string | null;
    readonly nmr_std_ratio_raw: string | null;
  };
}

export interface StructureSelection {
  readonly excluded_reason: string | null;
  readonly selected_smiles_raw: string | null;
  readonly registration_smiles_raw: string | null;
  readonly suspected_smiles_raw: string | null;
  readonly structure_source: "suspected" | "registration" | null;
  readonly structure_identity_status: StructureIdentityStatus | null;
  readonly structure_disagreement_flag: boolean;
  readonly structure_selection_rationale: string;
}

export interface DerivedActivityValue {
  readonly derived_activity_type: "pIC50" | "pKD";
  readonly derived_value: number;
  readonly derived_qualifier: "=" | "<" | ">";
  readonly is_censored: boolean;
  readonly conversion_formula: string;
  readonly raw_value: number;
  readonly raw_units: string;
  readonly raw_qualifier: string;
}

export interface ReplicateSummary {
  readonly summary_status:
    | "uncensored_median"
    | "censored_upper_bound"
    | "censored_lower_bound"
    | "conflicting_censored_bounds";
  readonly derived_value: number | null;
  readonly derived_qualifier: "=" | "<" | ">" | "unknown";
  readonly n_total_replicates: number;
  readonly n_uncensored_replicates: number;
  readonly replicate_conflict_flag: boolean;
  readonly replicate_spread_log10: number | null;
  readonly eligible_for_default_sali_mmp: boolean;
  readonly source_measurement_ids: readonly string[];
}

export interface AsapNoncovalentDerived {
  readonly csv_data_row_index: number;
  readonly semiquant_raw: string;
  readonly converted: DerivedActivityValue;
}

export interface ContractEvaluation {
  readonly structure_selection: StructureSelection;
  readonly effective_stereo_status: EffectiveStereoStatus | null;
  readonly main_f_avg_derived: DerivedActivityValue | null;
  readonly fluorescence_weizmann_replicate_summary: ReplicateSummary | null;
  readonly rapidfire_replicate_summary: ReplicateSummary | null;
  readonly asap_noncovalent_derived: readonly AsapNoncovalentDerived[];
}

export interface RawCompoundRecord {
  readonly identity: CompoundIdentity;
  readonly edge_case_tags: readonly string[];
  readonly source_trace: readonly SourceTracePointer[];
  readonly observed_structures: ObservedStructures;
  readonly observed_chiral_provenance: ObservedChiralProvenance;
  readonly observed_mechanism_flags: ObservedMechanismFlags;
  readonly observed_raw_measurements: ObservedRawMeasurements;
  readonly contract_evaluation: ContractEvaluation;
}

export interface DatasetAuditSummary {
  readonly "covid_submissions_all_info.csv": {
    readonly total_columns: number;
    readonly duplicate_column_names: readonly string[];
    readonly total_data_rows: number;
    readonly unique_cids: number;
    readonly duplicate_cids_count: number;
    readonly invalid_smiles_count: number;
    readonly f_avg_ic50_nonempty_rows: number;
    readonly r_avg_ic50_nonempty_rows: number;
    readonly f_curve_ic50_nonempty_rows: number;
    readonly r_curve_ic50_nonempty_rows: number;
    readonly dual_f_and_r_ic50_cids: number;
    readonly r_curve_conflicts_gt_0_5_log10: number;
    readonly f_curve_conflicts_gt_0_5_log10: number;
    readonly relative_solubility_at_20_uM_nonempty: number;
    readonly relative_solubility_at_100_uM_nonempty: number;
    readonly trypsin_ic50_nonempty: number;
    readonly nmr_std_ratio_nonempty: number;
    readonly structure_id_nonempty: number;
  };
  readonly "suspected_SMILES.csv": {
    readonly total_data_rows: number;
    readonly unique_batch_ids: number;
    readonly duplicate_batch_id_count: number;
    readonly diverge_canonical_isomeric: number;
    readonly diverge_canonical_connectivity: number;
    readonly weizmann_fluorescence_replicate_conflicts_gt_0_5_log10: number;
    readonly chiral_separation_batch_fraction_provenance_rows: number;
  };
  readonly "lib/scr/solubility_data.json": {
    readonly total_records: number;
    readonly unique_cdd_molecules: number;
    readonly records_at_20_uM: number;
    readonly records_at_100_uM: number;
    readonly overlap_with_main_csv_cdd_mol_id: number;
  };
  readonly "cdd_noncovalent_dates_2023_10_18_filt.csv": {
    readonly total_data_rows: number;
    readonly unique_canonical_postera_ids: number;
    readonly overlap_with_postera_covalent_warhead_flags: number;
  };
  readonly "cdd_achiral_enantiopure_dates_2023_10_18_filt.csv": {
    readonly total_data_rows: number;
    readonly unique_canonical_postera_ids: number;
  };
}

export interface Edge25Fixture {
  readonly schema_version: string;
  readonly ticket_id: string;
  readonly provenance_ref: {
    readonly provenance_file: string;
    readonly postera_commit_sha: string;
    readonly asap_commit_sha: string;
    readonly file_sha256_by_filename: Readonly<Record<string, string>>;
  };
  readonly sampling_methodology: {
    readonly design: string;
    readonly sample_size: number;
    readonly extrapolation_prohibited: boolean;
    readonly notes: string;
  };
  readonly dataset_audit_summary: DatasetAuditSummary;
  readonly compounds: readonly RawCompoundRecord[];
}

export interface SourceFileChecksum {
  readonly filename: string;
  readonly sha256: string;
  readonly md5: string | null;
  readonly byte_size: number;
}

export interface SourceProvenanceEntry {
  readonly source_id: string;
  readonly source_kind: string;
  readonly repository_url: string;
  readonly git_commit_sha: string | null;
  readonly license_spdx: string;
  readonly attribution_text: string;
  readonly raw_files: readonly SourceFileChecksum[];
}

export interface RetrievalAuditEntry {
  readonly source_id: string;
  readonly filename: string;
  readonly authoritative_raw_url: string;
  readonly local_relative_path: string;
  readonly commit_date_utc: string;
  readonly upstream_git_blob_sha1: string;
  readonly upstream_byte_size: number;
  readonly upstream_sha256_published: boolean;
  readonly upstream_md5_published: boolean;
}

export interface SourceProvenanceFixture {
  readonly schema_version: string;
  readonly ticket_id: string;
  readonly campaign_id: string;
  readonly campaign_slug: string;
  readonly retrieved_at_utc: string;
  readonly upstream_checksum_policy: {
    readonly git_commit_pinning: string;
    readonly upstream_sha256_published: boolean;
    readonly upstream_md5_published: boolean;
    readonly upstream_git_blob_sha1_verified: boolean;
    readonly local_sha256_computed_from_raw_bytes: boolean;
    readonly notes: string;
  };
  readonly sources: readonly SourceProvenanceEntry[];
  readonly retrieval_audit: readonly RetrievalAuditEntry[];
}

export interface ChiralSeparationStateDescription {
  readonly stateCode: "true" | "false" | "null";
  readonly shortLabel: string;
  readonly detailLabel: string;
  readonly tone: "verified" | "info" | "caution";
}

export function describeChiralSeparationState(
  performed: boolean | null,
): ChiralSeparationStateDescription {
  if (performed === true) {
    return {
      stateCode: "true",
      shortLabel: "Performed (true)",
      detailLabel: "Positive source evidence confirms chiral separation was performed.",
      tone: "verified",
    };
  }
  if (performed === false) {
    return {
      stateCode: "false",
      shortLabel: "Not performed (false)",
      detailLabel: "Independent source evidence confirms chiral separation was not performed.",
      tone: "info",
    };
  }
  return {
    stateCode: "null",
    shortLabel: "Unknown / unrecorded (null)",
    detailLabel:
      "Unknown / unrecorded in the 5 inspected source files (null — never coerced to false).",
    tone: "caution",
  };
}

export const EDGE_CASE_TAG_LABELS: Readonly<Record<string, string>> = {
  invalid_smiles_upstream_defect: "Invalid SMILES (upstream defect)",
  nephelometry_20_100_uM_low: "Nephelometry 20/100 µM (low)",
  nephelometry_20_100_uM_high: "Nephelometry 20/100 µM (high)",
  has_nephelometry_20_100_uM: "Nephelometry 20/100 µM data",
  diverging_suspected_unknown_absolute_stereo: "Diverging suspected SMILES · unknown abs. stereo",
  diverging_suspected_known_relative_stereo: "Diverging suspected SMILES · known rel. stereo",
  conflicting_replicates_fluorescence: "Fluorescence replicate conflict (>0.5 log10)",
  conflicting_replicates_rapidfire: "RapidFire replicate conflict (>0.5 log10)",
  censored_upper_ic50_to_lower_pic50: "Censored upper IC50 (> → pIC50 <)",
  censored_lower_ic50_to_upper_pic50: "Censored lower IC50 (< → pIC50 >)",
  unconvertible_qualitative_ic50_text: "Unconvertible qualitative IC50 text",
  dual_fluorescence_and_rapidfire: "Dual Fluorescence + RapidFire",
  covalent_warhead_vs_asap_noncovalent_contradiction:
    "Covalent warhead vs. ASAP non-covalent contradiction",
  covalent_warhead_acrylamide: "Covalent warhead (acrylamide)",
  covalent_warhead_nitrile: "Covalent warhead (nitrile)",
  defined_single_isomer: "Defined single isomer",
  unresolved_mixture_racemate: "Unresolved mixture / racemate",
  unknown_absolute_stereo: "Unknown absolute stereo",
};

export function formatEdgeCaseTag(tag: string): string {
  return EDGE_CASE_TAG_LABELS[tag] ?? tag.replaceAll("_", " ");
}

export const STEREO_STATUS_LABELS: Readonly<Record<EffectiveStereoStatus, string>> = {
  achiral: "Achiral",
  defined_single_isomer: "Defined single isomer",
  known_relative_stereo: "Known relative stereo",
  unknown_absolute_stereo: "Unknown absolute stereo",
  unresolved_mixture_racemate: "Unresolved mixture / racemate",
};

export const STRUCTURE_STATUS_LABELS: Readonly<Record<StructureIdentityStatus, string>> = {
  confirmed: "Confirmed",
  suspected_override: "Suspected override",
  registration_only: "Registration only",
};

export interface ResolvedSourceTrace extends SourceTracePointer {
  readonly repositoryUrl: string | null;
  readonly gitCommitSha: string | null;
  readonly licenseSpdx: string | null;
  readonly fileSha256: string | null;
  readonly upstreamByteSize: number | null;
  readonly authoritativeRawUrl: string | null;
}

export interface SentinelFlags {
  readonly mainCsvFAvgQualifierStripped: boolean;
  readonly mainCsvFAvgUnverifiedSentinel995: boolean;
  readonly mainCsvRAvgUnverifiedSentinel990: boolean;
  readonly trypsinUnverifiedSentinel990: boolean;
}

export type CensoredQualifierState = "<" | ">" | "conflicting" | null;

export interface FluorescenceCensoredMetadata {
  readonly isCensored: boolean;
  readonly qualifier: CensoredQualifierState;
  readonly boundLabel: string | null;
}

export interface CompoundViewModel {
  readonly cohortIndex: number;
  readonly record: RawCompoundRecord;
  readonly svgUrl: string | null;
  readonly isExcludedInvalidSmiles: boolean;
  readonly hasCanonicalCidMismatch: boolean;
  readonly hasFluorescenceData: boolean;
  readonly hasRapidFireData: boolean;
  readonly hasDualProtocolData: boolean;
  readonly hasDualNumericMainAverages: boolean;
  readonly hasNephelometryData: boolean;
  readonly hasTrypsinData: boolean;
  readonly hasFluorescenceConflict: boolean;
  readonly hasRapidFireConflict: boolean;
  readonly hasAnyConflict: boolean;
  readonly isFluorescenceCensored: boolean;
  readonly fluorescenceCensoredQualifier: CensoredQualifierState;
  readonly fluorescenceCensoredBoundLabel: string | null;
  readonly hasUnconvertibleFluorescenceText: boolean;
  readonly hasCovalentWarheadFlag: boolean;
  readonly hasCovalentVsAsapContradiction: boolean;
  readonly sentinelFlags: SentinelFlags;
  readonly resolvedTraces: readonly ResolvedSourceTrace[];
  readonly limitations: readonly string[];
}

export const edge25Fixture = edge25Raw as unknown as Edge25Fixture;
export const sourceProvenanceFixture = provenanceRaw as unknown as SourceProvenanceFixture;

const sourceById = new Map<string, SourceProvenanceEntry>(
  sourceProvenanceFixture.sources.map((src) => [src.source_id, src]),
);

const retrievalByKey = new Map<string, RetrievalAuditEntry>(
  sourceProvenanceFixture.retrieval_audit.map((item) => [
    `${item.source_id}::${item.filename}`,
    item,
  ]),
);

const UNCONVERTIBLE_TEXT_MARKERS = ["could not be calculated", "unconvertible"];

function detectUnconvertibleWeizmannRows(rows: readonly WeizmannRow[]): boolean {
  return rows.some((row) => {
    const raw = row.weizmann_ic50_uM_raw;
    if (raw === null) {
      return false;
    }
    const lower = raw.toLowerCase();
    return UNCONVERTIBLE_TEXT_MARKERS.some((marker) => lower.includes(marker));
  });
}

function detectCovalentWarheadFlag(flags: ObservedMechanismFlags): boolean {
  return (
    flags.covalent_warhead_col28 === "True" ||
    flags.covalent_warhead_col249 === "True" ||
    flags.covalent_fragment === "True" ||
    flags.acrylamide === "True" ||
    flags.acrylamide_adduct === "True" ||
    flags.chloroacetamide === "True" ||
    flags.chloroacetamide_adduct === "True" ||
    flags.vinylsulfonamide === "True" ||
    flags.nitrile === "True"
  );
}

export function computeFluorescenceCensoredMetadata(
  fSummary: ReplicateSummary | null,
  asapDerived: readonly AsapNoncovalentDerived[],
): FluorescenceCensoredMetadata {
  if (fSummary !== null) {
    if (
      (fSummary.summary_status === "censored_upper_bound" ||
        fSummary.summary_status === "censored_lower_bound") &&
      (fSummary.derived_qualifier === "<" || fSummary.derived_qualifier === ">") &&
      fSummary.derived_value !== null
    ) {
      return {
        isCensored: true,
        qualifier: fSummary.derived_qualifier,
        boundLabel: `pIC50 ${fSummary.derived_qualifier} ${fSummary.derived_value.toFixed(3)}`,
      };
    }
    if (fSummary.summary_status === "conflicting_censored_bounds") {
      return {
        isCensored: true,
        qualifier: "conflicting",
        boundLabel: "Conflicting censored bounds (unknown)",
      };
    }
  }

  const censoredAsap = asapDerived.filter((item) => item.converted.is_censored);
  if (censoredAsap.length > 0) {
    const qualifiers = new Set(censoredAsap.map((item) => item.converted.derived_qualifier));
    const values = censoredAsap.map((item) => item.converted.derived_value);
    if (qualifiers.size === 1 && qualifiers.has("<")) {
      const tightestUpper = Math.min(...values);
      return {
        isCensored: true,
        qualifier: "<",
        boundLabel: `pIC50 < ${tightestUpper.toFixed(3)}`,
      };
    }
    if (qualifiers.size === 1 && qualifiers.has(">")) {
      const tightestLower = Math.max(...values);
      return {
        isCensored: true,
        qualifier: ">",
        boundLabel: `pIC50 > ${tightestLower.toFixed(3)}`,
      };
    }
    return {
      isCensored: true,
      qualifier: "conflicting",
      boundLabel: "Conflicting censored bounds (unknown)",
    };
  }

  return {
    isCensored: false,
    qualifier: null,
    boundLabel: null,
  };
}

function computeSentinelFlags(
  record: RawCompoundRecord,
  censoredMeta: FluorescenceCensoredMetadata,
): SentinelFlags {
  const fAvg = record.observed_raw_measurements.moonshot_fluorescence_mpro.main_csv_f_avg_ic50_raw;
  const rAvg = record.observed_raw_measurements.moonshot_rapidfire_mpro.main_csv_r_avg_ic50_raw;
  const trypsin = record.observed_raw_measurements.counter_and_biophysical.trypsin_ic50_raw;

  const isMain995 = fAvg !== null && Math.abs(fAvg - 99.5) < 1e-6;
  const isMain005 = fAvg !== null && Math.abs(fAvg - 0.05) < 1e-6;
  const isVerifiedCensored995 = isMain995 && censoredMeta.qualifier === "<";
  const isVerifiedCensored005 = isMain005 && censoredMeta.qualifier === ">";

  const mainCsvFAvgQualifierStripped = isVerifiedCensored995 || isVerifiedCensored005;
  const mainCsvFAvgUnverifiedSentinel995 = isMain995 && !isVerifiedCensored995;
  const mainCsvRAvgUnverifiedSentinel990 = rAvg !== null && Math.abs(rAvg - 99.0) < 1e-6;
  const trypsinNum = trypsin !== null ? Number(trypsin) : Number.NaN;
  const trypsinUnverifiedSentinel990 =
    Number.isFinite(trypsinNum) && Math.abs(trypsinNum - 99.0) < 1e-6;

  return {
    mainCsvFAvgQualifierStripped,
    mainCsvFAvgUnverifiedSentinel995,
    mainCsvRAvgUnverifiedSentinel990,
    trypsinUnverifiedSentinel990,
  };
}

function buildLimitations(
  record: RawCompoundRecord,
  sentinelFlags: SentinelFlags,
  hasCovalentVsAsapContradiction: boolean,
): readonly string[] {
  const notes: string[] = [];
  const sel = record.contract_evaluation.structure_selection;

  if (sel.excluded_reason === "invalid_smiles") {
    notes.push(
      "Excluded under invalid_smiles: registration SMILES fails RDKit sanitization/valence rules; no 2D depiction or stereo assignment is emitted.",
    );
  }
  if (sel.structure_identity_status === "suspected_override") {
    notes.push(
      "suspected_override: shipment/suspected SMILES differs from registration SMILES and overrides it per PC-09a; never treat as confirmed.",
    );
  }
  if (record.identity.source_compound_id !== record.identity.canonical_cid) {
    notes.push(
      `Identity mismatch: source_compound_id (${record.identity.source_compound_id}) differs from canonical_cid (${record.identity.canonical_cid ?? "null"}); record identity remains distinct.`,
    );
  }
  if (sentinelFlags.mainCsvFAvgQualifierStripped) {
    notes.push(
      "Main CSV f_avg_IC50 stripped the inequality qualifier; qualifier-preserving Weizmann/ASAP records confirm censoring polarity inversion.",
    );
  }
  if (sentinelFlags.mainCsvFAvgUnverifiedSentinel995) {
    notes.push(
      "Main CSV f_avg_IC50 (~99.5 uM) matches an unverified potential upper-bound sentinel; no Weizmann/ASAP reference row exists in the 5 inspected files.",
    );
  }
  if (sentinelFlags.mainCsvRAvgUnverifiedSentinel990) {
    notes.push(
      "Main CSV r_avg_IC50 (99.0 uM) matches an unverified potential 99.0 sentinel without a '>' qualifier in covid_submissions_all_info.csv.",
    );
  }
  if (sentinelFlags.trypsinUnverifiedSentinel990) {
    notes.push(
      "trypsin_IC50 (99.0 uM) is a counter-screen readout (non-convertible to Mpro pIC50) and matches an unverified 99.0 sentinel.",
    );
  }
  if (record.contract_evaluation.fluorescence_weizmann_replicate_summary?.replicate_conflict_flag) {
    notes.push(
      "Fluorescence Weizmann replicates disagree by > 0.5 log10; inspect individual replicate rows rather than relying on the median alone.",
    );
  }
  if (record.contract_evaluation.rapidfire_replicate_summary?.replicate_conflict_flag) {
    notes.push(
      "RapidFire r_curve_IC50 replicates disagree by > 0.5 log10; inspect the raw parsed replicate list.",
    );
  }
  if (
    detectUnconvertibleWeizmannRows(
      record.observed_raw_measurements.moonshot_fluorescence_mpro.suspected_csv_weizmann_rows,
    )
  ) {
    notes.push(
      "Weizmann fluorescence readout contains unconvertible qualitative text; zero derived fluorescence summary is fabricated.",
    );
  }
  if (hasCovalentVsAsapContradiction) {
    notes.push(
      "Cross-source mechanism contradiction: PostEra flags a covalent warhead/adduct, yet this compound appears inside ASAP cdd_noncovalent_dates_2023_10_18_filt.csv.",
    );
  }
  notes.push(
    "Chiral separation status is null (unknown / unrecorded in the 5 inspected files; never false), and covalent_linkage_status_from_csv is 'unknown' without 3D crystallographic bond records.",
  );
  notes.push(
    "This record belongs to a deterministic 25-compound edge-case cohort (extrapolation_prohibited: true) and must not be generalized to full-campaign rates.",
  );
  return notes;
}

export function buildCompoundViewModels(): readonly CompoundViewModel[] {
  return edge25Fixture.compounds.map((record, index) => {
    const sourceId = record.identity.source_compound_id;
    const fBlock = record.observed_raw_measurements.moonshot_fluorescence_mpro;
    const rBlock = record.observed_raw_measurements.moonshot_rapidfire_mpro;
    const nephBlock = record.observed_raw_measurements.nephelometry_solubility;
    const counterBlock = record.observed_raw_measurements.counter_and_biophysical;

    const hasFluorescenceData =
      fBlock.main_csv_f_avg_ic50_raw !== null ||
      fBlock.main_csv_f_curve_ic50_raw !== null ||
      fBlock.suspected_csv_weizmann_rows.length > 0 ||
      fBlock.asap_noncovalent_rows.length > 0;

    const hasRapidFireData =
      rBlock.main_csv_r_avg_ic50_raw !== null ||
      rBlock.main_csv_r_curve_ic50_raw !== null ||
      rBlock.r_curve_ic50_parsed_list.length > 0;

    const hasDualNumericMainAverages =
      fBlock.main_csv_f_avg_ic50_raw !== null && rBlock.main_csv_r_avg_ic50_raw !== null;

    const hasFluorescenceConflict =
      record.contract_evaluation.fluorescence_weizmann_replicate_summary
        ?.replicate_conflict_flag === true;
    const hasRapidFireConflict =
      record.contract_evaluation.rapidfire_replicate_summary?.replicate_conflict_flag === true;

    const censoredMeta = computeFluorescenceCensoredMetadata(
      record.contract_evaluation.fluorescence_weizmann_replicate_summary,
      record.contract_evaluation.asap_noncovalent_derived,
    );

    const hasUnconvertibleFluorescenceText = detectUnconvertibleWeizmannRows(
      fBlock.suspected_csv_weizmann_rows,
    );
    const hasCovalentWarheadFlag = detectCovalentWarheadFlag(record.observed_mechanism_flags);
    const hasCovalentVsAsapContradiction =
      hasCovalentWarheadFlag && record.observed_mechanism_flags.present_in_asap_cdd_noncovalent;

    const sentinelFlags = computeSentinelFlags(record, censoredMeta);

    const resolvedTraces: ResolvedSourceTrace[] = record.source_trace.map((trace) => {
      const sourceMeta = sourceById.get(trace.source_id);
      const retrieval = retrievalByKey.get(`${trace.source_id}::${trace.filename}`);
      return {
        ...trace,
        repositoryUrl: sourceMeta?.repository_url ?? null,
        gitCommitSha: sourceMeta?.git_commit_sha ?? null,
        licenseSpdx: sourceMeta?.license_spdx ?? null,
        fileSha256: edge25Fixture.provenance_ref.file_sha256_by_filename[trace.filename] ?? null,
        upstreamByteSize: retrieval?.upstream_byte_size ?? null,
        authoritativeRawUrl: retrieval?.authoritative_raw_url ?? null,
      };
    });

    return {
      cohortIndex: index + 1,
      record,
      svgUrl: getStructureSvgUrl(sourceId),
      isExcludedInvalidSmiles:
        record.contract_evaluation.structure_selection.excluded_reason === "invalid_smiles",
      hasCanonicalCidMismatch:
        record.identity.canonical_cid !== null && sourceId !== record.identity.canonical_cid,
      hasFluorescenceData,
      hasRapidFireData,
      hasDualProtocolData: hasFluorescenceData && hasRapidFireData,
      hasDualNumericMainAverages,
      hasNephelometryData: nephBlock.solubility_data_json_records.length > 0,
      hasTrypsinData: counterBlock.trypsin_ic50_raw !== null,
      hasFluorescenceConflict,
      hasRapidFireConflict,
      hasAnyConflict: hasFluorescenceConflict || hasRapidFireConflict,
      isFluorescenceCensored: censoredMeta.isCensored,
      fluorescenceCensoredQualifier: censoredMeta.qualifier,
      fluorescenceCensoredBoundLabel: censoredMeta.boundLabel,
      hasUnconvertibleFluorescenceText,
      hasCovalentWarheadFlag,
      hasCovalentVsAsapContradiction,
      sentinelFlags,
      resolvedTraces,
      limitations: buildLimitations(record, sentinelFlags, hasCovalentVsAsapContradiction),
    };
  });
}

export const ALL_COHORT_COMPOUNDS: readonly CompoundViewModel[] = buildCompoundViewModels();

export type ProtocolFilter = "all" | "dual" | "fluorescence" | "rapidfire" | "nephelometry";
export type StereoFilter = "all" | EffectiveStereoStatus | "excluded_invalid";
export type QuickFlagFilter =
  | "cid_mismatch"
  | "suspected_override"
  | "censored"
  | "conflict"
  | "unconvertible"
  | "covalent_contradiction";

export interface ExplorerFilterState {
  readonly query: string;
  readonly tag: string;
  readonly protocol: ProtocolFilter;
  readonly stereo: StereoFilter;
  readonly quickFlags: readonly QuickFlagFilter[];
}

export const DEFAULT_FILTER_STATE: ExplorerFilterState = {
  query: "",
  tag: "all",
  protocol: "all",
  stereo: "all",
  quickFlags: [],
};

function matchesQuickFlag(item: CompoundViewModel, flag: QuickFlagFilter): boolean {
  switch (flag) {
    case "cid_mismatch":
      return item.hasCanonicalCidMismatch;
    case "suspected_override":
      return (
        item.record.contract_evaluation.structure_selection.structure_identity_status ===
        "suspected_override"
      );
    case "censored":
      return item.isFluorescenceCensored;
    case "conflict":
      return item.hasAnyConflict;
    case "unconvertible":
      return item.hasUnconvertibleFluorescenceText;
    case "covalent_contradiction":
      return item.hasCovalentVsAsapContradiction;
  }
}

export function filterCompounds(
  items: readonly CompoundViewModel[],
  filter: ExplorerFilterState,
): readonly CompoundViewModel[] {
  const normalizedQuery = filter.query.trim().toLowerCase();

  return items.filter((item) => {
    if (normalizedQuery !== "") {
      const { identity, observed_structures: obs, edge_case_tags: tags } = item.record;
      const haystack = [
        `#${item.cohortIndex}`,
        identity.source_compound_id,
        identity.compound_id,
        identity.canonical_cid ?? "",
        obs.inchikey_raw ?? "",
        ...tags,
        ...tags.map(formatEdgeCaseTag),
      ]
        .join(" ")
        .toLowerCase();
      if (!haystack.includes(normalizedQuery)) {
        return false;
      }
    }

    if (filter.tag !== "all" && !item.record.edge_case_tags.includes(filter.tag)) {
      return false;
    }

    if (filter.protocol === "dual" && !item.hasDualProtocolData) {
      return false;
    }
    if (filter.protocol === "fluorescence" && !item.hasFluorescenceData) {
      return false;
    }
    if (filter.protocol === "rapidfire" && !item.hasRapidFireData) {
      return false;
    }
    if (filter.protocol === "nephelometry" && !item.hasNephelometryData) {
      return false;
    }

    if (filter.stereo !== "all") {
      if (filter.stereo === "excluded_invalid") {
        if (!item.isExcludedInvalidSmiles) {
          return false;
        }
      } else if (item.record.contract_evaluation.effective_stereo_status !== filter.stereo) {
        return false;
      }
    }

    for (const flag of filter.quickFlags) {
      if (!matchesQuickFlag(item, flag)) {
        return false;
      }
    }

    return true;
  });
}

export function getAllUniqueEdgeCaseTags(): readonly string[] {
  const seen = new Set<string>();
  for (const item of ALL_COHORT_COMPOUNDS) {
    for (const tag of item.record.edge_case_tags) {
      seen.add(tag);
    }
  }
  return Array.from(seen).sort();
}
