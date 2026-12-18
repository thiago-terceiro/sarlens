"""Offline unit tests for T00A manifest schema, isolation, path/URL hardening, and contract helpers.

All fixtures and identifiers in this module are strictly synthetic and require zero network access.
"""

from __future__ import annotations

import math
import sys
from datetime import UTC, datetime, timedelta, timezone
from pathlib import Path
from typing import Any

import pytest
from pydantic import ValidationError

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from manifest_schema import (
    ARTIFACT_CLASS_SPECS,
    ArtifactClass,
    ArtifactEntry,
    CampaignManifest,
    CompoundIdentity,
    CompoundIdentityPolicy,
    CountExclusionAudit,
    DerivedActivityObservation,
    ExclusionRecord,
    LatestPointer,
    MmpCohortKey,
    MpoEndpointSpec,
    OpenBindReconciliation,
    PipelineProvenance,
    ScientificMissingnessCounts,
    ScopedMmpCohortKey,
    SourceFileChecksum,
    SourceProvenance,
    assert_no_compound_id_collisions,
    convert_raw_activity,
    evaluate_mpo_desirability,
    evaluate_mpo_score,
    make_compound_id,
    make_mmpdb_cache_key,
    make_mmpdb_filename,
    parse_compound_id,
    resolve_structure_selection,
    summarize_derived_replicates,
    validate_manifest_registry,
)

SYNTH_GIT_SHA = "a" * 40
SYNTH_ETL_SHA = "1234abcd" + ("0" * 32)
SYNTH_SHA256_A = "b" * 64
SYNTH_SHA256_B = "c" * 64
SYNTH_SHA256_C = "d" * 64
SYNTH_SHA256_D = "e" * 64
SYNTH_SHA256_E = "1" * 64
SYNTH_MD5 = "f" * 32
SYNTH_UTC = datetime(2026, 12, 3, 12, 0, 0, tzinfo=UTC)


def _make_synthetic_mpro_manifest_dict() -> dict[str, Any]:
    campaign_id = "moonshot_mpro_v1"
    campaign_slug = "moonshot-mpro"
    etl_version = "moonshot-mpro-20261203-1234abcd"
    non_cov_key = MmpCohortKey(
        assay_protocol="moonshot_fluorescence_mpro",
        protein_construct="SARS2_MPRO_WT",
        inhibition_mechanism="non_covalent",
    )
    cov_key = MmpCohortKey(
        assay_protocol="moonshot_fluorescence_mpro",
        protein_construct="SARS2_MPRO_WT",
        inhibition_mechanism="covalent",
    )
    return {
        "schema_version": "1.0.0",
        "campaign_id": campaign_id,
        "campaign_slug": campaign_slug,
        "etl_version": etl_version,
        "crystallized_target_id": "SARS2_MPRO",
        "surrogate_for_target_id": None,
        "default_assay_protocol": "moonshot_fluorescence_mpro",
        "default_protein_construct": "SARS2_MPRO_WT",
        "identity_policy": {
            "scheme": "campaign_slug_prefixed_v1",
            "delimiter": ":",
            "campaign_slug": campaign_slug,
            "source_id_preserved_verbatim": True,
            "derived_from_chemical_structure": False,
        },
        "sources": [
            {
                "source_id": "synthetic_moonshot_csv",
                "source_kind": "git_repository",
                "repository_url": "https://example.org/synthetic/moonshot-submissions",
                "git_commit_sha": SYNTH_GIT_SHA,
                "zenodo_record_id": None,
                "license_spdx": "CC0-1.0",
                "attribution_text": "Synthetic test fixture mimicking CC0-1.0 source layout.",
                "raw_files": [
                    {
                        "filename": "synthetic_submissions.csv",
                        "sha256": SYNTH_SHA256_A,
                        "md5": SYNTH_MD5,
                        "byte_size": 1024,
                    }
                ],
            }
        ],
        "pipeline": {
            "etl_version": etl_version,
            "etl_git_sha": SYNTH_ETL_SHA,
            "python_version": "3.12.7",
            "rdkit_version": "2025.03.1",
            "chembl_structure_pipeline_version": "1.2.2",
            "mmpdb_version": "3.2",
            "biotite_version": "1.1.0",
            "executed_at_utc": SYNTH_UTC,
        },
        "counts": {
            "raw_input_rows": 100,
            "post_standardization_compounds": 92,
            "excluded_records_total": 8,
            "exclusions_by_reason": [
                {"reason_code": "invalid_smiles", "count": 3, "notes": "Synthetic invalid test rows"},
                {"reason_code": "stereo_provenance_insufficient", "count": 5, "notes": None},
            ],
            "missingness": {
                "missing_activity_count": 4,
                "censored_activity_count": 11,
                "unknown_mechanism_count": 2,
                "unavailable_chiral_provenance_count": 5,
                "invalid_record_count": 3,
            },
            "reconciliation": None,
        },
        "artifacts": [
            {
                "artifact_class": "catalog",
                "relative_path": "catalog.json.br",
                "raw_bytes": 50000,
                "compressed_bytes": 12000,
                "content_type": "application/json; charset=utf-8",
                "content_encoding": "br",
                "sha256": SYNTH_SHA256_B,
                "mmp_cohort_key": None,
            },
            {
                "artifact_class": "mmpdb_archive",
                "relative_path": make_mmpdb_filename(
                    campaign_id, campaign_slug, non_cov_key, etl_version
                ),
                "raw_bytes": 80000,
                "compressed_bytes": 24000,
                "content_type": "application/octet-stream",
                "content_encoding": "gzip",
                "sha256": SYNTH_SHA256_C,
                "mmp_cohort_key": non_cov_key.model_dump(),
            },
            {
                "artifact_class": "mmpdb_archive",
                "relative_path": make_mmpdb_filename(
                    campaign_id, campaign_slug, cov_key, etl_version
                ),
                "raw_bytes": 40000,
                "compressed_bytes": 13000,
                "content_type": "application/octet-stream",
                "content_encoding": "gzip",
                "sha256": SYNTH_SHA256_D,
                "mmp_cohort_key": cov_key.model_dump(),
            },
            {
                "artifact_class": "runtime_wasm",
                "relative_path": "runtime/rdkit-2025.03.1/RDKit_minimal.wasm",
                "raw_bytes": 6910000,
                "compressed_bytes": 6910000,
                "content_type": "application/wasm",
                "content_encoding": "identity",
                "sha256": SYNTH_SHA256_E,
                "mmp_cohort_key": None,
            },
        ],
    }


