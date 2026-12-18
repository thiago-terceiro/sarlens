"""Offline T00B verification suite: upstream provenance, raw-byte integrity, and 25-compound Moonshot audit."""

from __future__ import annotations

import csv
import hashlib
import json
import math
import re
import sys
from collections import Counter
from pathlib import Path
from typing import Any, cast

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from manifest_schema import (
    CompoundIdentity,
    DerivedActivityObservation,
    SourceProvenance,
    assert_no_compound_id_collisions,
    convert_raw_activity,
    resolve_structure_selection,
    summarize_derived_replicates,
)

csv.field_size_limit(10_000_000)

REPO_ROOT = Path(__file__).resolve().parents[2]
PROVENANCE_PATH = REPO_ROOT / "etl" / "fixtures" / "moonshot_source_provenance.json"
EDGE_25_PATH = REPO_ROOT / "etl" / "fixtures" / "moonshot_edge_25.json"

RAW_POSTERA_DIR = (
    REPO_ROOT
    / "etl"
    / "data"
    / "raw"
    / "postera_covid_moonshot_submissions"
    / "06c1a333dd6a6a80846ef57176489ef91ce39771"
)
RAW_ASAP_DIR = (
    REPO_ROOT
    / "etl"
    / "data"
    / "raw"
    / "asap_covid_moonshot_data_clean"
    / "bb7317c5f8c122de5190fbaf7fc9e92d1077841b"
)


def _is_nonempty(val: str) -> bool:
    return bool(val and val.strip() and val.strip().lower() not in {"nan", "none", "null"})


def _load_provenance() -> dict[str, Any]:
    return cast(dict[str, Any], json.loads(PROVENANCE_PATH.read_text(encoding="utf-8")))


def _load_edge_25() -> dict[str, Any]:
    return cast(dict[str, Any], json.loads(EDGE_25_PATH.read_text(encoding="utf-8")))


def _parse_qualifier_value(s: str) -> tuple[str | None, float | None]:
    txt = s.strip()
    if not txt or txt.lower() in {"nan", "none", "null"}:
        return None, None
    m = re.match(r"^(<=|>=|<|>|=)?\s*([+-]?(?:\d+\.?\d*|\.\d+)(?:[eE][+-]?\d+)?)$", txt)
    if not m:
        return "unconvertible_text", None
    return (m.group(1) or "="), float(m.group(2))


def test_source_provenance_validates_against_t00a_schema() -> None:
    prov = _load_provenance()
    assert prov["ticket_id"] == "T00B"
    assert prov["campaign_id"] == "moonshot_mpro"
    assert prov["campaign_slug"] == "moonshot-mpro"
    assert prov["upstream_checksum_policy"]["upstream_sha256_published"] is False
    assert prov["upstream_checksum_policy"]["upstream_md5_published"] is False

    validated = [SourceProvenance.model_validate(src) for src in prov["sources"]]
    assert [src.source_id for src in validated] == [
        "postera_covid_moonshot_submissions",
        "asap_covid_moonshot_data_clean",
    ]
    assert sum(len(src.raw_files) for src in validated) == 5
    for src in validated:
        for rf in src.raw_files:
            assert rf.md5 is None


def test_all_five_raw_artifacts_match_byte_size_sha256_and_git_blob_sha1() -> None:
    prov = _load_provenance()
    file_entries = {
        (src["source_id"], rf["filename"]): rf
        for src in prov["sources"]
        for rf in src["raw_files"]
    }
    assert len(prov["retrieval_audit"]) == 5

    for audit_row in prov["retrieval_audit"]:
        key = (audit_row["source_id"], audit_row["filename"])
        rf = file_entries[key]
        path = REPO_ROOT / audit_row["local_relative_path"]
        assert path.exists(), f"Missing pinned raw artifact: {path}"
        raw = path.read_bytes()
        assert not raw.startswith(b"version https://git-lfs.github.com/spec/")

        sha256 = hashlib.sha256(raw).hexdigest()
        blob_sha1 = hashlib.sha1(f"blob {len(raw)}\0".encode("ascii") + raw).hexdigest()

        assert len(raw) == rf["byte_size"] == audit_row["upstream_byte_size"] == audit_row["local_byte_size"]
        assert sha256 == rf["sha256"]
        assert blob_sha1 == audit_row["upstream_git_blob_sha1"] == audit_row["local_git_blob_sha1"]
        assert audit_row["git_blob_sha1_verified"] is True
        assert audit_row["byte_size_verified"] is True


