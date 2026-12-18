"""Pydantic v2 scientific manifest, identity, isolation, and contract schemas for SARLens (T00A).

Enforces strict validation, zero silent coercion, D-06/PC-08 campaign-prefixed
application identity with opaque ID parsing and 1:1 campaign_id/campaign_slug
bijection, PC-05/PC-09d campaign-scoped mechanism/construct isolation for
collision-free .mmpdb.gz artifacts, platform-independent relative-path checks,
parsed HTTPS provenance URLs, reconciled ArtifactClass specifications, and
pure scientific contract evaluators (PC-09a..PC-09c, PC-09e).
"""

from __future__ import annotations

import hashlib
import math
import ntpath
import posixpath
import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from statistics import median
from typing import Annotated, Literal
from urllib.parse import urlsplit

from pydantic import BaseModel, ConfigDict, Field, model_validator

CAMPAIGN_SLUG_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
SOURCE_COMPOUND_ID_RE = re.compile(r"^[\x21-\x7e]{1,128}$")
SAFE_IDENTIFIER_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,127}$")
ETL_VERSION_RE = re.compile(r"^([a-z0-9]+(?:-[a-z0-9]+)*)-(\d{8})-([0-9a-f]{8})$")
GIT_SHA40_RE = re.compile(r"^[0-9a-f]{40}$")
SHA256_RE = re.compile(r"^[0-9a-f]{64}$")
MD5_RE = re.compile(r"^[0-9a-f]{32}$")
ZENODO_RECORD_ID_RE = re.compile(r"^[1-9][0-9]*$")
PYTHON_VERSION_RE = re.compile(r"^3\.(11|12)\.\d+$")
WINDOWS_DRIVE_RE = re.compile(r"^[A-Za-z]:")
HOSTNAME_LABEL_RE = re.compile(r"^[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?$")
TLD_LABEL_RE = re.compile(r"^[A-Za-z]{2,63}$")
COHORT_DIGEST12_RE = re.compile(r"^[0-9a-f]{12}$")

APPROVED_ZENODO_HOSTS: frozenset[str] = frozenset({"zenodo.org"})

ExclusionReasonCode = Literal[
    "invalid_smiles",
    "unconvertible_raw_measurement",
    "missing_protocol_summary",
    "stereo_provenance_insufficient",
    "failed_rmsd_qc",
    "sanitization_error",
    "incomplete_altloc",
]

ArtifactClass = Literal[
    "manifest",
    "catalog",
    "mmp_sali_edges",
    "morgan_fp_topo",
    "morgan_fp_chiral",
    "receptor_ref",
    "ligands_aligned_pack",
    "holo_structure",
    "mmpdb_archive",
    "runtime_wasm",
]

ContentEncoding = Literal["identity", "br", "gzip"]
MmpInhibitionMechanism = Literal["covalent", "non_covalent"]
StructureSource = Literal["suspected", "registration"]
StructureIdentityStatus = Literal[
    "confirmed", "suspected_override", "registration_only", "uncertain"
]
MolarConcentrationUnit = Literal["M", "mM", "uM", "nM"]
RawQualifier = Literal["=", "<", ">", "<=", ">=", "unknown"]
DerivedQualifier = Literal["=", "<", ">"]
SummaryQualifier = Literal["=", "<", ">", "unknown"]
ReplicateSummaryStatus = Literal[
    "uncensored_median",
    "censored_upper_bound",
    "censored_lower_bound",
    "conflicting_censored_bounds",
]


@dataclass(frozen=True)
class ArtifactClassSpec:
    """Authoritative schema-level contract for one ArtifactClass."""

    allowed_extensions: tuple[str, ...]
    allowed_content_types: tuple[str, ...]
    allowed_encodings: tuple[ContentEncoding, ...]
    encoding_extensions: dict[ContentEncoding, tuple[str, ...]]
    size_parity: Literal["equal", "compressed_nonempty"]
    is_runtime_asset: bool
    path_pattern: re.Pattern[str]


ARTIFACT_CLASS_SPECS: dict[ArtifactClass, ArtifactClassSpec] = {
    "manifest": ArtifactClassSpec(
        allowed_extensions=(".json",),
        allowed_content_types=("application/json; charset=utf-8",),
        allowed_encodings=("identity",),
        encoding_extensions={"identity": (".json",)},
        size_parity="equal",
        is_runtime_asset=False,
        path_pattern=re.compile(r"^manifest\.json$"),
    ),
    "catalog": ArtifactClassSpec(
        allowed_extensions=(".json.br", ".json.gz"),
        allowed_content_types=("application/json; charset=utf-8",),
        allowed_encodings=("br", "gzip"),
        encoding_extensions={"br": (".json.br",), "gzip": (".json.gz",)},
        size_parity="compressed_nonempty",
        is_runtime_asset=False,
        path_pattern=re.compile(r"^catalog\.json\.(?:br|gz)$"),
    ),
    "mmp_sali_edges": ArtifactClassSpec(
        allowed_extensions=(".json.br", ".json.gz"),
        allowed_content_types=("application/json; charset=utf-8",),
        allowed_encodings=("br", "gzip"),
        encoding_extensions={"br": (".json.br",), "gzip": (".json.gz",)},
        size_parity="compressed_nonempty",
        is_runtime_asset=False,
        path_pattern=re.compile(r"^mmp_sali_edges\.json\.(?:br|gz)$"),
    ),
    "morgan_fp_topo": ArtifactClassSpec(
        allowed_extensions=(".bin.br", ".bin.gz"),
        allowed_content_types=("application/octet-stream",),
        allowed_encodings=("br", "gzip"),
        encoding_extensions={"br": (".bin.br",), "gzip": (".bin.gz",)},
        size_parity="compressed_nonempty",
        is_runtime_asset=False,
        path_pattern=re.compile(r"^morgan_fp_2048_topo\.bin\.(?:br|gz)$"),
    ),
    "morgan_fp_chiral": ArtifactClassSpec(
        allowed_extensions=(".bin.br", ".bin.gz"),
        allowed_content_types=("application/octet-stream",),
        allowed_encodings=("br", "gzip"),
        encoding_extensions={"br": (".bin.br",), "gzip": (".bin.gz",)},
        size_parity="compressed_nonempty",
        is_runtime_asset=False,
        path_pattern=re.compile(r"^morgan_fp_2048_chiral\.bin\.(?:br|gz)$"),
    ),
    "receptor_ref": ArtifactClassSpec(
        allowed_extensions=(".bcif.gz",),
        allowed_content_types=("application/octet-stream",),
        allowed_encodings=("gzip",),
        encoding_extensions={"gzip": (".bcif.gz",)},
        size_parity="compressed_nonempty",
        is_runtime_asset=False,
        path_pattern=re.compile(r"^receptor_ref\.bcif\.gz$"),
    ),
    "ligands_aligned_pack": ArtifactClassSpec(
        allowed_extensions=(".pack.json.gz",),
        allowed_content_types=("application/json; charset=utf-8",),
        allowed_encodings=("gzip",),
        encoding_extensions={"gzip": (".pack.json.gz",)},
        size_parity="compressed_nonempty",
        is_runtime_asset=False,
        path_pattern=re.compile(r"^ligands_aligned\.pack\.json\.gz$"),
    ),
    "holo_structure": ArtifactClassSpec(
        allowed_extensions=(".bcif.gz",),
        allowed_content_types=("application/octet-stream",),
        allowed_encodings=("gzip",),
        encoding_extensions={"gzip": (".bcif.gz",)},
        size_parity="compressed_nonempty",
        is_runtime_asset=False,
        path_pattern=re.compile(r"^holo/[A-Za-z0-9][A-Za-z0-9._-]{0,127}\.bcif\.gz$"),
    ),
    "mmpdb_archive": ArtifactClassSpec(
        allowed_extensions=(".mmpdb.gz",),
        allowed_content_types=("application/octet-stream",),
        allowed_encodings=("gzip",),
        encoding_extensions={"gzip": (".mmpdb.gz",)},
        size_parity="compressed_nonempty",
        is_runtime_asset=False,
        path_pattern=re.compile(
            r"^[a-z0-9]+(?:-[a-z0-9]+)*__.+__.+__(?:covalent|non_covalent)__[0-9a-f]{12}__[a-z0-9]+(?:-[a-z0-9]+)*-\d{8}-[0-9a-f]{8}\.mmpdb\.gz$"
        ),
    ),
    "runtime_wasm": ArtifactClassSpec(
        allowed_extensions=(".wasm",),
        allowed_content_types=("application/wasm",),
        allowed_encodings=("identity",),
        encoding_extensions={"identity": (".wasm",)},
        size_parity="equal",
        is_runtime_asset=True,
        path_pattern=re.compile(r"^runtime/rdkit-[A-Za-z0-9][A-Za-z0-9._-]{0,63}/RDKit_minimal\.wasm$"),
    ),
}