def _make_synthetic_openbind_manifest_dict() -> dict[str, Any]:
    campaign_id = "openbind_ev2a_v2"
    campaign_slug = "openbind-ev2a"
    etl_version = "openbind-ev2a-20261203-1234abcd"
    cohort_key = MmpCohortKey(
        assay_protocol="openbind_gci_wavesystem",
        protein_construct="CVA16_2A_FL",
        inhibition_mechanism="non_covalent",
    )
    return {
        "schema_version": "1.0.0",
        "campaign_id": campaign_id,
        "campaign_slug": campaign_slug,
        "etl_version": etl_version,
        "crystallized_target_id": "CVA16_2A",
        "surrogate_for_target_id": "EV-A71_2A",
        "default_assay_protocol": "openbind_gci_wavesystem",
        "default_protein_construct": "CVA16_2A_FL",
        "identity_policy": {
            "scheme": "campaign_slug_prefixed_v1",
            "delimiter": ":",
            "campaign_slug": campaign_slug,
            "source_id_preserved_verbatim": True,
            "derived_from_chemical_structure": False,
        },
        "sources": [
            {
                "source_id": "synthetic_openbind_zenodo",
                "source_kind": "zenodo_record",
                "repository_url": "https://zenodo.org/records/99999999",
                "git_commit_sha": None,
                "zenodo_record_id": "99999999",
                "license_spdx": "CC0-1.0",
                "attribution_text": "Synthetic test fixture for Zenodo record provenance validation.",
                "raw_files": [
                    {
                        "filename": "synthetic_openbind.zip",
                        "sha256": SYNTH_SHA256_A,
                        "md5": None,
                        "byte_size": 2048,
                    }
                ],
            }
        ],
        "pipeline": {
            "etl_version": etl_version,
            "etl_git_sha": SYNTH_ETL_SHA,
            "python_version": "3.12.7",
            "rdkit_version": "2025.03.1",
            "chembl_structure_pipeline_version": None,
            "mmpdb_version": "3.2",
            "biotite_version": "1.1.0",
            "executed_at_utc": SYNTH_UTC,
        },
        "counts": {
            "raw_input_rows": 130,
            "post_standardization_compounds": 100,
            "excluded_records_total": 10,
            "exclusions_by_reason": [
                {"reason_code": "failed_rmsd_qc", "count": 10, "notes": "Synthetic QC count"},
            ],
            "missingness": {
                "missing_activity_count": 15,
                "censored_activity_count": 0,
                "unknown_mechanism_count": 0,
                "unavailable_chiral_provenance_count": 4,
                "invalid_record_count": 0,
            },
            "reconciliation": {
                "unique_compounds": 100,
                "crystal_binding_events": 130,
                "gci_affinity_compounds": 85,
                "posebusters_valid_events": 120,
                "curated_samples_used_in_analysis": 70,
                "compound_groups": 72,
                "posebusters_valid_final_compounds": 68,
                "derived_event_pkd_rows": 90,
            },
        },
        "artifacts": [
            {
                "artifact_class": "receptor_ref",
                "relative_path": "receptor_ref.bcif.gz",
                "raw_bytes": 120000,
                "compressed_bytes": 32000,
                "content_type": "application/octet-stream",
                "content_encoding": "gzip",
                "sha256": SYNTH_SHA256_B,
                "mmp_cohort_key": None,
            },
            {
                "artifact_class": "mmpdb_archive",
                "relative_path": make_mmpdb_filename(
                    campaign_id, campaign_slug, cohort_key, etl_version
                ),
                "raw_bytes": 60000,
                "compressed_bytes": 18000,
                "content_type": "application/octet-stream",
                "content_encoding": "gzip",
                "sha256": SYNTH_SHA256_C,
                "mmp_cohort_key": cohort_key.model_dump(),
            },
        ],
    }


def _valid_artifact_entry_dict(
    artifact_class: ArtifactClass,
    *,
    gzip_fallback: bool = False,
) -> dict[str, Any]:
    if artifact_class == "manifest":
        return {
            "artifact_class": "manifest",
            "relative_path": "manifest.json",
            "raw_bytes": 1000,
            "compressed_bytes": 1000,
            "content_type": "application/json; charset=utf-8",
            "content_encoding": "identity",
            "sha256": SYNTH_SHA256_A,
            "mmp_cohort_key": None,
        }
    if artifact_class == "catalog":
        return {
            "artifact_class": "catalog",
            "relative_path": "catalog.json.gz" if gzip_fallback else "catalog.json.br",
            "raw_bytes": 2000,
            "compressed_bytes": 800,
            "content_type": "application/json; charset=utf-8",
            "content_encoding": "gzip" if gzip_fallback else "br",
            "sha256": SYNTH_SHA256_A,
            "mmp_cohort_key": None,
        }
    if artifact_class == "mmp_sali_edges":
        return {
            "artifact_class": "mmp_sali_edges",
            "relative_path": "mmp_sali_edges.json.gz" if gzip_fallback else "mmp_sali_edges.json.br",
            "raw_bytes": 2000,
            "compressed_bytes": 800,
            "content_type": "application/json; charset=utf-8",
            "content_encoding": "gzip" if gzip_fallback else "br",
            "sha256": SYNTH_SHA256_A,
            "mmp_cohort_key": None,
        }
    if artifact_class == "morgan_fp_topo":
        return {
            "artifact_class": "morgan_fp_topo",
            "relative_path": (
                "morgan_fp_2048_topo.bin.gz" if gzip_fallback else "morgan_fp_2048_topo.bin.br"
            ),
            "raw_bytes": 4096,
            "compressed_bytes": 1024,
            "content_type": "application/octet-stream",
            "content_encoding": "gzip" if gzip_fallback else "br",
            "sha256": SYNTH_SHA256_A,
            "mmp_cohort_key": None,
        }
    if artifact_class == "morgan_fp_chiral":
        return {
            "artifact_class": "morgan_fp_chiral",
            "relative_path": (
                "morgan_fp_2048_chiral.bin.gz" if gzip_fallback else "morgan_fp_2048_chiral.bin.br"
            ),
            "raw_bytes": 4096,
            "compressed_bytes": 1024,
            "content_type": "application/octet-stream",
            "content_encoding": "gzip" if gzip_fallback else "br",
            "sha256": SYNTH_SHA256_A,
            "mmp_cohort_key": None,
        }
    if artifact_class == "receptor_ref":
        return {
            "artifact_class": "receptor_ref",
            "relative_path": "receptor_ref.bcif.gz",
            "raw_bytes": 10000,
            "compressed_bytes": 3000,
            "content_type": "application/octet-stream",
            "content_encoding": "gzip",
            "sha256": SYNTH_SHA256_A,
            "mmp_cohort_key": None,
        }
    if artifact_class == "ligands_aligned_pack":
        return {
            "artifact_class": "ligands_aligned_pack",
            "relative_path": "ligands_aligned.pack.json.gz",
            "raw_bytes": 10000,
            "compressed_bytes": 3000,
            "content_type": "application/json; charset=utf-8",
            "content_encoding": "gzip",
            "sha256": SYNTH_SHA256_A,
            "mmp_cohort_key": None,
        }
    if artifact_class == "holo_structure":
        return {
            "artifact_class": "holo_structure",
            "relative_path": "holo/MPRO_SYNTH_001.bcif.gz",
            "raw_bytes": 10000,
            "compressed_bytes": 3000,
            "content_type": "application/octet-stream",
            "content_encoding": "gzip",
            "sha256": SYNTH_SHA256_A,
            "mmp_cohort_key": None,
        }
    if artifact_class == "mmpdb_archive":
        key = MmpCohortKey(
            assay_protocol="moonshot_fluorescence_mpro",
            protein_construct="SARS2_MPRO_WT",
            inhibition_mechanism="non_covalent",
        )
        return {
            "artifact_class": "mmpdb_archive",
            "relative_path": make_mmpdb_filename(
                "moonshot_mpro_v1",
                "moonshot-mpro",
                key,
                "moonshot-mpro-20261203-1234abcd",
            ),
            "raw_bytes": 10000,
            "compressed_bytes": 3000,
            "content_type": "application/octet-stream",
            "content_encoding": "gzip",
            "sha256": SYNTH_SHA256_A,
            "mmp_cohort_key": key.model_dump(),
        }
    return {
        "artifact_class": "runtime_wasm",
        "relative_path": "runtime/rdkit-2025.03.1/RDKit_minimal.wasm",
        "raw_bytes": 6910000,
        "compressed_bytes": 6910000,
        "content_type": "application/wasm",
        "content_encoding": "identity",
        "sha256": SYNTH_SHA256_A,
        "mmp_cohort_key": None,
    }