def test_edge_25_provenance_ref_and_identities_consistent() -> None:
    prov = _load_provenance()
    edge = _load_edge_25()

    prov_hashes = {
        rf["filename"]: rf["sha256"]
        for src in prov["sources"]
        for rf in src["raw_files"]
    }
    assert edge["provenance_ref"]["file_sha256_by_filename"] == prov_hashes
    assert edge["sampling_methodology"]["sample_size"] == 25
    assert edge["sampling_methodology"]["extrapolation_prohibited"] is True

    compounds = edge["compounds"]
    assert len(compounds) == 25

    identities = [CompoundIdentity.model_validate(c["identity"]) for c in compounds]
    assert_no_compound_id_collisions(identities)


def test_edge_25_records_trace_verbatim_to_immutable_raw_files() -> None:
    edge = _load_edge_25()

    # Load exact row lookup maps only for traced indices
    main_needed: dict[int, list[str]] = {}
    susp_needed: dict[int, list[str]] = {}
    asap_nc_needed: dict[int, list[str]] = {}
    asap_ach_needed: dict[int, list[str]] = {}

    for comp in edge["compounds"]:
        for tr in comp["source_trace"]:
            fn = tr["filename"]
            if fn == "covid_submissions_all_info.csv":
                main_needed.setdefault(tr["csv_data_row_index"], None)  # type: ignore[arg-type]
            elif fn == "suspected_SMILES.csv":
                susp_needed.setdefault(tr["csv_data_row_index"], None)  # type: ignore[arg-type]
            elif fn == "cdd_noncovalent_dates_2023_10_18_filt.csv":
                asap_nc_needed.setdefault(tr["csv_data_row_index"], None)  # type: ignore[arg-type]
            elif fn == "cdd_achiral_enantiopure_dates_2023_10_18_filt.csv":
                asap_ach_needed.setdefault(tr["csv_data_row_index"], None)  # type: ignore[arg-type]

    def read_targeted(path: Path, targets: dict[int, list[str]]) -> tuple[list[str], dict[int, list[str]]]:
        max_row = max(targets) if targets else 0
        out: dict[int, list[str]] = {}
        with path.open("r", encoding="utf-8", newline="") as fh:
            rd = csv.reader(fh)
            hdr = next(rd)
            for idx, row in enumerate(rd, start=1):
                if idx in targets:
                    out[idx] = row
                if idx >= max_row and len(out) == len(targets):
                    break
        return hdr, out

    m_hdr, m_rows = read_targeted(RAW_POSTERA_DIR / "covid_submissions_all_info.csv", main_needed)
    s_hdr, s_rows = read_targeted(RAW_POSTERA_DIR / "suspected_SMILES.csv", susp_needed)
    an_hdr, an_rows = read_targeted(RAW_ASAP_DIR / "cdd_noncovalent_dates_2023_10_18_filt.csv", asap_nc_needed)
    aa_hdr, aa_rows = read_targeted(RAW_ASAP_DIR / "cdd_achiral_enantiopure_dates_2023_10_18_filt.csv", asap_ach_needed)
    sol_raw = json.loads((RAW_POSTERA_DIR / "lib/scr/solubility_data.json").read_text(encoding="utf-8"))

    m_cid_i = m_hdr.index("CID")
    m_smi_i = m_hdr.index("SMILES")
    m_favg_i = m_hdr.index("f_avg_IC50")
    m_ravg_i = m_hdr.index("r_avg_IC50")
    s_bid_i = s_hdr.index("batch_ID")
    s_reg_i = s_hdr.index("registration_SMILES")
    s_susp_i = s_hdr.index("suspected_SMILES")
    s_weiz_i = s_hdr.index("ProteaseAssay_Fluorescence_Dose-Response_Weizmann: IC50 (µM)")
    an_id_i = an_hdr.index("Canonical_PostEra_ID")
    an_ic50_i = an_hdr.index("IC50_(µM)")
    aa_id_i = aa_hdr.index("Canonical_PostEra_ID")

    for comp in edge["compounds"]:
        src_id = comp["identity"]["source_compound_id"]
        traces_by_fn: dict[str, list[dict]] = {}
        for tr in comp["source_trace"]:
            traces_by_fn.setdefault(tr["filename"], []).append(tr)

        main_traces = traces_by_fn["covid_submissions_all_info.csv"]
        raw_m = m_rows[main_traces[0]["csv_data_row_index"]]
        assert raw_m[m_cid_i].strip() == src_id
        assert raw_m[m_smi_i].strip() == comp["observed_structures"]["main_csv_smiles_raw"]
        assert (raw_m[m_favg_i].strip() or None) == comp["observed_raw_measurements"]["moonshot_fluorescence_mpro"]["main_csv_f_avg_ic50_raw"]
        assert (raw_m[m_ravg_i].strip() or None) == comp["observed_raw_measurements"]["moonshot_rapidfire_mpro"]["main_csv_r_avg_ic50_raw"]

        susp_recs = comp["observed_raw_measurements"]["moonshot_fluorescence_mpro"]["suspected_csv_weizmann_rows"]
        if susp_recs:
            s_traces = traces_by_fn["suspected_SMILES.csv"]
            assert len(susp_recs) == len(s_traces)
            raw_s0 = s_rows[s_traces[0]["csv_data_row_index"]]
            assert raw_s0[s_bid_i].strip() == src_id
            assert raw_s0[s_reg_i].strip() == comp["observed_structures"]["registration_smiles_raw"]
            assert raw_s0[s_susp_i].strip() == comp["observed_structures"]["suspected_smiles_raw"]
            for rec, tr in zip(susp_recs, s_traces, strict=True):
                raw_s = s_rows[tr["csv_data_row_index"]]
                assert (raw_s[s_weiz_i].strip() or None) == rec["weizmann_ic50_uM_raw"]

        asap_recs = comp["observed_raw_measurements"]["moonshot_fluorescence_mpro"]["asap_noncovalent_rows"]
        if asap_recs:
            a_traces = traces_by_fn["cdd_noncovalent_dates_2023_10_18_filt.csv"]
            assert len(asap_recs) == len(a_traces)
            for rec, tr in zip(asap_recs, a_traces, strict=True):
                raw_a = an_rows[tr["csv_data_row_index"]]
                assert raw_a[an_id_i].strip() == src_id
                assert raw_a[an_ic50_i].strip() == rec["ic50_uM_raw"]

            for tr in traces_by_fn.get("cdd_achiral_enantiopure_dates_2023_10_18_filt.csv", []):
                assert aa_rows[tr["csv_data_row_index"]][aa_id_i].strip() == src_id

        sol_recs = comp["observed_raw_measurements"]["nephelometry_solubility"]["solubility_data_json_records"]
        for rec in sol_recs:
            raw_sol = sol_raw[rec["json_record_index"]]
            assert raw_sol["id"] == rec["cdd_record_id"]
            assert raw_sol["molecule"] == rec["molecule"]
            assert raw_sol["readouts"]["554984"]["value"] == rec["test_concentration_uM"]
            assert raw_sol["readouts"]["555388"]["value"] == rec["readout_555388_value"]