class StrictContractModel(BaseModel):
    """Base Pydantic v2 model with strict typing, immutability, and extra-field rejection."""

    model_config = ConfigDict(
        extra="forbid",
        strict=True,
        frozen=True,
        str_strip_whitespace=False,
    )


def _validate_regex(value: str, pattern: re.Pattern[str], field_name: str) -> str:
    if not pattern.fullmatch(value):
        raise ValueError(f"{field_name} failed contract format validation: {value!r}")
    return value


def _validate_nonempty_text(value: str, field_name: str, *, max_len: int = 2000) -> str:
    if not value or not value.strip():
        raise ValueError(f"{field_name} must be non-empty non-whitespace text")
    if value != value.strip():
        raise ValueError(f"{field_name} must not contain leading or trailing whitespace")
    if len(value) > max_len:
        raise ValueError(f"{field_name} exceeds maximum length of {max_len}")
    return value


def _contains_control_or_whitespace(value: str) -> bool:
    return any(ord(ch) < 0x20 or ord(ch) == 0x7F or ch.isspace() for ch in value)


def _validate_relative_path(path: str, field_name: str) -> str:
    """Platform-independent lexical validation for canonical POSIX relative paths.

    Rejects POSIX absolute paths, Windows drive/rooted/UNC paths (including 'C:/foo.csv'
    and 'C:foo.csv'), backslashes, colons/ADS, whitespace, ASCII control chars (NUL/DEL),
    and empty/'.'/'..' traversal segments. Filesystem symlink resolution and containment
    checks after materialization belong to runtime ingestion/upload (T04/T06/T22B).
    """
    if not path:
        raise ValueError(f"{field_name} must not be empty")
    if _contains_control_or_whitespace(path):
        raise ValueError(
            f"{field_name} must not contain whitespace or ASCII control characters: {path!r}"
        )
    if "\\" in path:
        raise ValueError(f"{field_name} must use POSIX '/' separators only: {path!r}")
    if (
        path.startswith("/")
        or posixpath.isabs(path)
        or ntpath.isabs(path)
        or WINDOWS_DRIVE_RE.match(path) is not None
        or ":" in path
    ):
        raise ValueError(
            f"{field_name} must be a canonical relative POSIX path without drive or root "
            f"prefixes: {path!r}"
        )
    segments = path.split("/")
    if any(seg in ("", ".", "..") for seg in segments):
        raise ValueError(f"{field_name} contains invalid path segment or traversal: {path!r}")
    return path


def _validate_https_url(
    url: str,
    field_name: str,
    *,
    allowed_hosts: frozenset[str] | None = None,
) -> str:
    """Validate an HTTPS URL via urlsplit without normalizing or mutating the recorded string."""
    if not url:
        raise ValueError(f"{field_name} must not be empty")
    if len(url) > 512:
        raise ValueError(f"{field_name} exceeds maximum length of 512")
    if _contains_control_or_whitespace(url):
        raise ValueError(
            f"{field_name} must not contain whitespace or ASCII control characters: {url!r}"
        )
    if not url.startswith("https://"):
        raise ValueError(f"{field_name} must use lowercase 'https://': {url!r}")

    parsed = urlsplit(url)
    if parsed.scheme != "https":
        raise ValueError(f"{field_name} must parse with scheme 'https': {url!r}")
    if parsed.username is not None or parsed.password is not None or "@" in parsed.netloc:
        raise ValueError(f"{field_name} must not embed URL userinfo credentials: {url!r}")
    if parsed.netloc.endswith(":"):
        raise ValueError(f"{field_name} must not contain an empty port specifier: {url!r}")
    try:
        _ = parsed.port
    except ValueError as exc:
        raise ValueError(f"{field_name} has invalid port in URL authority: {url!r}") from exc

    hostname = parsed.hostname
    if not hostname or len(hostname) > 253:
        raise ValueError(f"{field_name} must include a non-empty valid hostname: {url!r}")
    if not hostname.isascii() or hostname.startswith(".") or hostname.endswith("."):
        raise ValueError(f"{field_name} contains malformed hostname: {url!r}")
    labels = hostname.split(".")
    if len(labels) < 2 or any(HOSTNAME_LABEL_RE.fullmatch(lbl) is None for lbl in labels):
        raise ValueError(f"{field_name} contains invalid hostname label(s): {url!r}")
    if TLD_LABEL_RE.fullmatch(labels[-1]) is None:
        raise ValueError(f"{field_name} has invalid top-level domain: {url!r}")

    if allowed_hosts is not None and hostname.lower() not in allowed_hosts:
        raise ValueError(
            f"{field_name} host {hostname!r} is not in allowed hosts {sorted(allowed_hosts)!r}"
        )
    return url


def _validate_utc_datetime(dt: datetime, field_name: str) -> datetime:
    if dt.tzinfo is None or dt.utcoffset() != timedelta(0):
        raise ValueError(f"{field_name} must be timezone-aware UTC (offset == 0)")
    return dt


def _parse_etl_version(etl_version: str) -> tuple[str, str, str]:
    match = ETL_VERSION_RE.fullmatch(etl_version)
    if match is None:
        raise ValueError(
            f"etl_version must match '<campaign_slug>-<YYYYMMDD>-<etl_sha8>', got {etl_version!r}"
        )
    slug, yyyymmdd, sha8 = match.groups()
    if len(slug) > 64:
        raise ValueError(f"campaign_slug in etl_version exceeds 64 chars: {slug!r}")
    year, month, day = int(yyyymmdd[:4]), int(yyyymmdd[4:6]), int(yyyymmdd[6:8])
    try:
        date(year, month, day)
    except ValueError as exc:
        raise ValueError(f"etl_version contains invalid calendar date {yyyymmdd!r}") from exc
    return slug, yyyymmdd, sha8


def make_compound_id(campaign_slug: str, source_compound_id: str) -> str:
    """Build deterministic D-06 application compound_id without mutating source_compound_id."""
    if len(campaign_slug) > 64:
        raise ValueError("campaign_slug must be at most 64 characters")
    _validate_regex(campaign_slug, CAMPAIGN_SLUG_RE, "campaign_slug")
    _validate_regex(source_compound_id, SOURCE_COMPOUND_ID_RE, "source_compound_id")
    return f"{campaign_slug}:{source_compound_id}"