def test_valid_manifests_and_json_roundtrip() -> None:
    mpro = CampaignManifest.model_validate(_make_synthetic_mpro_manifest_dict())
    openbind = CampaignManifest.model_validate(_make_synthetic_openbind_manifest_dict())

    assert CampaignManifest.model_validate_json(mpro.model_dump_json()) == mpro
    assert CampaignManifest.model_validate_json(openbind.model_dump_json()) == openbind
    assert openbind.counts.reconciliation is not None
    assert openbind.counts.reconciliation.unique_compounds == 100

    wasm_art = next(a for a in mpro.artifacts if a.artifact_class == "runtime_wasm")
    assert mpro.resolve_artifact_url(wasm_art) == "/assets/runtime/rdkit-2025.03.1/RDKit_minimal.wasm"
    cat_art = next(a for a in mpro.artifacts if a.artifact_class == "catalog")
    assert (
        mpro.resolve_artifact_url(cat_art)
        == "/assets/moonshot-mpro/moonshot-mpro-20261203-1234abcd/catalog.json.br"
    )


def test_pc05_cross_campaign_mmp_isolation_and_scoped_lookup() -> None:
    m1_dict = _make_synthetic_mpro_manifest_dict()
    m2_dict = _make_synthetic_openbind_manifest_dict()

    shared_local = MmpCohortKey(
        assay_protocol="shared_assay_protocol",
        protein_construct="SHARED_CONSTRUCT",
        inhibition_mechanism="non_covalent",
    )
    m1_dict["artifacts"][1] = {
        "artifact_class": "mmpdb_archive",
        "relative_path": make_mmpdb_filename(
            m1_dict["campaign_id"], m1_dict["campaign_slug"], shared_local, m1_dict["etl_version"]
        ),
        "raw_bytes": 50000,
        "compressed_bytes": 15000,
        "content_type": "application/octet-stream",
        "content_encoding": "gzip",
        "sha256": SYNTH_SHA256_C,
        "mmp_cohort_key": shared_local.model_dump(),
    }
    m2_dict["artifacts"][1] = {
        "artifact_class": "mmpdb_archive",
        "relative_path": make_mmpdb_filename(
            m2_dict["campaign_id"], m2_dict["campaign_slug"], shared_local, m2_dict["etl_version"]
        ),
        "raw_bytes": 50000,
        "compressed_bytes": 15000,
        "content_type": "application/octet-stream",
        "content_encoding": "gzip",
        "sha256": SYNTH_SHA256_D,
        "mmp_cohort_key": shared_local.model_dump(),
    }

    m1 = CampaignManifest.model_validate(m1_dict)
    m2 = CampaignManifest.model_validate(m2_dict)
    validate_manifest_registry([m1, m2])

    scoped1 = m1.scoped_mmp_cohort_key(shared_local)
    scoped2 = m2.scoped_mmp_cohort_key(shared_local)
    assert scoped1.as_tuple() != scoped2.as_tuple()
    assert m1.mmpdb_cache_key(scoped1) != m2.mmpdb_cache_key(scoped2)

    # Scoped lookup in m1 finds m1 artifact and NEVER returns an artifact for foreign scoped2
    found_m1 = m1.get_mmpdb_artifact(scoped1)
    assert found_m1 is not None
    assert found_m1.relative_path == m1_dict["artifacts"][1]["relative_path"]
    assert m1.get_mmpdb_artifact(scoped2) is None
    assert m2.get_mmpdb_artifact(scoped1) is None

    with pytest.raises(ValueError, match="does not belong"):
        m1.mmpdb_cache_key(scoped2)
    with pytest.raises(TypeError, match="ScopedMmpCohortKey"):
        make_mmpdb_cache_key(shared_local, m1.campaign_slug, m1.etl_version)  # type: ignore[arg-type]
    with pytest.raises(TypeError, match="ScopedMmpCohortKey"):
        m1.get_mmpdb_artifact(shared_local)  # type: ignore[arg-type]


def test_pc09d_mmpdb_filename_collision_immunity_and_unknown_mechanism_rejection() -> None:
    etl = "moonshot-mpro-20261203-1234abcd"
    # Underscore boundary ambiguity cases that previously collided on single-'_' joining
    f1 = make_mmpdb_filename(
        "moonshot_mpro_v1",
        "moonshot-mpro",
        MmpCohortKey(
            assay_protocol="a_b",
            protein_construct="c",
            inhibition_mechanism="non_covalent",
        ),
        etl,
    )
    f2 = make_mmpdb_filename(
        "moonshot_mpro_v1",
        "moonshot-mpro",
        MmpCohortKey(
            assay_protocol="a",
            protein_construct="b_c",
            inhibition_mechanism="non_covalent",
        ),
        etl,
    )
    f3 = make_mmpdb_filename(
        "moonshot_mpro_v1",
        "moonshot-mpro",
        MmpCohortKey(
            assay_protocol="a__b",
            protein_construct="c",
            inhibition_mechanism="non_covalent",
        ),
        etl,
    )
    f4 = make_mmpdb_filename(
        "moonshot_mpro_v1",
        "moonshot-mpro",
        MmpCohortKey(
            assay_protocol="a",
            protein_construct="b__c",
            inhibition_mechanism="non_covalent",
        ),
        etl,
    )
    f_other_campaign = make_mmpdb_filename(
        "moonshot_mpro_v2",
        "moonshot-mpro",
        MmpCohortKey(
            assay_protocol="a_b",
            protein_construct="c",
            inhibition_mechanism="non_covalent",
        ),
        etl,
    )
    assert len({f1, f2, f3, f4, f_other_campaign}) == 5

    for bad_mech in ["unknown", None, "", "allosteric"]:
        with pytest.raises(ValidationError):
            MmpCohortKey.model_validate(
                {
                    "assay_protocol": "moonshot_fluorescence_mpro",
                    "protein_construct": "SARS2_MPRO_WT",
                    "inhibition_mechanism": bad_mech,
                }
            )
        with pytest.raises(ValidationError):
            ScopedMmpCohortKey.model_validate(
                {
                    "campaign_id": "moonshot_mpro_v1",
                    "assay_protocol": "moonshot_fluorescence_mpro",
                    "protein_construct": "SARS2_MPRO_WT",
                    "inhibition_mechanism": bad_mech,
                }
            )


@pytest.mark.parametrize("artifact_class", list(ARTIFACT_CLASS_SPECS.keys()))
def test_artifact_class_matrix_valid_entries(artifact_class: ArtifactClass) -> None:
    entry = ArtifactEntry.model_validate(_valid_artifact_entry_dict(artifact_class))
    assert ArtifactEntry.model_validate_json(entry.model_dump_json()) == entry


@pytest.mark.parametrize(
    "artifact_class",
    ["catalog", "mmp_sali_edges", "morgan_fp_topo", "morgan_fp_chiral"],
)
def test_artifact_brotli_classes_permit_genuine_gzip_fallback(
    artifact_class: ArtifactClass,
) -> None:
    entry = ArtifactEntry.model_validate(
        _valid_artifact_entry_dict(artifact_class, gzip_fallback=True)
    )
    assert entry.content_encoding == "gzip"
    assert entry.relative_path.endswith(".gz")