def test_full_dataset_audit_counts_reproducible() -> None:
    summary = _load_edge_25()["dataset_audit_summary"]

    # Stream main CSV and verify exact key counts
    with (RAW_POSTERA_DIR / "covid_submissions_all_info.csv").open("r", encoding="utf-8", newline="") as fh:
        rd = csv.reader(fh)
        header = next(rd)
        assert len(header) == summary["covid_submissions_all_info.csv"]["total_columns"]
        cid_i = header.index("CID")
        favg_i = header.index("f_avg_IC50")
        ravg_i = header.index("r_avg_IC50")
        sol20_i = header.index("relative_solubility_at_20_uM")
        sol100_i = header.index("relative_solubility_at_100_uM")
        nmr_i = header.index("NMR_std_ratio")
        tryp_i = header.index("trypsin_IC50")

        rows = 0
        cids: list[str] = []
        f_cnt = r_cnt = dual_cnt = sol20_cnt = sol100_cnt = nmr_cnt = tryp_cnt = 0
        for row in rd:
            rows += 1
            cid = row[cid_i].strip()
            cids.append(cid)
            has_f = _is_nonempty(row[favg_i])
            has_r = _is_nonempty(row[ravg_i])
            if has_f:
                f_cnt += 1
            if has_r:
                r_cnt += 1
            if has_f and has_r:
                dual_cnt += 1
            if _is_nonempty(row[sol20_i]):
                sol20_cnt += 1
            if _is_nonempty(row[sol100_i]):
                sol100_cnt += 1
            if _is_nonempty(row[nmr_i]):
                nmr_cnt += 1
            if _is_nonempty(row[tryp_i]):
                tryp_cnt += 1

    m_sum = summary["covid_submissions_all_info.csv"]
    assert rows == m_sum["total_data_rows"] == 20997
    assert len(set(cids)) == m_sum["unique_cids"] == 20996
    assert sum(1 for v in Counter(cids).values() if v > 1) == m_sum["duplicate_cids_count"] == 1
    assert f_cnt == m_sum["f_avg_ic50_nonempty_rows"] == 2260
    assert r_cnt == m_sum["r_avg_ic50_nonempty_rows"] == 877
    assert dual_cnt == m_sum["dual_f_and_r_ic50_cids"] == 662
    assert sol20_cnt == m_sum["relative_solubility_at_20_uM_nonempty"] == 0
    assert sol100_cnt == m_sum["relative_solubility_at_100_uM_nonempty"] == 0
    assert nmr_cnt == m_sum["nmr_std_ratio_nonempty"] == 0
    assert tryp_cnt == m_sum["trypsin_ic50_nonempty"] == 163

    # Suspected SMILES CSV
    with (RAW_POSTERA_DIR / "suspected_SMILES.csv").open("r", encoding="utf-8", newline="") as fh:
        s_rows = list(csv.DictReader(fh))
    s_sum = summary["suspected_SMILES.csv"]
    assert len(s_rows) == s_sum["total_data_rows"] == 2882
    assert len({r["batch_ID"].strip() for r in s_rows}) == s_sum["unique_batch_ids"] == 2641
    assert dict(Counter(r["why_suspected_SMILES"].strip() for r in s_rows)) == {"shipment_SMILES": 2882}

    # Solubility JSON
    sol_records = json.loads((RAW_POSTERA_DIR / "lib/scr/solubility_data.json").read_text(encoding="utf-8"))
    assert len(sol_records) == summary["lib/scr/solubility_data.json"]["total_records"] == 2880
    assert len({r["molecule"] for r in sol_records}) == summary["lib/scr/solubility_data.json"]["unique_cdd_molecules"] == 762

    # ASAP clean CSVs
    with (RAW_ASAP_DIR / "cdd_noncovalent_dates_2023_10_18_filt.csv").open("r", encoding="utf-8", newline="") as fh:
        an_rows = list(csv.DictReader(fh))
    assert len(an_rows) == summary["cdd_noncovalent_dates_2023_10_18_filt.csv"]["total_data_rows"] == 2146
    assert dict(Counter(r["Semiquant"].strip() for r in an_rows)) == {"Weak": 670, "Quant": 1450, "Strong": 26}

    with (RAW_ASAP_DIR / "cdd_achiral_enantiopure_dates_2023_10_18_filt.csv").open("r", encoding="utf-8", newline="") as fh:
        aa_rows = list(csv.DictReader(fh))
    assert len(aa_rows) == summary["cdd_achiral_enantiopure_dates_2023_10_18_filt.csv"]["total_data_rows"] == 803
    assert dict(Counter(r["Semiquant"].strip() for r in aa_rows)) == {"Weak": 338, "Quant": 462, "Strong": 3}