def parse_compound_id(compound_id: str) -> tuple[str, str]:
    """Opaque-ID parser splitting on the first ':' only and preserving source_compound_id verbatim.

    Downstream code must treat compound_id as opaque outside make_compound_id() and
    parse_compound_id() and must never perform ad hoc splitting.
    """
    if not isinstance(compound_id, str) or ":" not in compound_id:
        raise ValueError(
            f"compound_id must contain '<campaign_slug>:<source_compound_id>', got {compound_id!r}"
        )
    campaign_slug, source_compound_id = compound_id.split(":", 1)
    if len(campaign_slug) > 64:
        raise ValueError("campaign_slug in compound_id exceeds 64 characters")
    _validate_regex(campaign_slug, CAMPAIGN_SLUG_RE, "campaign_slug")
    _validate_regex(source_compound_id, SOURCE_COMPOUND_ID_RE, "source_compound_id")
    return campaign_slug, source_compound_id


class CompoundIdentityPolicy(StrictContractModel):
    """Explicit D-06 compound identity policy recorded on CampaignManifest."""

    scheme: Literal["campaign_slug_prefixed_v1"] = "campaign_slug_prefixed_v1"
    delimiter: Literal[":"] = ":"
    campaign_slug: Annotated[str, Field(min_length=1, max_length=64)]
    source_id_preserved_verbatim: Literal[True] = True
    derived_from_chemical_structure: Literal[False] = False

    @model_validator(mode="after")
    def _validate_policy(self) -> CompoundIdentityPolicy:
        _validate_regex(self.campaign_slug, CAMPAIGN_SLUG_RE, "campaign_slug")
        return self


class CompoundIdentity(StrictContractModel):
    """D-06 application record identity separated from source-native and chemical identity."""

    campaign_id: str
    campaign_slug: Annotated[str, Field(min_length=1, max_length=64)]
    source_compound_id: str
    compound_id: str
    canonical_cid: str | None = None
    identity_scheme: Literal["campaign_slug_prefixed_v1"] = "campaign_slug_prefixed_v1"

    @model_validator(mode="after")
    def _validate_identity(self) -> CompoundIdentity:
        _validate_regex(self.campaign_id, SAFE_IDENTIFIER_RE, "campaign_id")
        expected = make_compound_id(self.campaign_slug, self.source_compound_id)
        if self.compound_id != expected:
            raise ValueError(
                f"compound_id {self.compound_id!r} does not match expected {expected!r}"
            )
        if self.canonical_cid is not None:
            _validate_regex(self.canonical_cid, SOURCE_COMPOUND_ID_RE, "canonical_cid")
        return self


def assert_no_compound_id_collisions(records: Sequence[CompoundIdentity]) -> None:
    """Reject duplicate compound_id values and enforce 1:1 campaign_id <-> campaign_slug."""
    seen: dict[str, CompoundIdentity] = {}
    id_to_slug: dict[str, str] = {}
    slug_to_id: dict[str, str] = {}

    for record in records:
        prev_slug = id_to_slug.get(record.campaign_id)
        if prev_slug is not None and prev_slug != record.campaign_slug:
            raise ValueError(
                f"Inconsistent campaign_slug for campaign_id {record.campaign_id!r}: "
                f"{prev_slug!r} vs {record.campaign_slug!r}"
            )
        prev_id = slug_to_id.get(record.campaign_slug)
        if prev_id is not None and prev_id != record.campaign_id:
            raise ValueError(
                f"Inconsistent campaign_id for campaign_slug {record.campaign_slug!r}: "
                f"{prev_id!r} vs {record.campaign_id!r}"
            )
        id_to_slug[record.campaign_id] = record.campaign_slug
        slug_to_id[record.campaign_slug] = record.campaign_id

        existing = seen.get(record.compound_id)
        if existing is not None:
            raise ValueError(
                f"Duplicate application compound_id detected: {record.compound_id!r} "
                f"(campaign_id={record.campaign_id!r}, "
                f"source_compound_id={record.source_compound_id!r})"
            )
        seen[record.compound_id] = record


class SourceFileChecksum(StrictContractModel):
    """Checksum and byte-size provenance for a raw upstream input file."""

    filename: str
    sha256: str
    md5: str | None = None
    byte_size: Annotated[int, Field(ge=0)]

    @model_validator(mode="after")
    def _validate_file(self) -> SourceFileChecksum:
        _validate_relative_path(self.filename, "filename")
        _validate_regex(self.sha256, SHA256_RE, "sha256")
        if self.md5 is not None:
            _validate_regex(self.md5, MD5_RE, "md5")
        return self


class SourceProvenance(StrictContractModel):
    """Provenance record for an upstream dataset repository or Zenodo release."""

    source_id: str
    source_kind: Literal["git_repository", "zenodo_record"]
    repository_url: str
    git_commit_sha: str | None = None
    zenodo_record_id: str | None = None
    license_spdx: str
    attribution_text: str
    raw_files: Annotated[list[SourceFileChecksum], Field(min_length=1)]

    @model_validator(mode="after")
    def _validate_source(self) -> SourceProvenance:
        _validate_regex(self.source_id, SAFE_IDENTIFIER_RE, "source_id")
        allowed_hosts = (
            APPROVED_ZENODO_HOSTS if self.source_kind == "zenodo_record" else None
        )
        _validate_https_url(self.repository_url, "repository_url", allowed_hosts=allowed_hosts)
        _validate_nonempty_text(self.license_spdx, "license_spdx", max_len=64)
        _validate_nonempty_text(self.attribution_text, "attribution_text", max_len=1000)

        if self.source_kind == "git_repository":
            if self.git_commit_sha is None:
                raise ValueError("git_commit_sha is required when source_kind == 'git_repository'")
            _validate_regex(self.git_commit_sha, GIT_SHA40_RE, "git_commit_sha")
            if self.zenodo_record_id is not None:
                raise ValueError(
                    "zenodo_record_id must be None when source_kind == 'git_repository'"
                )
        else:
            if self.zenodo_record_id is None:
                raise ValueError("zenodo_record_id is required when source_kind == 'zenodo_record'")
            _validate_regex(self.zenodo_record_id, ZENODO_RECORD_ID_RE, "zenodo_record_id")
            if self.git_commit_sha is not None:
                raise ValueError("git_commit_sha must be None when source_kind == 'zenodo_record'")

        filenames = [rf.filename for rf in self.raw_files]
        if len(filenames) != len(set(filenames)):
            raise ValueError("raw_files must not contain duplicate filenames")
        return self


class PipelineProvenance(StrictContractModel):
    """Pinned ETL execution runtime and toolchain provenance."""

    etl_version: str
    etl_git_sha: str
    python_version: str
    rdkit_version: str
    chembl_structure_pipeline_version: str | None = None
    mmpdb_version: str
    biotite_version: str
    executed_at_utc: datetime

    @model_validator(mode="after")
    def _validate_pipeline(self) -> PipelineProvenance:
        _, _, sha8 = _parse_etl_version(self.etl_version)
        _validate_regex(self.etl_git_sha, GIT_SHA40_RE, "etl_git_sha")
        if self.etl_git_sha[:8] != sha8:
            raise ValueError(
                f"etl_version sha8 ({sha8!r}) must match etl_git_sha[:8] ({self.etl_git_sha[:8]!r})"
            )
        _validate_regex(self.python_version, PYTHON_VERSION_RE, "python_version")
        _validate_nonempty_text(self.rdkit_version, "rdkit_version", max_len=64)
        if self.chembl_structure_pipeline_version is not None:
            _validate_nonempty_text(
                self.chembl_structure_pipeline_version,
                "chembl_structure_pipeline_version",
                max_len=64,
            )
        _validate_nonempty_text(self.mmpdb_version, "mmpdb_version", max_len=64)
        _validate_nonempty_text(self.biotite_version, "biotite_version", max_len=64)
        _validate_utc_datetime(self.executed_at_utc, "executed_at_utc")
        return self