@pytest.mark.parametrize(
    ("mutations", "description"),
    [
        ({"artifact_class": "manifest", "relative_path": "manifest.json", "compressed_bytes": 999}, "identity_size_mismatch"),
        ({"artifact_class": "manifest", "relative_path": "manifest.json.gz", "content_encoding": "gzip"}, "manifest_gzip_forbidden"),
        ({"artifact_class": "catalog", "relative_path": "catalog.json.br", "content_encoding": "gzip"}, "brotli_bytes_relabeled_as_gzip"),
        ({"artifact_class": "catalog", "relative_path": "catalog.json.gz", "content_encoding": "br"}, "gzip_ext_relabeled_as_br"),
        ({"artifact_class": "catalog", "relative_path": "catalog.json.br", "content_type": "text/plain"}, "catalog_wrong_mime"),
        ({"artifact_class": "mmp_sali_edges", "relative_path": "wrong.json.br"}, "edges_wrong_filename"),
        ({"artifact_class": "morgan_fp_topo", "relative_path": "morgan_fp_2048_topo.bin.br", "content_type": "application/json; charset=utf-8"}, "fp_topo_wrong_mime"),
        ({"artifact_class": "morgan_fp_chiral", "relative_path": "morgan_fp_2048_chiral.bin.br", "compressed_bytes": 0}, "fp_chiral_zero_compressed"),
        ({"artifact_class": "receptor_ref", "relative_path": "receptor_ref.pdb.gz"}, "receptor_wrong_ext"),
        ({"artifact_class": "ligands_aligned_pack", "relative_path": "ligands_aligned.pack.json.br", "content_encoding": "br"}, "pack_brotli_forbidden"),
        ({"artifact_class": "holo_structure", "relative_path": "holo_root.bcif.gz"}, "holo_missing_dir"),
        ({"artifact_class": "runtime_wasm", "relative_path": "runtime/rdkit-2025.03.1/RDKit_minimal.wasm", "content_type": "application/octet-stream"}, "wasm_wrong_mime"),
        ({"artifact_class": "runtime_wasm", "relative_path": "runtime/rdkit-2025.03.1/RDKit_minimal.wasm", "content_encoding": "gzip"}, "wasm_wrong_encoding"),
        ({"artifact_class": "runtime_wasm", "relative_path": "runtime/rdkit-2025.03.1/RDKit_minimal.wasm", "compressed_bytes": 1}, "wasm_size_mismatch"),
        ({"artifact_class": "mmpdb_archive", "relative_path": "bad.mmpdb.gz", "content_type": "text/plain"}, "audit_repro_bad_mmpdb_text_plain"),
        ({"artifact_class": "mmpdb_archive", "relative_path": "bad.mmpdb.gz", "content_type": "application/octet-stream"}, "standalone_invalid_mmpdb_name"),
    ],
)
def test_artifact_class_matrix_invalid_combinations_rejected(
    mutations: dict[str, Any],
    description: str,
) -> None:
    art_class: ArtifactClass = mutations["artifact_class"]
    payload = _valid_artifact_entry_dict(art_class)
    payload.update(mutations)
    with pytest.raises(ValidationError):
        ArtifactEntry.model_validate(payload)


def test_mmp_cohort_key_and_manifest_level_mmp_checks() -> None:
    with pytest.raises(ValidationError, match="permitted only"):
        payload = _valid_artifact_entry_dict("catalog")
        payload["mmp_cohort_key"] = MmpCohortKey(
            assay_protocol="p", protein_construct="c", inhibition_mechanism="non_covalent"
        ).model_dump()
        ArtifactEntry.model_validate(payload)

    with pytest.raises(ValidationError, match="require mmp_cohort_key"):
        payload = _valid_artifact_entry_dict("mmpdb_archive")
        payload["mmp_cohort_key"] = None
        ArtifactEntry.model_validate(payload)

    bad_manifest = _make_synthetic_mpro_manifest_dict()
    bad_manifest["artifacts"][1]["relative_path"] = "moonshot-mpro_missing_construct.mmpdb.gz"
    with pytest.raises(ValidationError):
        CampaignManifest.model_validate(bad_manifest)

    dup_cohort = _make_synthetic_mpro_manifest_dict()
    dup_cohort["artifacts"][2]["mmp_cohort_key"] = dict(dup_cohort["artifacts"][1]["mmp_cohort_key"])
    dup_cohort["artifacts"][2]["relative_path"] = dup_cohort["artifacts"][1]["relative_path"].replace(
        f"__{dup_cohort['etl_version']}.mmpdb.gz",
        f"__{dup_cohort['etl_version']}.mmpdb.gz",
    )
    # Give distinct 12-hex digest so ArtifactEntry passes standalone, letting CampaignManifest catch duplicate cohort
    orig_path = dup_cohort["artifacts"][1]["relative_path"]
    parts = orig_path.split("__")
    parts[4] = "0" * 12
    dup_cohort["artifacts"][2]["relative_path"] = "__".join(parts)
    with pytest.raises(ValidationError, match="Duplicate mmpdb_archive cohort key"):
        CampaignManifest.model_validate(dup_cohort)


@pytest.mark.parametrize(
    "valid_path",
    [
        "synthetic.csv",
        "nested/sub/file-v1.json",
        "holo/MPRO_001.bcif.gz",
        "runtime/rdkit-2025.03.1/RDKit_minimal.wasm",
    ],
)
def test_relative_path_validation_accepts_canonical_posix_paths(valid_path: str) -> None:
    rec = SourceFileChecksum(filename=valid_path, sha256=SYNTH_SHA256_A, byte_size=10)
    assert rec.filename == valid_path


@pytest.mark.parametrize(
    "bad_path",
    [
        "",
        "/etc/passwd",
        "//server/share/file.csv",
        "C:/foo.csv",
        "C:foo.csv",
        "z:\\foo.csv",
        "\\\\server\\share\\foo.csv",
        "dir\\file.csv",
        ".",
        "..",
        "../escape.csv",
        "./relative.csv",
        "a/../b.csv",
        "a//b.csv",
        "a/b/",
        "file.csv:ads_stream",
        " leading.csv",
        "trailing.csv ",
        "with space.csv",
        "a\x00b.csv",
        "a\x7fb.csv",
        "a\nb.csv",
        "a\rb.csv",
        "a\tb.csv",
    ],
)
def test_relative_path_validation_rejects_platform_and_control_attacks(bad_path: str) -> None:
    with pytest.raises(ValidationError):
        SourceFileChecksum(filename=bad_path, sha256=SYNTH_SHA256_A, byte_size=10)


@pytest.mark.parametrize(
    ("source_kind", "url", "git_sha", "zenodo_id"),
    [
        ("git_repository", "https://example.org/org/repo", SYNTH_GIT_SHA, None),
        ("git_repository", "https://git.internal.example.edu:8443/lab/mpro.git", SYNTH_GIT_SHA, None),
        ("zenodo_record", "https://zenodo.org/records/99999999", None, "99999999"),
        ("zenodo_record", "https://ZENODO.ORG/records/99999999", None, "99999999"),
    ],
)
def test_provenance_urls_valid_and_preserved_verbatim(
    source_kind: str,
    url: str,
    git_sha: str | None,
    zenodo_id: str | None,
) -> None:
    src = SourceProvenance.model_validate(
        {
            "source_id": "src_1",
            "source_kind": source_kind,
            "repository_url": url,
            "git_commit_sha": git_sha,
            "zenodo_record_id": zenodo_id,
            "license_spdx": "CC0-1.0",
            "attribution_text": "Synthetic provenance test.",
            "raw_files": [
                {"filename": "data.csv", "sha256": SYNTH_SHA256_A, "md5": None, "byte_size": 100}
            ],
        }
    )
    assert src.repository_url == url