def test_edge_25_covers_all_required_t00b_categories_and_invariants() -> None:
    edge = _load_edge_25()
    compounds = edge["compounds"]

    all_tags = {t for c in compounds for t in c["edge_case_tags"]}
    required_tags = {
        "diverging_suspected_unknown_absolute_stereo",
        "diverging_suspected_known_relative_stereo",
        "defined_single_isomer",
        "unresolved_mixture_racemate",
        "dual_fluorescence_and_rapidfire",
        "covalent_warhead_vs_asap_noncovalent_contradiction",
        "covalent_warhead_acrylamide",
        "covalent_warhead_nitrile",
        "censored_upper_ic50_to_lower_pic50",
        "censored_lower_ic50_to_upper_pic50",
        "unconvertible_qualitative_ic50_text",
        "conflicting_replicates_fluorescence",
        "conflicting_replicates_rapidfire",
        "nephelometry_20_100_uM_low",
        "nephelometry_20_100_uM_high",
        "invalid_smiles_upstream_defect",
    }
    assert required_tags.issubset(all_tags)

    # Hard T00B AC-3 guardrails across all 25 compounds
    for comp in compounds:
        cid = comp["identity"]["source_compound_id"]

        # 1. Zero unverified chirality_cliff_unknown_abs classifications; missing provenance != False
        chiral = comp["observed_chiral_provenance"]
        assert chiral["chiral_separation_performed"] is None
        assert chiral["chiral_separation_performed"] is not False
        assert chiral["chiral_separation_batch_id_available"] is False
        assert chiral["enantiomer_fraction_label_available"] is False
        assert chiral["chiral_provenance_confidence"] == "none"
        assert chiral["eligible_for_chirality_cliff_unknown_abs"] is False

        # 2. CSV warhead flags NEVER fabricate crystallographic observed_covalent_linkage
        assert comp["observed_mechanism_flags"]["covalent_linkage_status_from_csv"] == "unknown"

        # 3. Raw structure selection parity + invalid_smiles exclusion
        sel = comp["contract_evaluation"]["structure_selection"]
        if cid == "JON-UIO-82a15e73-12":
            assert sel["excluded_reason"] == "invalid_smiles"
            assert sel["selected_smiles_raw"] is None
            # Explicitly verify resolve_structure_selection reproduces this
            re_sel = resolve_structure_selection(
                registration_smiles_raw=comp["observed_structures"]["registration_smiles_raw"],
                registration_valid=False,
                suspected_smiles_raw=None,
                suspected_valid=False,
            )
            assert re_sel.model_dump() == sel

        # 4. Protocol isolation & non-overwriting of Fluorescence vs RapidFire
        f_summary = comp["contract_evaluation"]["fluorescence_weizmann_replicate_summary"]
        r_summary = comp["contract_evaluation"]["rapidfire_replicate_summary"]
        if "dual_fluorescence_and_rapidfire" in comp["edge_case_tags"]:
            f_raw = comp["observed_raw_measurements"]["moonshot_fluorescence_mpro"]["main_csv_f_avg_ic50_raw"]
            r_raw = comp["observed_raw_measurements"]["moonshot_rapidfire_mpro"]["main_csv_r_avg_ic50_raw"]
            assert f_raw is not None and r_raw is not None
            assert comp["contract_evaluation"]["main_f_avg_derived"] is not None
            assert r_summary is not None

        # 5. Replicate summary parity & censoring polarity checks
        if f_summary is not None:
            weiz_rows = comp["observed_raw_measurements"]["moonshot_fluorescence_mpro"]["suspected_csv_weizmann_rows"]
            obs: list[DerivedActivityObservation] = []
            for sr in weiz_rows:
                raw_val = sr["weizmann_ic50_uM_raw"]
                if not raw_val:
                    continue
                q, v = _parse_qualifier_value(raw_val)
                if q in ("=", "<", ">", "<=", ">=") and v is not None and v > 0:
                    d = convert_raw_activity(
                        raw_measurement_type="ic50",
                        raw_value=v,
                        raw_units="uM",
                        raw_qualifier=q,
                    )
                    if q in (">", ">="):
                        assert d.derived_qualifier == "<" and d.is_censored is True
                    elif q in ("<", "<="):
                        assert d.derived_qualifier == ">" and d.is_censored is True
                    obs.append(
                        DerivedActivityObservation(
                            measurement_id=f"susp_row_{sr['csv_data_row_index']}",
                            derived_value=d.derived_value,
                            derived_qualifier=d.derived_qualifier,
                        )
                    )
                elif q == "unconvertible_text":
                    with pytest.raises(ValueError):
                        convert_raw_activity(
                            raw_measurement_type="ic50",
                            raw_value=None,
                            raw_units="uM",
                            raw_qualifier="unknown",
                        )
            res = summarize_derived_replicates(obs)
            assert res.model_dump() == f_summary
            if f_summary["summary_status"] in ("censored_upper_bound", "censored_lower_bound", "conflicting_censored_bounds"):
                assert f_summary["eligible_for_default_sali_mmp"] is False

        if "conflicting_replicates_fluorescence" in comp["edge_case_tags"]:
            assert f_summary is not None
            assert f_summary["replicate_conflict_flag"] is True
            assert f_summary["replicate_spread_log10"] > 0.5

        if "conflicting_replicates_rapidfire" in comp["edge_case_tags"]:
            assert r_summary is not None
            assert r_summary["replicate_conflict_flag"] is True
            assert r_summary["replicate_spread_log10"] > 0.5

        # 6. Nephelometry measurements never convert to derived pIC50
        sol_recs = comp["observed_raw_measurements"]["nephelometry_solubility"]["solubility_data_json_records"]
        if sol_recs:
            for srec in sol_recs:
                with pytest.raises(ValueError, match="Non-convertible measurement type"):
                    convert_raw_activity(
                        raw_measurement_type="nephelometry_solubility",
                        raw_value=srec["readout_555388_value"],
                        raw_units="uM_threshold",
                        raw_qualifier="=",
                    )

        # 7. Counter-assay trypsin_ic50 never converts to derived pIC50
        tryp_raw = comp["observed_raw_measurements"]["counter_and_biophysical"]["trypsin_ic50_raw"]
        if tryp_raw:
            with pytest.raises(ValueError, match="Non-convertible measurement type"):
                convert_raw_activity(
                    raw_measurement_type="trypsin_ic50",
                    raw_value=float(tryp_raw),
                    raw_units="uM",
                    raw_qualifier="=",
                )