class ExclusionRecord(StrictContractModel):
    """Machine-readable record count for a single deterministic exclusion reason."""

    reason_code: ExclusionReasonCode
    count: Annotated[int, Field(ge=0)]
    notes: str | None = None

    @model_validator(mode="after")
    def _validate_exclusion(self) -> ExclusionRecord:
        if self.notes is not None:
            _validate_nonempty_text(self.notes, "notes", max_len=500)
        return self


class ScientificMissingnessCounts(StrictContractModel):
    """Non-mutually-exclusive diagnostic accounting for missing, censored, unknown, and invalid."""

    missing_activity_count: Annotated[int, Field(ge=0)]
    censored_activity_count: Annotated[int, Field(ge=0)]
    unknown_mechanism_count: Annotated[int, Field(ge=0)]
    unavailable_chiral_provenance_count: Annotated[int, Field(ge=0)]
    invalid_record_count: Annotated[int, Field(ge=0)]


class OpenBindReconciliation(StrictContractModel):
    """Release 3 OpenBind denominator reconciliation keeping dataset denominators separate."""

    unique_compounds: Annotated[int, Field(ge=0)]
    crystal_binding_events: Annotated[int, Field(ge=0)]
    gci_affinity_compounds: Annotated[int, Field(ge=0)]
    posebusters_valid_events: Annotated[int, Field(ge=0)]
    curated_samples_used_in_analysis: Annotated[int, Field(ge=0)]
    compound_groups: Annotated[int, Field(ge=0)]
    posebusters_valid_final_compounds: Annotated[int, Field(ge=0)]
    derived_event_pkd_rows: Annotated[int, Field(ge=0)]

    @model_validator(mode="after")
    def _validate_bounds(self) -> OpenBindReconciliation:
        if self.gci_affinity_compounds > self.unique_compounds:
            raise ValueError("gci_affinity_compounds cannot exceed unique_compounds")
        if self.compound_groups > self.unique_compounds:
            raise ValueError("compound_groups cannot exceed unique_compounds")
        if self.posebusters_valid_events > self.crystal_binding_events:
            raise ValueError("posebusters_valid_events cannot exceed crystal_binding_events")
        if self.derived_event_pkd_rows > self.crystal_binding_events:
            raise ValueError("derived_event_pkd_rows cannot exceed crystal_binding_events")
        if self.posebusters_valid_final_compounds > self.compound_groups:
            raise ValueError("posebusters_valid_final_compounds cannot exceed compound_groups")
        return self


class CountExclusionAudit(StrictContractModel):
    """ETL input/output count audit and diagnostic missingness summary."""

    raw_input_rows: Annotated[int, Field(ge=0)]
    post_standardization_compounds: Annotated[int, Field(ge=0)]
    excluded_records_total: Annotated[int, Field(ge=0)]
    exclusions_by_reason: list[ExclusionRecord]
    missingness: ScientificMissingnessCounts
    reconciliation: OpenBindReconciliation | None = None

    @model_validator(mode="after")
    def _validate_counts(self) -> CountExclusionAudit:
        if self.post_standardization_compounds > self.raw_input_rows:
            raise ValueError(
                "post_standardization_compounds cannot exceed raw_input_rows"
            )
        reasons = [item.reason_code for item in self.exclusions_by_reason]
        if len(reasons) != len(set(reasons)):
            raise ValueError("exclusions_by_reason must not contain duplicate reason_code entries")
        summed = sum(item.count for item in self.exclusions_by_reason)
        if summed != self.excluded_records_total:
            raise ValueError(
                f"excluded_records_total ({self.excluded_records_total}) must equal "
                f"sum(exclusions_by_reason) ({summed})"
            )
        return self


class MmpCohortKey(StrictContractModel):
    """Manifest-local PC-05 cohort key for .mmpdb.gz artifacts (excludes 'unknown' mechanism).

    Cross-manifest operations and global cache keys MUST bind this key to a
    campaign via ScopedMmpCohortKey.
    """

    assay_protocol: str
    protein_construct: str
    inhibition_mechanism: MmpInhibitionMechanism

    @model_validator(mode="after")
    def _validate_key(self) -> MmpCohortKey:
        _validate_regex(self.assay_protocol, SAFE_IDENTIFIER_RE, "assay_protocol")
        _validate_regex(self.protein_construct, SAFE_IDENTIFIER_RE, "protein_construct")
        return self


class ScopedMmpCohortKey(StrictContractModel):
    """Project-wide PC-05 campaign-scoped 4-tuple key for MMP isolation."""

    campaign_id: str
    assay_protocol: str
    protein_construct: str
    inhibition_mechanism: MmpInhibitionMechanism

    @model_validator(mode="after")
    def _validate_scoped_key(self) -> ScopedMmpCohortKey:
        _validate_regex(self.campaign_id, SAFE_IDENTIFIER_RE, "campaign_id")
        _validate_regex(self.assay_protocol, SAFE_IDENTIFIER_RE, "assay_protocol")
        _validate_regex(self.protein_construct, SAFE_IDENTIFIER_RE, "protein_construct")
        return self

    def as_tuple(self) -> tuple[str, str, str, MmpInhibitionMechanism]:
        """Return the canonical 4-tuple isolation identity."""
        return (
            self.campaign_id,
            self.assay_protocol,
            self.protein_construct,
            self.inhibition_mechanism,
        )

    def local_key(self) -> MmpCohortKey:
        """Return the manifest-local 3-field MmpCohortKey projection."""
        return MmpCohortKey(
            assay_protocol=self.assay_protocol,
            protein_construct=self.protein_construct,
            inhibition_mechanism=self.inhibition_mechanism,
        )

    def cohort_digest(self) -> str:
        """Return an unambiguous 12-hex-char SHA-256 digest of the length-prefixed 4-tuple."""
        encoded = (
            f"{len(self.campaign_id)}:{self.campaign_id}|"
            f"{len(self.assay_protocol)}:{self.assay_protocol}|"
            f"{len(self.protein_construct)}:{self.protein_construct}|"
            f"{len(self.inhibition_mechanism)}:{self.inhibition_mechanism}"
        ).encode()
        return hashlib.sha256(encoded).hexdigest()[:12]


def make_mmpdb_filename(
    campaign_id: str,
    campaign_slug: str,
    cohort_key: MmpCohortKey | ScopedMmpCohortKey,
    etl_version: str,
) -> str:
    """Build a collision-free PC-09d canonical .mmpdb.gz filename for a scoped cohort."""
    _validate_regex(campaign_id, SAFE_IDENTIFIER_RE, "campaign_id")
    if len(campaign_slug) > 64:
        raise ValueError("campaign_slug must be at most 64 characters")
    _validate_regex(campaign_slug, CAMPAIGN_SLUG_RE, "campaign_slug")
    etl_slug, _, _ = _parse_etl_version(etl_version)
    if etl_slug != campaign_slug:
        raise ValueError(
            f"etl_version slug ({etl_slug!r}) must match campaign_slug ({campaign_slug!r})"
        )

    if isinstance(cohort_key, ScopedMmpCohortKey):
        if cohort_key.campaign_id != campaign_id:
            raise ValueError(
                f"ScopedMmpCohortKey.campaign_id ({cohort_key.campaign_id!r}) "
                f"does not match campaign_id ({campaign_id!r})"
            )
        scoped = cohort_key
    elif isinstance(cohort_key, MmpCohortKey):
        scoped = ScopedMmpCohortKey(
            campaign_id=campaign_id,
            assay_protocol=cohort_key.assay_protocol,
            protein_construct=cohort_key.protein_construct,
            inhibition_mechanism=cohort_key.inhibition_mechanism,
        )
    else:
        raise TypeError("cohort_key must be MmpCohortKey or ScopedMmpCohortKey")

    digest = scoped.cohort_digest()
    return (
        f"{campaign_slug}__{scoped.assay_protocol}__{scoped.protein_construct}__"
        f"{scoped.inhibition_mechanism}__{digest}__{etl_version}.mmpdb.gz"
    )