@pytest.mark.parametrize(
    ("source_kind", "bad_url"),
    [
        ("git_repository", "https://"),
        ("git_repository", "https://bad host/x"),
        ("git_repository", "https:///path"),
        ("git_repository", "http://example.org/repo"),
        ("git_repository", "HTTPS://example.org/repo"),
        ("git_repository", "https://user:pass@example.org/repo"),
        ("git_repository", "https://example.org:abc/repo"),
        ("git_repository", "https://example.org:/repo"),
        ("git_repository", "https://singlelabel/repo"),
        ("git_repository", "https://-bad.org/repo"),
        ("git_repository", "https://bad..org/repo"),
        ("git_repository", " https://example.org/repo"),
        ("git_repository", "https://example.org/repo "),
        ("git_repository", "https://example.org/re\x00po"),
        ("git_repository", "https://example.org/re\npo"),
        ("zenodo_record", "https://example.org/records/99999999"),
        ("zenodo_record", "https://sandbox.zenodo.org/records/99999999"),
        ("zenodo_record", "https://"),
    ],
)
def test_provenance_urls_malformed_or_disallowed_rejected(
    source_kind: str,
    bad_url: str,
) -> None:
    with pytest.raises(ValidationError):
        SourceProvenance.model_validate(
            {
                "source_id": "src_1",
                "source_kind": source_kind,
                "repository_url": bad_url,
                "git_commit_sha": SYNTH_GIT_SHA if source_kind == "git_repository" else None,
                "zenodo_record_id": "99999999" if source_kind == "zenodo_record" else None,
                "license_spdx": "CC0-1.0",
                "attribution_text": "Synthetic provenance test.",
                "raw_files": [
                    {"filename": "data.csv", "sha256": SYNTH_SHA256_A, "md5": None, "byte_size": 100}
                ],
            }
        )


def test_provenance_checksums_duplicates_and_git_zenodo_exclusivity() -> None:
    base_source = _make_synthetic_mpro_manifest_dict()["sources"][0]
    for bad_sha in ["a" * 39, "a" * 41, "A" * 40, "g" * 40]:
        with pytest.raises(ValidationError):
            SourceProvenance.model_validate(dict(base_source, git_commit_sha=bad_sha))
    with pytest.raises(ValidationError):
        SourceProvenance.model_validate(dict(base_source, git_commit_sha=None))
    with pytest.raises(ValidationError):
        SourceProvenance.model_validate(dict(base_source, zenodo_record_id="99999999"))

    base_zen = _make_synthetic_openbind_manifest_dict()["sources"][0]
    for bad_zid in ["0", "-5", "99999999a", ""]:
        with pytest.raises(ValidationError):
            SourceProvenance.model_validate(dict(base_zen, zenodo_record_id=bad_zid))
    with pytest.raises(ValidationError):
        SourceProvenance.model_validate(dict(base_zen, git_commit_sha=SYNTH_GIT_SHA))

    # SHA-256 and MD5 formats
    for bad_sha256 in ["A" * 64, "b" * 63, "g" * 64]:
        with pytest.raises(ValidationError):
            SourceFileChecksum(filename="a.csv", sha256=bad_sha256, byte_size=1)
    for bad_md5 in ["F" * 32, "f" * 31, "z" * 32]:
        with pytest.raises(ValidationError):
            SourceFileChecksum(filename="a.csv", sha256=SYNTH_SHA256_A, md5=bad_md5, byte_size=1)

    # Duplicate raw_files filename, duplicate source_id, duplicate artifact relative_path
    dup_raw = dict(base_source, raw_files=[base_source["raw_files"][0], base_source["raw_files"][0]])
    with pytest.raises(ValidationError, match="duplicate filenames"):
        SourceProvenance.model_validate(dup_raw)

    dup_src = _make_synthetic_mpro_manifest_dict()
    dup_src["sources"].append(dict(dup_src["sources"][0]))
    with pytest.raises(ValidationError, match="duplicate source_id"):
        CampaignManifest.model_validate(dup_src)

    dup_art = _make_synthetic_mpro_manifest_dict()
    dup_art["artifacts"].append(dict(dup_art["artifacts"][0]))
    with pytest.raises(ValidationError, match="duplicate relative_path"):
        CampaignManifest.model_validate(dup_art)


@pytest.mark.parametrize(
    ("dt", "valid"),
    [
        (datetime(2026, 12, 3, 12, 0, 0, tzinfo=UTC), True),
        (datetime(2026, 12, 3, 12, 0, 0), False),
        (datetime(2026, 12, 3, 14, 0, 0, tzinfo=timezone(timedelta(hours=2))), False),
        (datetime(2026, 12, 3, 7, 0, 0, tzinfo=timezone(timedelta(hours=-5))), False),
    ],
)
def test_utc_timezone_enforcement_and_etl_version_consistency(dt: datetime, valid: bool) -> None:
    base_pipe = dict(_make_synthetic_mpro_manifest_dict()["pipeline"], executed_at_utc=dt)
    if valid:
        parsed = PipelineProvenance.model_validate(base_pipe)
        assert PipelineProvenance.model_validate_json(parsed.model_dump_json()) == parsed
    else:
        with pytest.raises(ValidationError, match="UTC"):
            PipelineProvenance.model_validate(base_pipe)

    with pytest.raises(ValidationError, match="sha8"):
        PipelineProvenance.model_validate(
            dict(_make_synthetic_mpro_manifest_dict()["pipeline"], etl_git_sha="9" * 40)
        )
    with pytest.raises(ValidationError, match="calendar date"):
        PipelineProvenance.model_validate(
            dict(
                _make_synthetic_mpro_manifest_dict()["pipeline"],
                etl_version="moonshot-mpro-20260230-1234abcd",
            )
        )

    bad_m = _make_synthetic_mpro_manifest_dict()
    bad_m["pipeline"]["etl_version"] = "moonshot-mpro-20261204-1234abcd"
    bad_m["pipeline"]["etl_git_sha"] = SYNTH_ETL_SHA
    with pytest.raises(ValidationError, match="pipeline.etl_version"):
        CampaignManifest.model_validate(bad_m)

    bad_target = _make_synthetic_mpro_manifest_dict()
    bad_target["surrogate_for_target_id"] = bad_target["crystallized_target_id"]
    with pytest.raises(ValidationError, match="surrogate_for_target_id"):
        CampaignManifest.model_validate(bad_target)


def test_valid_latest_pointer_and_mismatch_rejection() -> None:
    pointer = LatestPointer.model_validate(
        {
            "campaign_slug": "moonshot-mpro",
            "etl_version": "moonshot-mpro-20261203-1234abcd",
            "manifest_url": "/assets/moonshot-mpro/moonshot-mpro-20261203-1234abcd/manifest.json",
            "manifest_sha256": SYNTH_SHA256_A,
            "published_at": SYNTH_UTC,
        }
    )
    assert LatestPointer.model_validate_json(pointer.model_dump_json()) == pointer

    with pytest.raises(ValidationError, match="manifest_url"):
        LatestPointer.model_validate(
            {
                "campaign_slug": "moonshot-mpro",
                "etl_version": "moonshot-mpro-20261203-1234abcd",
                "manifest_url": "/assets/moonshot-mpro/other-version/manifest.json",
                "manifest_sha256": SYNTH_SHA256_A,
                "published_at": SYNTH_UTC,
            }
        )


@pytest.mark.parametrize(
    ("overrides", "expected_msg"),
    [
        ({"gci_affinity_compounds": 101}, "gci_affinity_compounds"),
        ({"compound_groups": 101}, "compound_groups"),
        ({"posebusters_valid_events": 131}, "posebusters_valid_events"),
        ({"derived_event_pkd_rows": 131}, "derived_event_pkd_rows"),
        ({"posebusters_valid_final_compounds": 73}, "posebusters_valid_final_compounds"),
        ({"unique_compounds": -1}, "greater than or equal to 0"),
    ],
)
def test_openbind_reconciliation_all_contract_bounds(
    overrides: dict[str, int], expected_msg: str
) -> None:
    base = {
        "unique_compounds": 100,
        "crystal_binding_events": 130,
        "gci_affinity_compounds": 85,
        "posebusters_valid_events": 120,
        "curated_samples_used_in_analysis": 70,
        "compound_groups": 72,
        "posebusters_valid_final_compounds": 68,
        "derived_event_pkd_rows": 90,
    }
    base.update(overrides)
    with pytest.raises(ValidationError, match=expected_msg):
        OpenBindReconciliation.model_validate(base)