def test_censoring_polarity_inversion_explicit_moonshot_values() -> None:
    edge = _load_edge_25()
    by_cid = {c["identity"]["source_compound_id"]: c for c in edge["compounds"]}

    # Upper-censored IC50 (> 99.5 uM) -> lower-censored pIC50 (< 4.002177)
    upper = by_cid["AAR-POS-5507155c-1"]["contract_evaluation"]["fluorescence_weizmann_replicate_summary"]
    assert upper["summary_status"] == "censored_upper_bound"
    assert upper["derived_qualifier"] == "<"
    assert math.isclose(upper["derived_value"], 6.0 - math.log10(99.5), rel_tol=0.0, abs_tol=1e-12)
    assert upper["eligible_for_default_sali_mmp"] is False

    # Lower-censored IC50 (< 0.05 uM) -> upper-censored pIC50 (> 7.30103)
    lower = by_cid["ALP-POS-c59291d4-5"]["contract_evaluation"]["fluorescence_weizmann_replicate_summary"]
    assert lower["summary_status"] == "censored_lower_bound"
    assert lower["derived_qualifier"] == ">"
    assert math.isclose(lower["derived_value"], 6.0 - math.log10(0.05), rel_tol=0.0, abs_tol=1e-12)
    assert lower["eligible_for_default_sali_mmp"] is False

    # Qualitative text '(IC50 could not be calculated)' produces zero fluorescence derived summary
    unconv = by_cid["ALP-POS-79636100-2"]
    assert unconv["observed_raw_measurements"]["moonshot_fluorescence_mpro"]["suspected_csv_weizmann_rows"][0]["weizmann_ic50_uM_raw"] == "(IC50 could not be calculated)"
    assert unconv["contract_evaluation"]["fluorescence_weizmann_replicate_summary"] is None

    # Upstream qualifier stripping in covid_submissions_all_info.csv vs suspected_SMILES.csv
    for upper_cid in ("AAR-POS-5507155c-1", "AAR-RCN-28a8122f-1", "AAR-RCN-78cf61f7-1"):
        rec = by_cid[upper_cid]
        assert math.isclose(float(rec["observed_raw_measurements"]["moonshot_fluorescence_mpro"]["main_csv_f_avg_ic50_raw"]), 99.5, abs_tol=1e-9)
        assert rec["observed_raw_measurements"]["moonshot_fluorescence_mpro"]["suspected_csv_weizmann_rows"][0]["weizmann_ic50_uM_raw"] == "> 99.5"

    lower_rec = by_cid["ALP-POS-c59291d4-5"]
    assert math.isclose(float(lower_rec["observed_raw_measurements"]["moonshot_fluorescence_mpro"]["main_csv_f_avg_ic50_raw"]), 0.05, abs_tol=1e-9)
    assert lower_rec["observed_raw_measurements"]["moonshot_fluorescence_mpro"]["suspected_csv_weizmann_rows"][0]["weizmann_ic50_uM_raw"] == "< 0.0500"

    # Upstream covalent warhead vs ASAP noncovalent contradiction preserved verbatim
    contra = by_cid["AAR-POS-d2a4d1df-27"]
    assert contra["observed_mechanism_flags"]["chloroacetamide"] == "True"
    assert contra["observed_mechanism_flags"]["present_in_asap_cdd_noncovalent"] is True
    assert contra["observed_mechanism_flags"]["covalent_linkage_status_from_csv"] == "unknown"


