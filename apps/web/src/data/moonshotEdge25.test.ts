import { describe, expect, it } from "vitest";
import {
  ALL_COHORT_COMPOUNDS,
  DEFAULT_FILTER_STATE,
  describeChiralSeparationState,
  edge25Fixture,
  filterCompounds,
} from "./moonshotEdge25";
import { RENDERED_STRUCTURE_COUNT, getStructureSvgUrl } from "./structureSvgs";

describe("moonshotEdge25 fixture adapter", () => {
  it("loads all 25 audited compounds and preserves non-representative sampling constraint", () => {
    expect(edge25Fixture.sampling_methodology.sample_size).toBe(25);
    expect(edge25Fixture.sampling_methodology.extrapolation_prohibited).toBe(true);
    expect(ALL_COHORT_COMPOUNDS).toHaveLength(25);
  });

  it("loads 24 static RDKit SVGs and keeps JON-UIO-82a15e73-12 excluded", () => {
    expect(RENDERED_STRUCTURE_COUNT).toBe(24);
    expect(getStructureSvgUrl("JON-UIO-82a15e73-12")).toBeNull();

    const first = ALL_COHORT_COMPOUNDS[0];
    expect(first?.record.identity.source_compound_id).toBe("JON-UIO-82a15e73-12");
    expect(first?.isExcludedInvalidSmiles).toBe(true);
    expect(first?.svgUrl).toBeNull();

    for (const item of ALL_COHORT_COMPOUNDS.slice(1)) {
      expect(item.isExcludedInvalidSmiles).toBe(false);
      expect(item.svgUrl).not.toBeNull();
    }
  });

  it("surfaces the exact 7 source_compound_id vs canonical_cid mismatches", () => {
    const mismatches = ALL_COHORT_COMPOUNDS.filter((item) => item.hasCanonicalCidMismatch);
    expect(mismatches).toHaveLength(7);
  });

  it("never labels suspected_override as confirmed", () => {
    const overrides = ALL_COHORT_COMPOUNDS.filter(
      (item) =>
        item.record.contract_evaluation.structure_selection.structure_identity_status ===
        "suspected_override",
    );
    expect(overrides).toHaveLength(6);
    for (const item of overrides) {
      expect(item.record.contract_evaluation.structure_selection.structure_disagreement_flag).toBe(
        true,
      );
    }
  });

  it("preserves three-state D-10a chiral_separation_performed semantics across true, false, and null", () => {
    expect(describeChiralSeparationState(true)).toMatchObject({
      stateCode: "true",
      shortLabel: "Performed (true)",
    });
    expect(describeChiralSeparationState(false)).toMatchObject({
      stateCode: "false",
      shortLabel: "Not performed (false)",
    });
    expect(describeChiralSeparationState(null)).toMatchObject({
      stateCode: "null",
      shortLabel: "Unknown / unrecorded (null)",
    });

    for (const item of ALL_COHORT_COMPOUNDS) {
      expect(item.record.observed_chiral_provenance.chiral_separation_performed).toBeNull();
    }
  });

  it("filters accurately by search query, protocol, stereo status, and quick flags", () => {
    expect(filterCompounds(ALL_COHORT_COMPOUNDS, DEFAULT_FILTER_STATE)).toHaveLength(25);
    expect(
      filterCompounds(ALL_COHORT_COMPOUNDS, {
        ...DEFAULT_FILTER_STATE,
        query: "JON-UIO-82a15e73-12",
      }),
    ).toHaveLength(1);
    expect(
      filterCompounds(ALL_COHORT_COMPOUNDS, {
        ...DEFAULT_FILTER_STATE,
        protocol: "dual",
      }),
    ).toHaveLength(15);
    expect(
      filterCompounds(ALL_COHORT_COMPOUNDS, {
        ...DEFAULT_FILTER_STATE,
        stereo: "unknown_absolute_stereo",
      }),
    ).toHaveLength(4);
    expect(
      filterCompounds(ALL_COHORT_COMPOUNDS, {
        ...DEFAULT_FILTER_STATE,
        quickFlags: ["cid_mismatch"],
      }),
    ).toHaveLength(7);
    expect(
      filterCompounds(ALL_COHORT_COMPOUNDS, {
        ...DEFAULT_FILTER_STATE,
        quickFlags: ["unconvertible"],
      }).map((item) => item.record.identity.source_compound_id),
    ).toEqual(["ALP-POS-79636100-2"]);
  });
});