def test_missingness_negative_boundaries_and_non_partition_overlap() -> None:
    with pytest.raises(ValidationError):
        ScientificMissingnessCounts.model_validate(
            {
                "missing_activity_count": 1,
                "censored_activity_count": 1,
                "unknown_mechanism_count": 1,
                "unavailable_chiral_provenance_count": 1,
            }
        )
    for bad_val in [True, "1", -1]:
        with pytest.raises(ValidationError):
            ScientificMissingnessCounts.model_validate(
                {
                    "missing_activity_count": bad_val,
                    "censored_activity_count": 0,
                    "unknown_mechanism_count": 0,
                    "unavailable_chiral_provenance_count": 0,
                    "invalid_record_count": 0,
                }
            )

    with pytest.raises(ValidationError):
        ArtifactEntry.model_validate(dict(_valid_artifact_entry_dict("catalog"), raw_bytes=-1))
    with pytest.raises(ValidationError):
        SourceFileChecksum(filename="a.csv", sha256=SYNTH_SHA256_A, byte_size=-1)
    with pytest.raises(ValidationError):
        ExclusionRecord(reason_code="invalid_smiles", count=-1)

    valid_missing = ScientificMissingnessCounts(
        missing_activity_count=20,
        censored_activity_count=15,
        unknown_mechanism_count=5,
        unavailable_chiral_provenance_count=8,
        invalid_record_count=12,
    )
    # Overlapping diagnostic missingness and compound+measurement exclusions are valid (PC-09e)
    audit = CountExclusionAudit(
        raw_input_rows=50,
        post_standardization_compounds=45,
        excluded_records_total=12,
        exclusions_by_reason=[
            ExclusionRecord(reason_code="invalid_smiles", count=5),
            ExclusionRecord(reason_code="unconvertible_raw_measurement", count=7),
        ],
        missingness=valid_missing,
    )
    assert audit.post_standardization_compounds + audit.excluded_records_total != audit.raw_input_rows

    with pytest.raises(ValidationError, match="cannot exceed raw_input_rows"):
        CountExclusionAudit(
            raw_input_rows=5,
            post_standardization_compounds=6,
            excluded_records_total=0,
            exclusions_by_reason=[],
            missingness=valid_missing,
        )
    with pytest.raises(ValidationError, match="must equal sum"):
        CountExclusionAudit(
            raw_input_rows=10,
            post_standardization_compounds=8,
            excluded_records_total=3,
            exclusions_by_reason=[ExclusionRecord(reason_code="invalid_smiles", count=2)],
            missingness=valid_missing,
        )
    with pytest.raises(ValidationError, match="duplicate reason_code"):
        CountExclusionAudit(
            raw_input_rows=10,
            post_standardization_compounds=8,
            excluded_records_total=2,
            exclusions_by_reason=[
                ExclusionRecord(reason_code="invalid_smiles", count=1),
                ExclusionRecord(reason_code="invalid_smiles", count=1),
            ],
            missingness=valid_missing,
        )


def test_d06_compound_identity_roundtrip_parser_and_bijection() -> None:
    slug_64 = "a" * 64
    source_128 = "X" * 128
    max_cid = make_compound_id(slug_64, source_128)
    assert parse_compound_id(max_cid) == (slug_64, source_128)
    assert parse_compound_id("openbind-ev2a:CHEBI:12345:ALT") == (
        "openbind-ev2a",
        "CHEBI:12345:ALT",
    )

    rec = CompoundIdentity(
        campaign_id="moonshot_mpro_v1",
        campaign_slug="moonshot-mpro",
        source_compound_id="CHEBI:12345:v1",
        compound_id="moonshot-mpro:CHEBI:12345:v1",
        canonical_cid="CID-1",
    )
    assert CompoundIdentity.model_validate_json(rec.model_dump_json()) == rec

    # Cross-campaign identical source_compound_id & canonical_cid stays valid
    rec2 = CompoundIdentity(
        campaign_id="openbind_ev2a_v2",
        campaign_slug="openbind-ev2a",
        source_compound_id="CHEBI:12345:v1",
        compound_id="openbind-ev2a:CHEBI:12345:v1",
        canonical_cid="CID-1",
    )
    assert_no_compound_id_collisions([rec, rec2])

    # 1:1 campaign_id <-> campaign_slug bijection enforced in both helpers
    bad_slug_for_id = CompoundIdentity(
        campaign_id="moonshot_mpro_v1",
        campaign_slug="moonshot-mpro-alt",
        source_compound_id="CMPD-2",
        compound_id="moonshot-mpro-alt:CMPD-2",
    )
    with pytest.raises(ValueError, match="Inconsistent campaign_slug"):
        assert_no_compound_id_collisions([rec, bad_slug_for_id])

    bad_id_for_slug = CompoundIdentity(
        campaign_id="moonshot_mpro_v99",
        campaign_slug="moonshot-mpro",
        source_compound_id="CMPD-2",
        compound_id="moonshot-mpro:CMPD-2",
    )
    with pytest.raises(ValueError, match="Inconsistent campaign_id"):
        assert_no_compound_id_collisions([rec, bad_id_for_slug])

    m1 = CampaignManifest.model_validate(_make_synthetic_mpro_manifest_dict())
    m_conflict_dict = _make_synthetic_openbind_manifest_dict()
    m_conflict_dict["campaign_id"] = m1.campaign_id
    m_conflict_dict["artifacts"][1]["relative_path"] = make_mmpdb_filename(
        m1.campaign_id,
        m_conflict_dict["campaign_slug"],
        MmpCohortKey.model_validate(m_conflict_dict["artifacts"][1]["mmp_cohort_key"]),
        m_conflict_dict["etl_version"],
    )
    m_conflict = CampaignManifest.model_validate(m_conflict_dict)
    with pytest.raises(ValueError, match="Registry conflict"):
        validate_manifest_registry([m1, m_conflict])

    m_slug_conflict_dict = _make_synthetic_mpro_manifest_dict()
    m_slug_conflict_dict["campaign_id"] = "moonshot_mpro_duplicate_slug"
    for art in m_slug_conflict_dict["artifacts"]:
        if art["artifact_class"] == "mmpdb_archive":
            art["relative_path"] = make_mmpdb_filename(
                m_slug_conflict_dict["campaign_id"],
                m_slug_conflict_dict["campaign_slug"],
                MmpCohortKey.model_validate(art["mmp_cohort_key"]),
                m_slug_conflict_dict["etl_version"],
            )
    m_slug_conflict = CampaignManifest.model_validate(m_slug_conflict_dict)
    with pytest.raises(ValueError, match="Registry conflict"):
        validate_manifest_registry([m1, m_slug_conflict])


@pytest.mark.parametrize(
    "bad_compound_id",
    [
        "no-delimiter",
        ":missing-slug",
        "moonshot-mpro:",
        "Moonshot:CMPD-1",
        "moonshot_mpro:CMPD-1",
        f"{'a' * 65}:CMPD-1",
        f"moonshot-mpro:{'X' * 129}",
        "moonshot-mpro:CMPD 1",
        "moonshot-mpro:CMPD\x001",
        "moonshot-mpro:CMPD\x7f1",
        "moonshot-mpro:CMPD_ü",
    ],
)
def test_compound_id_parser_rejects_malformed_ids(bad_compound_id: str) -> None:
    with pytest.raises(ValueError):
        parse_compound_id(bad_compound_id)


@pytest.mark.parametrize(
    "bad_canonical_cid",
    ["", " CID", "CID 1", "CID\x001", "CID_ü", "X" * 129],
)
def test_compound_identity_rejects_invalid_canonical_cid(bad_canonical_cid: str) -> None:
    with pytest.raises(ValidationError):
        CompoundIdentity(
            campaign_id="moonshot_mpro_v1",
            campaign_slug="moonshot-mpro",
            source_compound_id="CMPD-1",
            compound_id="moonshot-mpro:CMPD-1",
            canonical_cid=bad_canonical_cid,
        )