def test_unavailable_chiral_provenance_does_not_imply_no_chiral_separation() -> None:
    edge = _load_edge_25()
    checked_stereo_subsets = set()
    for comp in edge["compounds"]:
        chiral = comp["observed_chiral_provenance"]
        if (
            chiral["chiral_separation_batch_id_available"] is False
            and chiral["enantiomer_fraction_label_available"] is False
            and chiral["chiral_provenance_confidence"] == "none"
        ):
            assert chiral["chiral_separation_performed"] is None
            assert chiral["chiral_separation_performed"] is not False
            assert chiral["eligible_for_chirality_cliff_unknown_abs"] is False
            stereo = comp["contract_evaluation"]["effective_stereo_status"]
            if stereo in ("unknown_absolute_stereo", "known_relative_stereo"):
                checked_stereo_subsets.add(stereo)
    assert checked_stereo_subsets == {"unknown_absolute_stereo", "known_relative_stereo"}


@pytest.mark.parametrize("compound_index", range(25))
def test_per_compound_identity_and_hygiene_invariants(compound_index: int) -> None:
    comp = _load_edge_25()["compounds"][compound_index]
    ident = CompoundIdentity.model_validate(comp["identity"])
    assert ident.compound_id == f"moonshot-mpro:{ident.source_compound_id}"
    assert len(comp["source_trace"]) >= 1
    assert comp["observed_chiral_provenance"]["chiral_separation_performed"] is None
    assert comp["observed_chiral_provenance"]["eligible_for_chirality_cliff_unknown_abs"] is False
    assert comp["observed_mechanism_flags"]["covalent_linkage_status_from_csv"] == "unknown"