def make_mmpdb_cache_key(
    cohort_key: ScopedMmpCohortKey,
    campaign_slug: str,
    etl_version: str,
) -> str:
    """Build deterministic campaign-scoped Cloud Run /tmp cache key for an .mmpdb file."""
    if not isinstance(cohort_key, ScopedMmpCohortKey):
        raise TypeError(
            "make_mmpdb_cache_key requires a ScopedMmpCohortKey with explicit campaign_id"
        )
    filename = make_mmpdb_filename(
        cohort_key.campaign_id,
        campaign_slug,
        cohort_key,
        etl_version,
    )
    return f"/tmp/mmpdb/{campaign_slug}/{etl_version}/{filename[:-3]}"


class ArtifactEntry(StrictContractModel):
    """Immutable versioned artifact metadata and encoding parity entry.

    Validates artifact_class against ARTIFACT_CLASS_SPECS (extension, MIME type,
    content_encoding, byte-size parity, and canonical path structure). For
    mmpdb_archive, validates standalone cohort-key structural match; binding the
    12-hex cohort digest to the parent campaign_id is enforced by CampaignManifest.
    """

    artifact_class: ArtifactClass
    relative_path: str
    raw_bytes: Annotated[int, Field(ge=0)]
    compressed_bytes: Annotated[int, Field(ge=0)]
    content_type: str
    content_encoding: ContentEncoding
    sha256: str
    mmp_cohort_key: MmpCohortKey | None = None

    @model_validator(mode="after")
    def _validate_artifact(self) -> ArtifactEntry:
        _validate_relative_path(self.relative_path, "relative_path")
        _validate_nonempty_text(self.content_type, "content_type", max_len=128)
        _validate_regex(self.sha256, SHA256_RE, "sha256")

        spec = ARTIFACT_CLASS_SPECS[self.artifact_class]
        if self.content_encoding not in spec.allowed_encodings:
            raise ValueError(
                f"artifact_class {self.artifact_class!r} only permits content_encoding in "
                f"{spec.allowed_encodings!r}, got {self.content_encoding!r}"
            )
        if self.content_type not in spec.allowed_content_types:
            raise ValueError(
                f"artifact_class {self.artifact_class!r} requires content_type in "
                f"{spec.allowed_content_types!r}, got {self.content_type!r}"
            )
        allowed_suffixes = spec.encoding_extensions[self.content_encoding]
        if not self.relative_path.endswith(allowed_suffixes):
            raise ValueError(
                f"artifact_class {self.artifact_class!r} with content_encoding "
                f"{self.content_encoding!r} requires suffix in {allowed_suffixes!r}, "
                f"got {self.relative_path!r}"
            )
        if spec.path_pattern.fullmatch(self.relative_path) is None:
            raise ValueError(
                f"artifact_class {self.artifact_class!r} relative_path {self.relative_path!r} "
                "violates canonical artifact path naming"
            )

        if spec.size_parity == "equal" and self.raw_bytes != self.compressed_bytes:
            raise ValueError(
                f"artifact_class {self.artifact_class!r} requires raw_bytes == compressed_bytes"
            )
        if spec.size_parity == "compressed_nonempty" and self.compressed_bytes <= 0:
            raise ValueError(
                f"artifact_class {self.artifact_class!r} requires compressed_bytes > 0"
            )

        if self.artifact_class == "mmpdb_archive":
            if self.mmp_cohort_key is None:
                raise ValueError("mmpdb_archive artifacts require mmp_cohort_key")
            stem = self.relative_path[: -len(".mmpdb.gz")]
            slug_prefix, sep, rest = stem.partition("__")
            if not sep or len(slug_prefix) > 64 or CAMPAIGN_SLUG_RE.fullmatch(slug_prefix) is None:
                raise ValueError(
                    "mmpdb_archive relative_path has invalid campaign_slug prefix: "
                    f"{self.relative_path!r}"
                )
            cohort_mid = (
                f"{self.mmp_cohort_key.assay_protocol}__"
                f"{self.mmp_cohort_key.protein_construct}__"
                f"{self.mmp_cohort_key.inhibition_mechanism}__"
            )
            if not rest.startswith(cohort_mid):
                raise ValueError(
                    f"mmpdb_archive relative_path {self.relative_path!r} "
                    "does not match mmp_cohort_key"
                )
            tail = rest[len(cohort_mid) :]
            digest_part, tail_sep, etl_part = tail.partition("__")
            if not tail_sep or COHORT_DIGEST12_RE.fullmatch(digest_part) is None:
                raise ValueError(
                    "mmpdb_archive relative_path missing valid 12-hex cohort digest: "
                    f"{self.relative_path!r}"
                )
            etl_slug, _, _ = _parse_etl_version(etl_part)
            if etl_slug != slug_prefix:
                raise ValueError(
                    f"mmpdb_archive relative_path slug {slug_prefix!r} does not match "
                    f"etl_version slug {etl_slug!r}"
                )
        elif self.mmp_cohort_key is not None:
            raise ValueError(
                "mmp_cohort_key is permitted only for artifact_class == 'mmpdb_archive'"
            )

        return self