@pytest.mark.parametrize(
    ("kwargs", "expected_source", "expected_status", "expected_disagree", "expected_excluded"),
    [
        (
            {
                "registration_smiles_raw": "CCO",
                "registration_valid": True,
                "suspected_smiles_raw": "OCC",
                "suspected_valid": True,
                "canonical_equal": True,
            },
            "suspected",
            "confirmed",
            False,
            None,
        ),
        (
            {
                "registration_smiles_raw": "C[C@H](O)F",
                "registration_valid": True,
                "suspected_smiles_raw": "CC(O)F |&1:1|",
                "suspected_valid": True,
                "canonical_equal": False,
            },
            "suspected",
            "suspected_override",
            True,
            None,
        ),
        (
            {
                "registration_smiles_raw": "CCO",
                "registration_valid": True,
                "suspected_smiles_raw": None,
                "suspected_valid": False,
                "independent_confirmation": False,
            },
            "registration",
            "registration_only",
            False,
            None,
        ),
        (
            {
                "registration_smiles_raw": "CCO",
                "registration_valid": True,
                "suspected_smiles_raw": None,
                "suspected_valid": False,
                "independent_confirmation": True,
            },
            "registration",
            "confirmed",
            False,
            None,
        ),
        (
            {
                "registration_smiles_raw": "CCO",
                "registration_valid": True,
                "suspected_smiles_raw": "INVALID(SMILES",
                "suspected_valid": False,
            },
            "registration",
            "uncertain",
            True,
            None,
        ),
        (
            {
                "registration_smiles_raw": "BAD(",
                "registration_valid": False,
                "suspected_smiles_raw": "ALSO_BAD)",
                "suspected_valid": False,
            },
            None,
            None,
            True,
            "invalid_smiles",
        ),
    ],
)
def test_pc09a_structure_selection_and_invalid_suspected_fallback(
    kwargs: dict[str, Any],
    expected_source: str | None,
    expected_status: str | None,
    expected_disagree: bool,
    expected_excluded: str | None,
) -> None:
    outcome = resolve_structure_selection(**kwargs)
    assert outcome.structure_source == expected_source
    assert outcome.structure_identity_status == expected_status
    assert outcome.structure_disagreement_flag is expected_disagree
    assert outcome.excluded_reason == expected_excluded
    assert outcome.registration_smiles_raw == kwargs["registration_smiles_raw"]
    assert outcome.suspected_smiles_raw == kwargs["suspected_smiles_raw"]


@pytest.mark.parametrize(
    ("raw_type", "units_values", "expected_derived"),
    [
        ("ic50", [("M", 1e-6), ("mM", 1e-3), ("uM", 1.0), ("nM", 1000.0)], 6.0),
        ("ic50", [("uM", 0.01), ("nM", 10.0), ("M", 1e-8)], 8.0),
        ("kd", [("M", 1e-6), ("mM", 1e-3), ("uM", 1.0), ("nM", 1000.0)], 6.0),
        ("kd", [("nM", 10.0), ("uM", 0.01), ("M", 1e-8)], 8.0),
    ],
)
def test_assay_unit_normalization_equivalence_across_molar_units(
    raw_type: str,
    units_values: list[tuple[str, float]],
    expected_derived: float,
) -> None:
    results = [
        convert_raw_activity(
            raw_measurement_type=raw_type,
            raw_value=val,
            raw_units=unit,
            raw_qualifier="=",
        )
        for unit, val in units_values
    ]
    for (unit, val), res in zip(units_values, results, strict=True):
        assert res.derived_value == pytest.approx(expected_derived, abs=1e-12)
        assert res.raw_units == unit
        assert res.raw_value == val
        assert res.derived_qualifier == "="
        assert res.is_censored is False


@pytest.mark.parametrize(
    ("raw_qualifier", "expected_derived_qualifier", "expected_censored"),
    [
        ("=", "=", False),
        (">", "<", True),
        (">=", "<", True),
        ("<", ">", True),
        ("<=", ">", True),
    ],
)
def test_assay_censoring_polarity_and_rejections(
    raw_qualifier: str,
    expected_derived_qualifier: str,
    expected_censored: bool,
) -> None:
    res = convert_raw_activity(
        raw_measurement_type="ic50",
        raw_value=100.0,
        raw_units="uM",
        raw_qualifier=raw_qualifier,
    )
    assert res.derived_value == pytest.approx(4.0, abs=1e-12)
    assert res.derived_qualifier == expected_derived_qualifier
    assert res.is_censored is expected_censored
    assert res.raw_qualifier == raw_qualifier


@pytest.mark.parametrize(
    ("raw_type", "raw_value", "raw_units", "raw_qualifier"),
    [
        ("pct_inhibition", 50.0, "percent", "="),
        ("nephelometry_solubility", 20.0, "uM_threshold", ">"),
        ("trypsin_ic50", 10.0, "uM", "="),
        ("ka", 1e4, "M^-1 s^-1", "="),
        ("koff_kd", 0.01, "s^-1", "="),
        ("ic50", 10.0, "pM", "="),
        ("kd", 10.0, "mg/mL", "="),
        ("ic50", 10.0, "uM", "unknown"),
        ("ic50", 0.0, "uM", "="),
        ("ic50", -1.0, "uM", "="),
        ("ic50", None, "uM", "="),
        ("ic50", float("nan"), "uM", "="),
        ("ic50", float("inf"), "uM", "="),
    ],
)
def test_assay_non_convertible_and_invalid_values_rejected(
    raw_type: str,
    raw_value: float | None,
    raw_units: str,
    raw_qualifier: str,
) -> None:
    with pytest.raises(ValueError):
        convert_raw_activity(
            raw_measurement_type=raw_type,
            raw_value=raw_value,
            raw_units=raw_units,
            raw_qualifier=raw_qualifier,
        )


def test_pc09b_censored_only_and_mixed_direction_replicate_summaries() -> None:
    upper = summarize_derived_replicates(
        [
            DerivedActivityObservation(measurement_id="m1", derived_value=4.0, derived_qualifier="<"),
            DerivedActivityObservation(measurement_id="m2", derived_value=4.5, derived_qualifier="<"),
        ]
    )
    assert upper.summary_status == "censored_upper_bound"
    assert upper.derived_qualifier == "<"
    assert upper.derived_value == pytest.approx(4.0)
    assert upper.eligible_for_default_sali_mmp is False

    lower = summarize_derived_replicates(
        [
            DerivedActivityObservation(measurement_id="m3", derived_value=7.0, derived_qualifier=">"),
            DerivedActivityObservation(measurement_id="m4", derived_value=7.5, derived_qualifier=">"),
        ]
    )
    assert lower.summary_status == "censored_lower_bound"
    assert lower.derived_qualifier == ">"
    assert lower.derived_value == pytest.approx(7.5)
    assert lower.eligible_for_default_sali_mmp is False

    mixed = summarize_derived_replicates(
        [
            DerivedActivityObservation(measurement_id="m5", derived_value=4.0, derived_qualifier="<"),
            DerivedActivityObservation(measurement_id="m6", derived_value=7.0, derived_qualifier=">"),
        ]
    )
    assert mixed.summary_status == "conflicting_censored_bounds"
    assert mixed.derived_value is None
    assert mixed.derived_qualifier == "unknown"
    assert mixed.replicate_conflict_flag is True
    assert mixed.eligible_for_default_sali_mmp is False

    conflict = summarize_derived_replicates(
        [
            DerivedActivityObservation(measurement_id="m7", derived_value=5.0, derived_qualifier="="),
            DerivedActivityObservation(measurement_id="m8", derived_value=6.2, derived_qualifier="="),
            DerivedActivityObservation(measurement_id="m9", derived_value=4.0, derived_qualifier="<"),
        ]
    )
    assert conflict.summary_status == "uncensored_median"
    assert conflict.derived_value == pytest.approx(5.6)
    assert conflict.n_total_replicates == 3
    assert conflict.n_uncensored_replicates == 2
    assert conflict.replicate_conflict_flag is True
    assert conflict.replicate_spread_log10 == pytest.approx(1.2)
    assert conflict.eligible_for_default_sali_mmp is True


