import type {
  CompoundViewModel,
  DerivedActivityValue,
  ReplicateSummary,
} from "../../data/moonshotEdge25";
import { StatusBadge } from "./StatusBadge";

interface ProtocolEvidencePanelProps {
  readonly compound: CompoundViewModel;
  readonly compact?: boolean;
}

function formatDerivedHeadline(summary: ReplicateSummary | null): string {
  if (summary === null || summary.derived_value === null) {
    return "Unavailable";
  }
  return `pIC50 ${summary.derived_qualifier} ${summary.derived_value.toFixed(3)}`;
}

function formatDerivedActivity(derived: DerivedActivityValue | null): string {
  if (derived === null) {
    return "Unavailable";
  }
  return `${derived.derived_activity_type} ${derived.derived_qualifier} ${derived.derived_value.toFixed(3)}`;
}

function isUnconvertibleText(rawValue: string | null): boolean {
  if (rawValue === null) {
    return false;
  }
  const lower = rawValue.toLowerCase();
  return lower.includes("could not be calculated") || lower.includes("unconvertible");
}

function renderCensoredBadge(compound: CompoundViewModel) {
  if (!compound.isFluorescenceCensored) {
    return null;
  }
  const q = compound.fluorescenceCensoredQualifier;
  if (q === "<" || q === ">") {
    return <StatusBadge label={`Censored (${q})`} tone="caution" symbol={q} />;
  }
  return <StatusBadge label="Censored (conflicting)" tone="caution" symbol="?" />;
}

function formatVerifiedRawBoundText(compound: CompoundViewModel): string {
  if (compound.fluorescenceCensoredQualifier === "<") {
    return "> 99.5 µM";
  }
  if (compound.fluorescenceCensoredQualifier === ">") {
    return "< 0.0500 µM";
  }
  return "censored bounds";
}