class CampaignManifest(StrictContractModel):
    """Authoritative immutable manifest.json schema for a versioned SARLens ETL release."""

    schema_version: Literal["1.0.0"] = "1.0.0"
    campaign_id: str
    campaign_slug: Annotated[str, Field(min_length=1, max_length=64)]
    etl_version: str
    crystallized_target_id: str
    surrogate_for_target_id: str | None = None
    default_assay_protocol: str
    default_protein_construct: str
    identity_policy: CompoundIdentityPolicy
    sources: Annotated[list[SourceProvenance], Field(min_length=1)]
    pipeline: PipelineProvenance
    counts: CountExclusionAudit
    artifacts: Annotated[list[ArtifactEntry], Field(min_length=1)]

    @model_validator(mode="after")
    def _validate_manifest(self) -> CampaignManifest:
        _validate_regex(self.campaign_id, SAFE_IDENTIFIER_RE, "campaign_id")
        _validate_regex(self.campaign_slug, CAMPAIGN_SLUG_RE, "campaign_slug")
        _validate_regex(self.crystallized_target_id, SAFE_IDENTIFIER_RE, "crystallized_target_id")
        if self.surrogate_for_target_id is not None:
            _validate_regex(
                self.surrogate_for_target_id, SAFE_IDENTIFIER_RE, "surrogate_for_target_id"
            )
            if self.surrogate_for_target_id == self.crystallized_target_id:
                raise ValueError("surrogate_for_target_id must differ from crystallized_target_id")
        _validate_regex(self.default_assay_protocol, SAFE_IDENTIFIER_RE, "default_assay_protocol")
        _validate_regex(
            self.default_protein_construct, SAFE_IDENTIFIER_RE, "default_protein_construct"
        )

        etl_slug, _, _ = _parse_etl_version(self.etl_version)
        if etl_slug != self.campaign_slug:
            raise ValueError(
                f"etl_version slug ({etl_slug!r}) must match campaign_slug ({self.campaign_slug!r})"
            )
        if self.pipeline.etl_version != self.etl_version:
            raise ValueError("pipeline.etl_version must match manifest.etl_version")
        if self.identity_policy.campaign_slug != self.campaign_slug:
            raise ValueError("identity_policy.campaign_slug must match manifest.campaign_slug")

        source_ids = [src.source_id for src in self.sources]
        if len(source_ids) != len(set(source_ids)):
            raise ValueError("sources must not contain duplicate source_id values")

        rel_paths = [art.relative_path for art in self.artifacts]
        if len(rel_paths) != len(set(rel_paths)):
            raise ValueError("artifacts must not contain duplicate relative_path values")

        seen_cohorts: set[tuple[str, str, str, MmpInhibitionMechanism]] = set()
        for art in self.artifacts:
            if art.artifact_class == "mmpdb_archive":
                assert art.mmp_cohort_key is not None
                scoped = self.scoped_mmp_cohort_key(art.mmp_cohort_key)
                scoped_tuple = scoped.as_tuple()
                if scoped_tuple in seen_cohorts:
                    raise ValueError(f"Duplicate mmpdb_archive cohort key: {scoped_tuple!r}")
                seen_cohorts.add(scoped_tuple)

                expected_name = make_mmpdb_filename(
                    self.campaign_id,
                    self.campaign_slug,
                    scoped,
                    self.etl_version,
                )
                if art.relative_path != expected_name:
                    raise ValueError(
                        f"mmpdb_archive relative_path {art.relative_path!r} must match "
                        f"PC-05/PC-09d canonical convention {expected_name!r}"
                    )

        return self

    def scoped_mmp_cohort_key(self, local_key: MmpCohortKey) -> ScopedMmpCohortKey:
        """Bind a manifest-local MmpCohortKey to this manifest's campaign_id."""
        if not isinstance(local_key, MmpCohortKey):
            raise TypeError("local_key must be MmpCohortKey")
        return ScopedMmpCohortKey(
            campaign_id=self.campaign_id,
            assay_protocol=local_key.assay_protocol,
            protein_construct=local_key.protein_construct,
            inhibition_mechanism=local_key.inhibition_mechanism,
        )

    def get_mmpdb_artifact(self, cohort_key: ScopedMmpCohortKey) -> ArtifactEntry | None:
        """Return this manifest's mmpdb_archive artifact if campaign_id and 4-tuple match."""
        if not isinstance(cohort_key, ScopedMmpCohortKey):
            raise TypeError("get_mmpdb_artifact requires a ScopedMmpCohortKey")
        if cohort_key.campaign_id != self.campaign_id:
            return None
        target_local = cohort_key.local_key()
        for art in self.artifacts:
            if art.artifact_class == "mmpdb_archive" and art.mmp_cohort_key == target_local:
                return art
        return None

    def mmpdb_cache_key(self, cohort_key: ScopedMmpCohortKey) -> str:
        """Return the Cloud Run cache key for an mmpdb_archive belonging to this manifest."""
        if not isinstance(cohort_key, ScopedMmpCohortKey):
            raise TypeError("mmpdb_cache_key requires a ScopedMmpCohortKey")
        if cohort_key.campaign_id != self.campaign_id:
            raise ValueError(
                f"ScopedMmpCohortKey.campaign_id ({cohort_key.campaign_id!r}) "
                f"does not belong to manifest campaign_id ({self.campaign_id!r})"
            )
        if self.get_mmpdb_artifact(cohort_key) is None:
            raise KeyError(
                "No mmpdb_archive artifact present in manifest for cohort "
                f"{cohort_key.as_tuple()!r}"
            )
        return make_mmpdb_cache_key(cohort_key, self.campaign_slug, self.etl_version)

    def resolve_artifact_url(self, artifact: ArtifactEntry) -> str:
        """Resolve canonical R2 URL path for a manifest artifact (runtime_wasm is shared)."""
        if artifact not in self.artifacts:
            raise ValueError("artifact must belong to this manifest's artifacts list")
        spec = ARTIFACT_CLASS_SPECS[artifact.artifact_class]
        if spec.is_runtime_asset:
            return f"/assets/{artifact.relative_path}"
        return f"/assets/{self.campaign_slug}/{self.etl_version}/{artifact.relative_path}"


def validate_manifest_registry(manifests: Sequence[CampaignManifest]) -> None:
    """Validate cross-manifest 1:1 campaign_id <-> campaign_slug bijection and cache uniqueness."""
    id_to_slug: dict[str, str] = {}
    slug_to_id: dict[str, str] = {}
    seen_versions: set[tuple[str, str]] = set()
    seen_cache_keys: set[str] = set()

    for manifest in manifests:
        prev_slug = id_to_slug.get(manifest.campaign_id)
        if prev_slug is not None and prev_slug != manifest.campaign_slug:
            raise ValueError(
                f"Registry conflict: campaign_id {manifest.campaign_id!r} mapped to both "
                f"{prev_slug!r} and {manifest.campaign_slug!r}"
            )
        prev_id = slug_to_id.get(manifest.campaign_slug)
        if prev_id is not None and prev_id != manifest.campaign_id:
            raise ValueError(
                f"Registry conflict: campaign_slug {manifest.campaign_slug!r} mapped to both "
                f"{prev_id!r} and {manifest.campaign_id!r}"
            )
        id_to_slug[manifest.campaign_id] = manifest.campaign_slug
        slug_to_id[manifest.campaign_slug] = manifest.campaign_id

        ver_key = (manifest.campaign_id, manifest.etl_version)
        if ver_key in seen_versions:
            raise ValueError(f"Duplicate manifest version in registry: {ver_key!r}")
        seen_versions.add(ver_key)

        for art in manifest.artifacts:
            if art.artifact_class == "mmpdb_archive":
                assert art.mmp_cohort_key is not None
                cache_key = manifest.mmpdb_cache_key(
                    manifest.scoped_mmp_cohort_key(art.mmp_cohort_key)
                )
                if cache_key in seen_cache_keys:
                    raise ValueError(f"Duplicate MMP cache key in registry: {cache_key!r}")
                seen_cache_keys.add(cache_key)


class LatestPointer(StrictContractModel):
    """Mutable /assets/<campaign_slug>/latest.json discovery pointer schema."""

    campaign_slug: Annotated[str, Field(min_length=1, max_length=64)]
    etl_version: str
    manifest_url: str
    manifest_sha256: str
    published_at: datetime

    @model_validator(mode="after")
    def _validate_pointer(self) -> LatestPointer:
        _validate_regex(self.campaign_slug, CAMPAIGN_SLUG_RE, "campaign_slug")
        etl_slug, _, _ = _parse_etl_version(self.etl_version)
        if etl_slug != self.campaign_slug:
            raise ValueError("etl_version campaign prefix must match campaign_slug")
        expected_url = f"/assets/{self.campaign_slug}/{self.etl_version}/manifest.json"
        if self.manifest_url != expected_url:
            raise ValueError(f"manifest_url must equal {expected_url!r}, got {self.manifest_url!r}")
        _validate_regex(self.manifest_sha256, SHA256_RE, "manifest_sha256")
        _validate_utc_datetime(self.published_at, "published_at")
        return self


# ---------------------------------------------------------------------------
# Pure Contract Evaluators (PC-09a..PC-09c & Sec. 4.1) — Zero RDKit/ETL/I/O
# ---------------------------------------------------------------------------


class StructureSelectionOutcome(StrictContractModel):
    """Deterministic structure-selection result preserving verbatim raw SMILES (PC-09a)."""

    excluded_reason: Literal["invalid_smiles"] | None = None
    selected_smiles_raw: str | None
    registration_smiles_raw: str | None
    suspected_smiles_raw: str | None
    structure_source: StructureSource | None
    structure_identity_status: StructureIdentityStatus | None
    structure_disagreement_flag: bool
    structure_selection_rationale: str