@pytest.mark.parametrize(
    ("spec_kwargs", "x", "expected_u"),
    [
        ({"name": "trap", "a": 1.0, "b": 3.0, "c": 5.0, "d": 7.0, "weight": 1.0}, 2.0, 0.5),
        ({"name": "trap", "a": 1.0, "b": 3.0, "c": 5.0, "d": 7.0, "weight": 1.0}, 6.0, 0.5),
        ({"name": "tri", "a": 0.0, "b": 5.0, "c": 5.0, "d": 10.0, "weight": 1.0}, 5.0, 1.0),
        ({"name": "step", "a": 0.0, "b": 0.0, "c": 5.0, "d": 5.0, "weight": 1.0}, 0.0, 1.0),
        ({"name": "step", "a": 0.0, "b": 0.0, "c": 5.0, "d": 5.0, "weight": 1.0}, 5.0, 1.0),
        ({"name": "pt", "a": 4.0, "b": 4.0, "c": 4.0, "d": 4.0, "weight": 1.0}, 4.0, 1.0),
        ({"name": "pt", "a": 4.0, "b": 4.0, "c": 4.0, "d": 4.0, "weight": 1.0}, 4.1, 0.0),
        ({"name": "pic50", "a": 5.0, "b": 7.0, "c": math.inf, "d": math.inf, "weight": 1.0}, 9.0, 1.0),
        ({"name": "clogp", "a": -math.inf, "b": -math.inf, "c": 3.0, "d": 5.0, "weight": 1.0}, 1.0, 1.0),
        ({"name": "pic50", "a": 5.0, "b": 7.0, "c": math.inf, "d": math.inf, "weight": 1.0}, math.inf, None),
        ({"name": "pic50", "a": 5.0, "b": 7.0, "c": math.inf, "d": math.inf, "weight": 1.0}, -math.inf, None),
        ({"name": "pic50", "a": 5.0, "b": 7.0, "c": math.inf, "d": math.inf, "weight": 1.0}, math.nan, None),
        ({"name": "pic50", "a": 5.0, "b": 7.0, "c": math.inf, "d": math.inf, "weight": 1.0}, None, None),
    ],
)
def test_pc04_mpo_desirability_plateau_infinities_and_non_finite(
    spec_kwargs: dict[str, Any],
    x: float | None,
    expected_u: float | None,
) -> None:
    spec = MpoEndpointSpec(**spec_kwargs)
    u = evaluate_mpo_desirability(x, spec)
    if expected_u is None:
        assert u is None
    else:
        assert u == pytest.approx(expected_u, abs=1e-12)


@pytest.mark.parametrize(
    "bad_spec",
    [
        {"name": "half_left", "a": -math.inf, "b": 0.0, "c": 3.0, "d": 5.0, "weight": 1.0},
        {"name": "half_right", "a": 5.0, "b": 7.0, "c": 8.0, "d": math.inf, "weight": 1.0},
        {"name": "nan_bound", "a": math.nan, "b": 1.0, "c": 2.0, "d": 3.0, "weight": 1.0},
        {"name": "bad_order", "a": 3.0, "b": 2.0, "c": 4.0, "d": 5.0, "weight": 1.0},
        {"name": "inf_weight", "a": 0.0, "b": 1.0, "c": 2.0, "d": 3.0, "weight": math.inf},
        {"name": "neg_weight", "a": 0.0, "b": 1.0, "c": 2.0, "d": 3.0, "weight": -0.1},
    ],
)
def test_pc04_mpo_invalid_bounds_and_weights_rejected(bad_spec: dict[str, Any]) -> None:
    with pytest.raises(ValidationError):
        MpoEndpointSpec(**bad_spec)


def test_pc09c_mpo_positive_weight_coverage_zero_weights_and_geometric_floor() -> None:
    specs = [
        MpoEndpointSpec(name="pic50", a=5.0, b=7.0, c=math.inf, d=math.inf, weight=2.0),
        MpoEndpointSpec(name="clogp", a=-math.inf, b=-math.inf, c=3.0, d=5.0, weight=1.0),
        MpoEndpointSpec(name="disabled_mw", a=-math.inf, b=-math.inf, c=400.0, d=500.0, weight=0.0),
    ]
    # Zero-weight endpoint does not contribute to k or m (2/2), and u=0 clamps to 0.001 in mpo_geo
    res = evaluate_mpo_score(specs, {"pic50": 7.0, "clogp": 6.0, "disabled_mw": 350.0})
    assert res.coverage_k == 2
    assert res.coverage_m == 2
    assert res.mpo_arith == pytest.approx(2.0 / 3.0, abs=1e-12)
    assert res.mpo_geo == pytest.approx(math.exp(math.log(0.001) / 3.0), abs=1e-12)

    # Non-finite input excluded cleanly, reducing k from 2 -> 1
    res_inf = evaluate_mpo_score(specs, {"pic50": 7.0, "clogp": math.inf, "disabled_mw": 350.0})
    assert (res_inf.coverage_k, res_inf.coverage_m) == (1, 2)
    assert res_inf.mpo_arith == pytest.approx(1.0)
    assert res_inf.mpo_geo == pytest.approx(1.0)

    # Zero eligible positive-weight values -> null score, 0/2 coverage
    res_empty = evaluate_mpo_score(specs, {"pic50": math.nan, "clogp": -math.inf, "disabled_mw": 350.0})
    assert res_empty.mpo_arith is None
    assert res_empty.mpo_geo is None
    assert (res_empty.coverage_k, res_empty.coverage_m) == (0, 2)

    # All weights zero -> null score, 0/0 coverage
    zero_specs = [MpoEndpointSpec(name="only", a=0.0, b=1.0, c=2.0, d=3.0, weight=0.0)]
    res_zero = evaluate_mpo_score(zero_specs, {"only": 1.5})
    assert res_zero.mpo_arith is None
    assert res_zero.mpo_geo is None
    assert (res_zero.coverage_k, res_zero.coverage_m) == (0, 0)


def test_strictness_extra_fields_nullability_and_immutability() -> None:
    manifest_dict = _make_synthetic_mpro_manifest_dict()

    with pytest.raises(ValidationError, match="Extra inputs are not permitted"):
        CampaignManifest.model_validate(dict(manifest_dict, unexpected_key="forbidden"))

    with pytest.raises(ValidationError):
        CampaignManifest.model_validate(dict(manifest_dict, crystallized_target_id=None))

    omitted = dict(manifest_dict)
    omitted.pop("surrogate_for_target_id")
    m1 = CampaignManifest.model_validate(omitted)
    m2 = CampaignManifest.model_validate(manifest_dict)
    assert m1 == m2

    with pytest.raises(ValidationError):
        m1.campaign_slug = "other-slug"  # type: ignore[misc]

    bad_policy = _make_synthetic_mpro_manifest_dict()
    bad_policy["identity_policy"] = CompoundIdentityPolicy(campaign_slug="other-campaign").model_dump()
    with pytest.raises(ValidationError, match="identity_policy.campaign_slug"):
        CampaignManifest.model_validate(bad_policy)