export function ProtocolEvidencePanel({ compound, compact = false }: ProtocolEvidencePanelProps) {
  const { record, sentinelFlags } = compound;
  const fRaw = record.observed_raw_measurements.moonshot_fluorescence_mpro;
  const rRaw = record.observed_raw_measurements.moonshot_rapidfire_mpro;
  const nephRaw = record.observed_raw_measurements.nephelometry_solubility;
  const counterRaw = record.observed_raw_measurements.counter_and_biophysical;
  const fSummary = record.contract_evaluation.fluorescence_weizmann_replicate_summary;
  const rSummary = record.contract_evaluation.rapidfire_replicate_summary;
  const mainFDerived = record.contract_evaluation.main_f_avg_derived;
  const asapDerived = record.contract_evaluation.asap_noncovalent_derived;

  if (compact) {
    return (
      <div className="grid grid-cols-1 gap-2 sm:grid-cols-2">
        <div className="rounded-lg border border-slate-300 bg-slate-50 p-2.5">
          <div className="flex items-center justify-between gap-2">
            <span className="text-xs font-bold uppercase tracking-wide text-slate-800">
              Fluorescence (f_*)
            </span>
            {renderCensoredBadge(compound)}
            {compound.hasFluorescenceConflict ? (
              <StatusBadge label="Conflict >0.5" tone="danger" symbol="!" />
            ) : null}
            {compound.hasUnconvertibleFluorescenceText ? (
              <StatusBadge label="Unconvertible" tone="excluded" symbol="∅" />
            ) : null}
          </div>
          <p className="mt-1 font-mono text-xs font-semibold text-slate-900">
            {fSummary !== null
              ? formatDerivedHeadline(fSummary)
              : compound.hasUnconvertibleFluorescenceText
                ? "No derived summary (unconvertible text)"
                : compound.fluorescenceCensoredBoundLabel !== null
                  ? compound.fluorescenceCensoredBoundLabel
                  : sentinelFlags.mainCsvFAvgQualifierStripped
                    ? "Suppressed (qualifier stripped)"
                    : mainFDerived !== null
                      ? `Main f_avg: ${formatDerivedActivity(mainFDerived)}`
                      : "Unavailable"}
          </p>
          <p className="mt-0.5 font-mono text-[11px] text-slate-700">
            raw f_avg:{" "}
            {fRaw.main_csv_f_avg_ic50_raw !== null
              ? `${fRaw.main_csv_f_avg_ic50_raw} µM`
              : "Unavailable"}
          </p>
          {sentinelFlags.mainCsvFAvgQualifierStripped ? (
            <p className="mt-1 text-[11px] font-semibold text-amber-950">
              ▲ Main f_avg stripped qualifier; ref CSVs confirm{" "}
              {formatVerifiedRawBoundText(compound)}.
            </p>
          ) : null}
          {sentinelFlags.mainCsvFAvgUnverifiedSentinel995 ? (
            <p className="mt-1 text-[11px] font-semibold text-amber-950">
              ▲ Unverified ~99.5 sentinel (no ref CSV row).
            </p>
          ) : null}
        </div>

        <div className="rounded-lg border border-slate-300 bg-slate-50 p-2.5">
          <div className="flex items-center justify-between gap-2">
            <span className="text-xs font-bold uppercase tracking-wide text-slate-800">
              RapidFire (r_*)
            </span>
            {compound.hasRapidFireConflict ? (
              <StatusBadge label="Conflict >0.5" tone="danger" symbol="!" />
            ) : null}
            {sentinelFlags.mainCsvRAvgUnverifiedSentinel990 ? (
              <StatusBadge label="99.0 Sentinel?" tone="caution" symbol="▲" />
            ) : null}
          </div>
          <p className="mt-1 font-mono text-xs font-semibold text-slate-900">
            {rSummary !== null ? formatDerivedHeadline(rSummary) : "Unavailable"}
          </p>
          <p className="mt-0.5 font-mono text-[11px] text-slate-700">
            raw r_avg:{" "}
            {rRaw.main_csv_r_avg_ic50_raw !== null
              ? `${rRaw.main_csv_r_avg_ic50_raw} µM`
              : "Unavailable"}
          </p>
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-4">
      <div className="rounded-lg border border-sky-800 bg-sky-50 px-3 py-2 text-xs font-medium text-sky-950">
        <strong>Protocol Separation Policy:</strong> Fluorescence (
        <code>moonshot_fluorescence_mpro</code>) and RapidFire (<code>moonshot_rapidfire_mpro</code>
        ) are isolated protocols and are never merged, averaged, or treated as interchangeable.
      </div>

      <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
        {/* Fluorescence Panel */}
        <section
          aria-labelledby="fluorescence-protocol-heading"
          className="rounded-lg border border-slate-300 bg-white p-4"
        >
          <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-200 pb-2">
            <div>
              <h3 id="fluorescence-protocol-heading" className="text-sm font-bold text-slate-900">
                Fluorescence Protocol
              </h3>
              <p className="font-mono text-xs text-slate-700">moonshot_fluorescence_mpro</p>
            </div>
            <div className="flex flex-wrap gap-1.5">
              {renderCensoredBadge(compound)}
              {compound.hasFluorescenceConflict ? (
                <StatusBadge label="Replicate conflict (>0.5 log10)" tone="danger" symbol="!" />
              ) : null}
              {compound.hasUnconvertibleFluorescenceText ? (
                <StatusBadge label="Unconvertible text" tone="excluded" symbol="∅" />
              ) : null}
            </div>
          </div>

          <div className="mt-3 space-y-3 text-xs">
            <div className="rounded border border-slate-200 bg-slate-50 p-3">
              <p className="font-semibold text-slate-800">
                Weizmann Replicate Summary (Contract-Evaluated)
              </p>
              {fSummary !== null ? (
                <dl className="mt-2 grid grid-cols-2 gap-2">
                  <div>
                    <dt className="text-slate-700">Derived Summary</dt>
                    <dd className="font-mono font-bold text-slate-900">
                      {formatDerivedHeadline(fSummary)}
                    </dd>
                  </div>
                  <div>
                    <dt className="text-slate-700">Summary Status</dt>
                    <dd className="font-mono text-slate-900">{fSummary.summary_status}</dd>
                  </div>
                  <div>
                    <dt className="text-slate-700">Replicates (uncensored / total)</dt>
                    <dd className="font-mono text-slate-900">
                      {fSummary.n_uncensored_replicates} / {fSummary.n_total_replicates}
                    </dd>
                  </div>
                  <div>
                    <dt className="text-slate-700">Spread (log10) / SALI-MMP Eligible</dt>
                    <dd className="font-mono text-slate-900">
                      {fSummary.replicate_spread_log10 !== null
                        ? fSummary.replicate_spread_log10.toFixed(3)
                        : "Unavailable"}{" "}
                      · {String(fSummary.eligible_for_default_sali_mmp)}
                    </dd>
                  </div>
                </dl>
              ) : (
                <p className="mt-1 font-mono text-slate-800">
                  {compound.hasUnconvertibleFluorescenceText
                    ? "Unavailable — unconvertible qualitative text; zero derived summary fabricated."
                    : "Unavailable (no suspected_SMILES.csv Weizmann numeric rows)."}
                </p>
              )}
            </div>

            <div className="rounded border border-slate-200 bg-white p-3">
              <p className="font-semibold text-slate-900">
                PostEra Main CSV Raw Columns (covid_submissions_all_info.csv)
              </p>
              <dl className="mt-1.5 space-y-1 font-mono text-slate-800">
                <div>
                  <dt className="inline font-sans font-semibold text-slate-700">
                    main_csv_f_avg_IC50:{" "}
                  </dt>
                  <dd className="inline">
                    {fRaw.main_csv_f_avg_ic50_raw !== null
                      ? `${fRaw.main_csv_f_avg_ic50_raw} µM`
                      : "Unavailable"}
                  </dd>
                </div>
                <div>
                  <dt className="inline font-sans font-semibold text-slate-700">
                    main_csv_f_avg_pIC50:{" "}
                  </dt>
                  <dd className="inline">{fRaw.main_csv_f_avg_pic50_raw ?? "Unavailable"}</dd>
                </div>
                <div>
                  <dt className="inline font-sans font-semibold text-slate-700">
                    main_csv_f_curve_IC50:{" "}
                  </dt>
                  <dd className="inline break-all">
                    {fRaw.main_csv_f_curve_ic50_raw ?? "Unavailable"}
                  </dd>
                </div>
                <div>
                  <dt className="inline font-sans font-semibold text-slate-700">
                    main_f_avg_derived (plain-float check):{" "}
                  </dt>
                  <dd className="inline">
                    {sentinelFlags.mainCsvFAvgQualifierStripped || compound.isFluorescenceCensored
                      ? `Suppressed — main CSV stripped qualifier; verified bound: ${
                          compound.fluorescenceCensoredBoundLabel ?? "censored"
                        }`
                      : formatDerivedActivity(mainFDerived)}
                  </dd>
                </div>
              </dl>

              {sentinelFlags.mainCsvFAvgQualifierStripped ? (
                <div className="mt-2 rounded border border-amber-700 bg-amber-50 p-2 text-amber-950">
                  <strong>Qualifier-Stripped Float Alert:</strong> Main CSV <code>f_avg_IC50</code>{" "}
                  ({fRaw.main_csv_f_avg_ic50_raw}) omits its inequality qualifier; Weizmann/ASAP
                  reference rows confirm censored {formatVerifiedRawBoundText(compound)} (
                  {compound.fluorescenceCensoredBoundLabel ?? formatDerivedHeadline(fSummary)}).
                </div>
              ) : null}

              {sentinelFlags.mainCsvFAvgUnverifiedSentinel995 ? (
                <div className="mt-2 rounded border border-amber-700 bg-amber-50 p-2 text-amber-950">
                  <strong>Unverified 99.5 Sentinel Alert:</strong> Main CSV <code>f_avg_IC50</code>{" "}
                  ({fRaw.main_csv_f_avg_ic50_raw}) matches the ~99.5 µM potential upper-bound
                  sentinel, with no Weizmann or ASAP reference row in the 5 inspected files.
                </div>
              ) : null}
            </div>

            <div className="rounded border border-slate-200 bg-white p-3">
              <p className="font-semibold text-slate-900">
                Weizmann Raw Rows (suspected_SMILES.csv) — {fRaw.suspected_csv_weizmann_rows.length}{" "}
                row(s)
              </p>
              {fRaw.suspected_csv_weizmann_rows.length === 0 ? (
                <p className="mt-1 font-mono text-slate-700">Unavailable (0 rows)</p>
              ) : (
                <ul className="mt-1.5 space-y-1.5">
                  {fRaw.suspected_csv_weizmann_rows.map((row) => (
                    <li
                      key={row.csv_data_row_index}
                      className="rounded border border-slate-200 bg-slate-50 p-2 font-mono text-slate-900"
                    >
                      <div>
                        row {row.csv_data_row_index}: ic50_uM_raw ={" "}
                        <strong>{row.weizmann_ic50_uM_raw ?? "Unavailable"}</strong>
                      </div>
                      <div className="text-[11px] text-slate-700">
                        avg_ic50_uM_raw={row.weizmann_avg_ic50_uM_raw ?? "null"} · avg_pIC50_raw=
                        {row.weizmann_avg_pic50_raw ?? "null"}
                      </div>
                      {isUnconvertibleText(row.weizmann_ic50_uM_raw) ? (
                        <div className="mt-1">
                          <StatusBadge
                            label="Unconvertible qualitative text — zero derived value"
                            tone="excluded"
                            symbol="∅"
                          />
                        </div>
                      ) : null}
                    </li>
                  ))}
                </ul>
              )}
            </div>

            <div className="rounded border border-slate-200 bg-white p-3">
              <p className="font-semibold text-slate-900">
                ASAP Non-Covalent Rows (cdd_noncovalent_dates_2023_10_18_filt.csv) —{" "}
                {fRaw.asap_noncovalent_rows.length} row(s)
              </p>
              {fRaw.asap_noncovalent_rows.length === 0 ? (
                <p className="mt-1 font-mono text-slate-700">Unavailable (0 rows)</p>
              ) : (
                <ul className="mt-1.5 space-y-1.5">
                  {fRaw.asap_noncovalent_rows.map((row) => {
                    const matchedDerived = asapDerived.find(
                      (item) => item.csv_data_row_index === row.csv_data_row_index,
                    );
                    return (
                      <li
                        key={row.csv_data_row_index}
                        className="rounded border border-slate-200 bg-slate-50 p-2 font-mono text-slate-900"
                      >
                        <div>
                          row {row.csv_data_row_index}: ic50_uM_raw ={" "}
                          <strong>{row.ic50_uM_raw}</strong> ({row.semiquant_raw})
                        </div>
                        <div className="text-[11px] text-slate-700">
                          hill_slope={row.hill_slope_raw ?? "null"} · curve_class=
                          {row.cdd_curve_class_raw ?? "null"} · derived:{" "}
                          {matchedDerived
                            ? formatDerivedActivity(matchedDerived.converted)
                            : "Unavailable"}
                        </div>
                      </li>
                    );
                  })}
                </ul>
              )}
            </div>
          </div>
        </section>

        {/* RapidFire Panel */}
        <section
          aria-labelledby="rapidfire-protocol-heading"
          className="rounded-lg border border-slate-300 bg-white p-4"
        >
          <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-200 pb-2">
            <div>
              <h3 id="rapidfire-protocol-heading" className="text-sm font-bold text-slate-900">
                RapidFire Protocol
              </h3>
              <p className="font-mono text-xs text-slate-700">moonshot_rapidfire_mpro</p>
            </div>
            <div className="flex flex-wrap gap-1.5">
              {compound.hasRapidFireConflict ? (
                <StatusBadge label="Replicate conflict (>0.5 log10)" tone="danger" symbol="!" />
              ) : null}
              {sentinelFlags.mainCsvRAvgUnverifiedSentinel990 ? (
                <StatusBadge label="Unverified 99.0 sentinel" tone="caution" symbol="▲" />
              ) : null}
            </div>
          </div>

          <div className="mt-3 space-y-3 text-xs">
            <div className="rounded border border-slate-200 bg-slate-50 p-3">
              <p className="font-semibold text-slate-800">
                RapidFire Replicate Summary (Contract-Evaluated)
              </p>
              {rSummary !== null ? (
                <dl className="mt-2 grid grid-cols-2 gap-2">
                  <div>
                    <dt className="text-slate-700">Derived Summary</dt>
                    <dd className="font-mono font-bold text-slate-900">
                      {formatDerivedHeadline(rSummary)}
                    </dd>
                  </div>
                  <div>
                    <dt className="text-slate-700">Summary Status</dt>
                    <dd className="font-mono text-slate-900">{rSummary.summary_status}</dd>
                  </div>
                  <div>
                    <dt className="text-slate-700">Replicates (uncensored / total)</dt>
                    <dd className="font-mono text-slate-900">
                      {rSummary.n_uncensored_replicates} / {rSummary.n_total_replicates}
                    </dd>
                  </div>
                  <div>
                    <dt className="text-slate-700">Spread (log10) / SALI-MMP Eligible</dt>
                    <dd className="font-mono text-slate-900">
                      {rSummary.replicate_spread_log10 !== null
                        ? rSummary.replicate_spread_log10.toFixed(3)
                        : "Unavailable"}{" "}
                      · {String(rSummary.eligible_for_default_sali_mmp)}
                    </dd>
                  </div>
                </dl>
              ) : (
                <p className="mt-1 font-mono text-slate-800">
                  Unavailable (no RapidFire IC50 data recorded for this compound).
                </p>
              )}
            </div>

            <div className="rounded border border-slate-200 bg-white p-3">
              <p className="font-semibold text-slate-900">
                PostEra Main CSV Raw Columns (covid_submissions_all_info.csv)
              </p>
              <dl className="mt-1.5 space-y-1 font-mono text-slate-800">
                <div>
                  <dt className="inline font-sans font-semibold text-slate-700">
                    main_csv_r_avg_IC50:{" "}
                  </dt>
                  <dd className="inline">
                    {rRaw.main_csv_r_avg_ic50_raw !== null
                      ? `${rRaw.main_csv_r_avg_ic50_raw} µM`
                      : "Unavailable"}
                  </dd>
                </div>
                <div>
                  <dt className="inline font-sans font-semibold text-slate-700">
                    main_csv_r_curve_IC50:{" "}
                  </dt>
                  <dd className="inline break-all">
                    {rRaw.main_csv_r_curve_ic50_raw ?? "Unavailable"}
                  </dd>
                </div>
                <div>
                  <dt className="inline font-sans font-semibold text-slate-700">
                    r_curve_ic50_parsed_list (µM):{" "}
                  </dt>
                  <dd className="inline">
                    {rRaw.r_curve_ic50_parsed_list.length > 0
                      ? rRaw.r_curve_ic50_parsed_list.join(", ")
                      : "Unavailable (0 parsed values)"}
                  </dd>
                </div>
              </dl>

              {sentinelFlags.mainCsvRAvgUnverifiedSentinel990 ? (
                <div className="mt-2 rounded border border-amber-700 bg-amber-50 p-2 text-amber-950">
                  <strong>Unverified 99.0 Sentinel Alert:</strong> <code>r_avg_IC50 = 99.0</code>{" "}
                  carries no <code>&gt;</code> qualifier in{" "}
                  <code>covid_submissions_all_info.csv</code> and remains an unverified potential
                  upper-bound sentinel until <code>lib/scr/rapidfire_IC50_data.json</code> is
                  checked in T04.
                </div>
              ) : null}
            </div>
          </div>
        </section>
      </div>

      {/* Nephelometry & Counter-Assays */}
      <section
        aria-labelledby="neph-counter-heading"
        className="rounded-lg border border-slate-300 bg-white p-4"
      >
        <h3 id="neph-counter-heading" className="text-sm font-bold text-slate-900">
          Nephelometry (20 / 100 µM Fixed Threshold) &amp; Counter-Assays
        </h3>
        <p className="mt-1 text-xs text-slate-700">
          Nephelometry and trypsin counter-screen readouts are non-convertible to Mpro{" "}
          <code>pIC50</code>. Main-CSV solubility columns are <code>0 / 20,997</code> empty due to
          an upstream PostEra export bug; primary records reside in{" "}
          <code>lib/scr/solubility_data.json</code>.
        </p>

        <div className="mt-3 grid grid-cols-1 gap-3 text-xs lg:grid-cols-2">
          <div className="rounded border border-slate-200 bg-slate-50 p-3">
            <p className="font-semibold text-slate-900">
              Nephelometry Solubility ({nephRaw.solubility_data_json_records.length} JSON record(s))
            </p>
            <p className="mt-1 font-mono text-[11px] text-slate-700">
              main_csv 20uM={nephRaw.main_csv_rel_sol_20_uM_raw ?? "Unavailable"} · 100uM=
              {nephRaw.main_csv_rel_sol_100_uM_raw ?? "Unavailable"} · cdd_mol_id=
              {nephRaw.cdd_mol_id ?? "Unavailable"}
            </p>
            {nephRaw.solubility_data_json_records.length === 0 ? (
              <p className="mt-1.5 font-mono text-slate-700">Unavailable (0 JSON records)</p>
            ) : (
              <ul className="mt-2 space-y-1.5">
                {nephRaw.solubility_data_json_records.map((rec) => (
                  <li
                    key={rec.json_record_index}
                    className="rounded border border-slate-200 bg-white p-2 font-mono text-slate-900"
                  >
                    <div>
                      [{rec.json_record_index}] <strong>{rec.test_concentration_uM} µM</strong> ·
                      readout_555388=
                      <strong>{rec.readout_555388_value}</strong> {rec.readout_555388_note ?? ""} ·
                      qual=
                      <strong>{rec.qualitative_554989_value ?? "null"}</strong>
                    </div>
                    <div className="text-[11px] text-slate-700">
                      cdd_record_id={rec.cdd_record_id} · molecule={rec.molecule} · batch=
                      {rec.batch} · run={rec.run}
                    </div>
                  </li>
                ))}
              </ul>
            )}
          </div>

          <div className="rounded border border-slate-200 bg-slate-50 p-3">
            <p className="font-semibold text-slate-900">Counter-Screen &amp; Biophysical</p>
            <dl className="mt-2 space-y-1.5 font-mono text-slate-900">
              <div>
                <dt className="inline font-sans font-semibold text-slate-700">
                  trypsin_IC50_raw:{" "}
                </dt>
                <dd className="inline">
                  {counterRaw.trypsin_ic50_raw !== null
                    ? `${counterRaw.trypsin_ic50_raw} µM`
                    : "Unavailable"}
                </dd>
              </div>
              <div>
                <dt className="inline font-sans font-semibold text-slate-700">
                  nmr_std_ratio_raw:{" "}
                </dt>
                <dd className="inline">{counterRaw.nmr_std_ratio_raw ?? "Unavailable"}</dd>
              </div>
            </dl>
            {sentinelFlags.trypsinUnverifiedSentinel990 ? (
              <p className="mt-2 rounded border border-amber-700 bg-amber-50 p-2 text-amber-950">
                <strong>Unverified 99.0 Counter-Assay Sentinel:</strong> All 163 non-empty{" "}
                <code>trypsin_IC50</code> rows in the main CSV equal <code>99.0</code> without a{" "}
                <code>&gt;</code> qualifier.
              </p>
            ) : null}
          </div>
        </div>
      </section>
    </div>
  );
}