def resolve_structure_selection(
    *,
    registration_smiles_raw: str | None,
    registration_valid: bool,
    suspected_smiles_raw: str | None,
    suspected_valid: bool,
    canonical_equal: bool = False,
    independent_confirmation: bool = False,
) -> StructureSelectionOutcome:
    """Resolve authoritative SMILES and status per Section 3.1 / PC-09a cleanly."""
    if suspected_smiles_raw is None and suspected_valid:
        raise ValueError("suspected_valid cannot be True when suspected_smiles_raw is None")
    if registration_smiles_raw is None and registration_valid:
        raise ValueError("registration_valid cannot be True when registration_smiles_raw is None")

    if suspected_smiles_raw is not None and suspected_valid:
        if registration_valid and canonical_equal:
            return StructureSelectionOutcome(
                excluded_reason=None,
                selected_smiles_raw=suspected_smiles_raw,
                registration_smiles_raw=registration_smiles_raw,
                suspected_smiles_raw=suspected_smiles_raw,
                structure_source="suspected",
                structure_identity_status="confirmed",
                structure_disagreement_flag=False,
                structure_selection_rationale="suspected_and_registration_canonically_identical",
            )
        return StructureSelectionOutcome(
            excluded_reason=None,
            selected_smiles_raw=suspected_smiles_raw,
            registration_smiles_raw=registration_smiles_raw,
            suspected_smiles_raw=suspected_smiles_raw,
            structure_source="suspected",
            structure_identity_status="suspected_override",
            structure_disagreement_flag=(registration_smiles_raw is not None),
            structure_selection_rationale="valid_suspected_smiles_override",
        )

    if registration_smiles_raw is not None and registration_valid:
        if suspected_smiles_raw is not None:
            return StructureSelectionOutcome(
                excluded_reason=None,
                selected_smiles_raw=registration_smiles_raw,
                registration_smiles_raw=registration_smiles_raw,
                suspected_smiles_raw=suspected_smiles_raw,
                structure_source="registration",
                structure_identity_status="uncertain",
                structure_disagreement_flag=True,
                structure_selection_rationale="invalid_suspected_smiles_fallback_to_registration",
            )
        if independent_confirmation:
            return StructureSelectionOutcome(
                excluded_reason=None,
                selected_smiles_raw=registration_smiles_raw,
                registration_smiles_raw=registration_smiles_raw,
                suspected_smiles_raw=None,
                structure_source="registration",
                structure_identity_status="confirmed",
                structure_disagreement_flag=False,
                structure_selection_rationale="registration_independently_confirmed",
            )
        return StructureSelectionOutcome(
            excluded_reason=None,
            selected_smiles_raw=registration_smiles_raw,
            registration_smiles_raw=registration_smiles_raw,
            suspected_smiles_raw=None,
            structure_source="registration",
            structure_identity_status="registration_only",
            structure_disagreement_flag=False,
            structure_selection_rationale="registration_only_no_suspected_smiles",
        )

    return StructureSelectionOutcome(
        excluded_reason="invalid_smiles",
        selected_smiles_raw=None,
        registration_smiles_raw=registration_smiles_raw,
        suspected_smiles_raw=suspected_smiles_raw,
        structure_source=None,
        structure_identity_status=None,
        structure_disagreement_flag=(
            registration_smiles_raw is not None and suspected_smiles_raw is not None
        ),
        structure_selection_rationale="no_rdkit_valid_smiles_available",
    )


_IC50_UNIT_TO_UM: dict[str, float] = {
    "M": 1e6,
    "mM": 1e3,
    "uM": 1.0,
    "nM": 1e-3,
}

_KD_UNIT_TO_M: dict[str, float] = {
    "M": 1.0,
    "mM": 1e-3,
    "uM": 1e-6,
    "nM": 1e-9,
}

_NON_CONVERTIBLE_MEASUREMENT_TYPES: frozenset[str] = frozenset(
    {
        "ka",
        "koff_kd",
        "pct_inhibition",
        "nephelometry_solubility",
        "trypsin_ic50",
        "nmr_std_ratio",
    }
)


def _ensure_finite_number(value: object, field_name: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{field_name} must be a real numeric value, got {value!r}")
    fval = float(value)
    if not math.isfinite(fval):
        raise ValueError(f"{field_name} must be finite, got {value!r}")
    return fval


class DerivedActivityValue(StrictContractModel):
    """Converted pIC50 / pKD derived record retaining verbatim raw provenance."""

    derived_activity_type: Literal["pIC50", "pKD"]
    derived_value: float
    derived_qualifier: DerivedQualifier
    is_censored: bool
    conversion_formula: str
    raw_value: float
    raw_units: MolarConcentrationUnit
    raw_qualifier: RawQualifier

    @model_validator(mode="after")
    def _validate_finite(self) -> DerivedActivityValue:
        _ensure_finite_number(self.derived_value, "derived_value")
        _ensure_finite_number(self.raw_value, "raw_value")
        return self


def convert_raw_activity(
    *,
    raw_measurement_type: str,
    raw_value: float | None,
    raw_units: str,
    raw_qualifier: str,
) -> DerivedActivityValue:
    """Convert raw ic50 or kd measurements to pIC50 or pKD with strict censoring rules."""
    if raw_measurement_type in _NON_CONVERTIBLE_MEASUREMENT_TYPES:
        raise ValueError(f"Non-convertible measurement type: {raw_measurement_type!r}")
    if raw_measurement_type not in ("ic50", "kd"):
        raise ValueError(f"Unsupported raw_measurement_type: {raw_measurement_type!r}")
    if raw_value is None:
        raise ValueError("Cannot convert None raw_value to derived activity")
    val = _ensure_finite_number(raw_value, "raw_value")
    if val <= 0.0:
        raise ValueError(f"raw_value must be strictly > 0 for log conversion, got {val!r}")
    if raw_qualifier == "unknown" or raw_qualifier not in ("=", "<", ">", "<=", ">="):
        raise ValueError(f"Unsupported or unknown raw_qualifier for conversion: {raw_qualifier!r}")

    if raw_qualifier in (">", ">="):
        derived_qualifier: DerivedQualifier = "<"
        is_censored = True
    elif raw_qualifier in ("<", "<="):
        derived_qualifier = ">"
        is_censored = True
    else:
        derived_qualifier = "="
        is_censored = False

    if raw_measurement_type == "ic50":
        factor = _IC50_UNIT_TO_UM.get(raw_units)
        if factor is None:
            raise ValueError(f"Unsupported molar unit {raw_units!r} for ic50 -> pIC50 conversion")
        ic50_um = val * factor
        derived_val = 6.0 - math.log10(ic50_um)
        return DerivedActivityValue(
            derived_activity_type="pIC50",
            derived_value=derived_val,
            derived_qualifier=derived_qualifier,
            is_censored=is_censored,
            conversion_formula="pIC50 = 6 - log10(IC50_uM)",
            raw_value=val,
            raw_units=raw_units,  # type: ignore[arg-type]
            raw_qualifier=raw_qualifier,  # type: ignore[arg-type]
        )

    factor = _KD_UNIT_TO_M.get(raw_units)
    if factor is None:
        raise ValueError(f"Unsupported molar unit {raw_units!r} for kd -> pKD conversion")
    kd_m = val * factor
    derived_val = -math.log10(kd_m)
    return DerivedActivityValue(
        derived_activity_type="pKD",
        derived_value=derived_val,
        derived_qualifier=derived_qualifier,
        is_censored=is_censored,
        conversion_formula="pKD = -log10(KD_M)",
        raw_value=val,
        raw_units=raw_units,  # type: ignore[arg-type]
        raw_qualifier=raw_qualifier,  # type: ignore[arg-type]
    )


class DerivedActivityObservation(StrictContractModel):
    """Single derived replicate observation input to protocol-level summary aggregation."""

    measurement_id: str
    derived_value: float
    derived_qualifier: DerivedQualifier

    @model_validator(mode="after")
    def _validate_obs(self) -> DerivedActivityObservation:
        _validate_nonempty_text(self.measurement_id, "measurement_id", max_len=128)
        _ensure_finite_number(self.derived_value, "derived_value")
        return self


class ReplicateSummary(StrictContractModel):
    """Deterministic protocol-level replicate summary output (PC-09b)."""

    summary_status: ReplicateSummaryStatus
    derived_value: float | None
    derived_qualifier: SummaryQualifier
    n_total_replicates: Annotated[int, Field(ge=1)]
    n_uncensored_replicates: Annotated[int, Field(ge=0)]
    replicate_conflict_flag: bool
    replicate_spread_log10: float | None
    eligible_for_default_sali_mmp: bool
    source_measurement_ids: list[str]


def summarize_derived_replicates(
    observations: Sequence[DerivedActivityObservation],
) -> ReplicateSummary:
    """Summarize protocol replicates per Section 4.1 / PC-09b cleanly."""
    if not observations:
        raise ValueError("observations must be non-empty")

    source_ids = [obs.measurement_id for obs in observations]
    uncensored = [obs.derived_value for obs in observations if obs.derived_qualifier == "="]
    if uncensored:
        spread = max(uncensored) - min(uncensored)
        return ReplicateSummary(
            summary_status="uncensored_median",
            derived_value=float(median(uncensored)),
            derived_qualifier="=",
            n_total_replicates=len(observations),
            n_uncensored_replicates=len(uncensored),
            replicate_conflict_flag=(spread > 0.5),
            replicate_spread_log10=spread,
            eligible_for_default_sali_mmp=True,
            source_measurement_ids=source_ids,
        )

    qualifiers = {obs.derived_qualifier for obs in observations}
    values = [obs.derived_value for obs in observations]
    if qualifiers == {"<"}:
        return ReplicateSummary(
            summary_status="censored_upper_bound",
            derived_value=min(values),
            derived_qualifier="<",
            n_total_replicates=len(observations),
            n_uncensored_replicates=0,
            replicate_conflict_flag=False,
            replicate_spread_log10=None,
            eligible_for_default_sali_mmp=False,
            source_measurement_ids=source_ids,
        )
    if qualifiers == {">"}:
        return ReplicateSummary(
            summary_status="censored_lower_bound",
            derived_value=max(values),
            derived_qualifier=">",
            n_total_replicates=len(observations),
            n_uncensored_replicates=0,
            replicate_conflict_flag=False,
            replicate_spread_log10=None,
            eligible_for_default_sali_mmp=False,
            source_measurement_ids=source_ids,
        )

    return ReplicateSummary(
        summary_status="conflicting_censored_bounds",
        derived_value=None,
        derived_qualifier="unknown",
        n_total_replicates=len(observations),
        n_uncensored_replicates=0,
        replicate_conflict_flag=True,
        replicate_spread_log10=None,
        eligible_for_default_sali_mmp=False,
        source_measurement_ids=source_ids,
    )


class MpoEndpointSpec(StrictContractModel):
    """PC-04 trapezoidal desirability endpoint specification with paired-infinity invariants."""

    name: str
    a: float
    b: float
    c: float
    d: float
    weight: float

    @model_validator(mode="after")
    def _validate_spec(self) -> MpoEndpointSpec:
        _validate_nonempty_text(self.name, "name", max_len=64)
        for attr in ("a", "b", "c", "d", "weight"):
            val = getattr(self, attr)
            if isinstance(val, bool) or not isinstance(val, (int, float)):
                raise ValueError(f"{attr} must be numeric, got {val!r}")
        if any(math.isnan(v) for v in (self.a, self.b, self.c, self.d, self.weight)):
            raise ValueError("MPO bounds and weight must not be NaN")
        if not math.isfinite(self.weight) or self.weight < 0.0:
            raise ValueError(f"MPO weight must be finite and >= 0, got {self.weight!r}")
        if not (self.a <= self.b <= self.c <= self.d):
            raise ValueError("MPO bounds must satisfy a <= b <= c <= d")

        # Paired-infinity symmetry (PC-04): reject half-infinite ramps or wrong-signed infinities
        if self.a == math.inf or self.b == math.inf:
            raise ValueError("a and b cannot be +inf")
        if self.c == -math.inf or self.d == -math.inf:
            raise ValueError("c and d cannot be -inf")
        if (self.a == -math.inf) != (self.b == -math.inf):
            raise ValueError("Paired-infinity invariant requires a == -inf iff b == -inf")
        if (self.d == math.inf) != (self.c == math.inf):
            raise ValueError("Paired-infinity invariant requires d == +inf iff c == +inf")
        return self


class MpoEvaluationResult(StrictContractModel):
    """Aggregate MPO score with positive-weight coverage count k/m (PC-09c)."""

    mpo_arith: float | None
    mpo_geo: float | None
    coverage_k: Annotated[int, Field(ge=0)]
    coverage_m: Annotated[int, Field(ge=0)]


def evaluate_mpo_desirability(x: float | None, spec: MpoEndpointSpec) -> float | None:
    """Evaluate single-endpoint plateau-first desirability u_i(x_i) in [0, 1] (PC-04, PC-09c).

    Non-finite inputs (x is None, NaN, +inf, -inf) return None so callers exclude the endpoint.
    """
    if x is None or isinstance(x, bool) or not isinstance(x, (int, float)):
        return None
    fval = float(x)
    if not math.isfinite(fval):
        return None
    # Step 2: Plateau First (Closed Interval)
    if spec.b <= fval <= spec.c:
        return 1.0
    # Step 3: Outside Bounds
    if fval <= spec.a or fval >= spec.d:
        return 0.0
    # Step 4: Left Ramp (guaranteed a < fval < b, finite b - a > 0)
    if spec.a < fval < spec.b:
        return (fval - spec.a) / (spec.b - spec.a)
    # Step 5: Right Ramp (guaranteed c < fval < d, finite d - c > 0)
    return (spec.d - fval) / (spec.d - spec.c)


def evaluate_mpo_score(
    specs: Sequence[MpoEndpointSpec],
    values: Mapping[str, float | None],
    *,
    epsilon: float = 0.001,
) -> MpoEvaluationResult:
    """Compute weighted arithmetic and geometric MPO scores with positive-weight k/m coverage."""
    _ensure_finite_number(epsilon, "epsilon")
    if epsilon <= 0.0 or epsilon > 1.0:
        raise ValueError(f"epsilon must be in (0, 1], got {epsilon!r}")

    positive_specs = [spec for spec in specs if spec.weight > 0.0]
    m = len(positive_specs)
    if m == 0:
        return MpoEvaluationResult(mpo_arith=None, mpo_geo=None, coverage_k=0, coverage_m=0)

    k = 0
    weight_sum = 0.0
    arith_num = 0.0
    geo_log_num = 0.0
    for spec in positive_specs:
        u = evaluate_mpo_desirability(values.get(spec.name), spec)
        if u is None:
            continue
        k += 1
        weight_sum += spec.weight
        arith_num += spec.weight * u
        geo_log_num += spec.weight * math.log(max(u, epsilon))

    if k == 0 or weight_sum <= 0.0:
        return MpoEvaluationResult(mpo_arith=None, mpo_geo=None, coverage_k=0, coverage_m=m)

    return MpoEvaluationResult(
        mpo_arith=arith_num / weight_sum,
        mpo_geo=math.exp(geo_log_num / weight_sum),
        coverage_k=k,
        coverage_m=m,
    )
