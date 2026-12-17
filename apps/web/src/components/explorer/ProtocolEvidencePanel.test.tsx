import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import {
  ALL_COHORT_COMPOUNDS,
  type CompoundViewModel,
  computeFluorescenceCensoredMetadata,
} from "../../data/moonshotEdge25";
import { ProtocolEvidencePanel } from "./ProtocolEvidencePanel";

function getCompoundOrThrow(sourceCompoundId: string): CompoundViewModel {
  const found = ALL_COHORT_COMPOUNDS.find(
    (item) => item.record.identity.source_compound_id === sourceCompoundId,
  );
  if (!found) {
    throw new Error(`Compound ${sourceCompoundId} not found in ALL_COHORT_COMPOUNDS`);
  }
  return found;
}

describe("ProtocolEvidencePanel scientific evidence & censoring fidelity", () => {
  it("renders #09 Fluorescence replicate conflict and numeric spread while keeping RapidFire unavailable", () => {
    render(<ProtocolEvidencePanel compound={getCompoundOrThrow("ALP-POS-ce760d3f-4")} />);

    expect(screen.getByText(/Replicate conflict \(>0\.5 log10\)/i)).toBeInTheDocument();
    expect(screen.getByText(/0\.545/)).toBeInTheDocument();
    expect(screen.getAllByText(/48\.1/).length).toBeGreaterThan(0);
    expect(screen.getAllByText(/13\.7/).length).toBeGreaterThan(0);
    expect(screen.getByText(/no RapidFire IC50 data recorded/i)).toBeInTheDocument();
  });

  it("renders #11 RapidFire replicate conflict and spread strictly separated from Fluorescence", () => {
    render(<ProtocolEvidencePanel compound={getCompoundOrThrow("ALP-POS-ce760d3f-8")} />);

    expect(screen.getByText(/Replicate conflict \(>0\.5 log10\)/i)).toBeInTheDocument();
    expect(screen.getByText(/0\.548/)).toBeInTheDocument();
    expect(screen.getByText(/pIC50 = 4\.507/)).toBeInTheDocument();
    expect(screen.getAllByText(/pIC50 = 4\.107/).length).toBeGreaterThan(0);
  });

  it.each([
    {
      id: "AAR-POS-5507155c-1",
      rawFloat: "99.49999999999997",
      exactForbidden: "pIC50 = 4.002",
      bound: "pIC50 < 4.002",
    },
    {
      id: "AAR-RCN-28a8122f-1",
      rawFloat: "99.49999999999997",
      exactForbidden: "pIC50 = 4.002",
      bound: "pIC50 < 4.002",
    },
    {
      id: "ALP-POS-c59291d4-5",
      rawFloat: "0.049999999999999996",
      exactForbidden: "pIC50 = 7.301",
      bound: "pIC50 > 7.301",
    },
    {
      id: "AAR-RCN-78cf61f7-1",
      rawFloat: "99.49999999999997",
      exactForbidden: "pIC50 = 4.002",
      bound: "pIC50 < 4.002",
    },
  ])(
    "suppresses exact derived pIC50 and preserves raw float + censored polarity for $id",
    ({ id, rawFloat, exactForbidden, bound }) => {
      const compound = getCompoundOrThrow(id);
      const { container } = render(<ProtocolEvidencePanel compound={compound} />);

      expect(container.textContent).not.toContain(exactForbidden);
      expect(screen.getByText(`${rawFloat} µM`)).toBeInTheDocument();
      expect(screen.getByText(/Qualifier-Stripped Float Alert/i)).toBeInTheDocument();
      expect(screen.getAllByText(new RegExp(bound)).length).toBeGreaterThan(0);
    },
  );

  it("handles ASAP-only censored bounds and conflicting censored bounds without hardcoded '<' fallback", () => {
    const asapOnlyLower = computeFluorescenceCensoredMetadata(null, [
      {
        csv_data_row_index: 1,
        semiquant_raw: "Strong",
        converted: {
          derived_activity_type: "pIC50",
          derived_value: 7.30103,
          derived_qualifier: ">",
          is_censored: true,
          conversion_formula: "pIC50 = 6 - log10(IC50_uM)",
          raw_value: 0.05,
          raw_units: "uM",
          raw_qualifier: "<",
        },
      },
    ]);
    expect(asapOnlyLower).toEqual({
      isCensored: true,
      qualifier: ">",
      boundLabel: "pIC50 > 7.301",
    });

    const conflicting = computeFluorescenceCensoredMetadata(null, [
      {
        csv_data_row_index: 1,
        semiquant_raw: "Weak",
        converted: {
          derived_activity_type: "pIC50",
          derived_value: 4.0,
          derived_qualifier: "<",
          is_censored: true,
          conversion_formula: "pIC50 = 6 - log10(IC50_uM)",
          raw_value: 100,
          raw_units: "uM",
          raw_qualifier: ">",
        },
      },
      {
        csv_data_row_index: 2,
        semiquant_raw: "Strong",
        converted: {
          derived_activity_type: "pIC50",
          derived_value: 7.3,
          derived_qualifier: ">",
          is_censored: true,
          conversion_formula: "pIC50 = 6 - log10(IC50_uM)",
          raw_value: 0.05,
          raw_units: "uM",
          raw_qualifier: "<",
        },
      },
    ]);
    expect(conflicting).toEqual({
      isCensored: true,
      qualifier: "conflicting",
      boundLabel: "Conflicting censored bounds (unknown)",
    });

    const base = getCompoundOrThrow("ALP-POS-c59291d4-5");
    const syntheticAsapOnly: CompoundViewModel = {
      ...base,
      isFluorescenceCensored: true,
      fluorescenceCensoredQualifier: ">",
      fluorescenceCensoredBoundLabel: "pIC50 > 7.301",
      record: {
        ...base.record,
        contract_evaluation: {
          ...base.record.contract_evaluation,
          fluorescence_weizmann_replicate_summary: null,
        },
      },
    };
    render(<ProtocolEvidencePanel compound={syntheticAsapOnly} />);
    expect(screen.getByText("Censored (>)")).toBeInTheDocument();
    expect(screen.queryByText("Censored (<)")).not.toBeInTheDocument();
  });

  it("renders #22 unverified 99.5 sentinel alert", () => {
    render(<ProtocolEvidencePanel compound={getCompoundOrThrow("ADA-UCB-dc2b944c-13")} />);
    expect(screen.getByText(/Unverified 99\.5 Sentinel Alert/i)).toBeInTheDocument();
  });

  it("renders #03 unverified 99.0 RapidFire sentinel alert", () => {
    render(<ProtocolEvidencePanel compound={getCompoundOrThrow("AAR-POS-0daf6b7e-11")} />);
    expect(screen.getByText(/Unverified 99\.0 Sentinel Alert/i)).toBeInTheDocument();
    expect(screen.getByText("Unverified 99.0 sentinel")).toBeInTheDocument();
  });

  it("renders #14 trypsin 99.0 sentinel and nephelometry 20/100 uM non-convertible records", () => {
    render(<ProtocolEvidencePanel compound={getCompoundOrThrow("ALP-POS-c59291d4-5")} />);

    expect(screen.getByText(/Unverified 99\.0 Counter-Assay Sentinel/i)).toBeInTheDocument();
    expect(
      screen.getByText(/Nephelometry and trypsin counter-screen readouts are non-convertible/i),
    ).toBeInTheDocument();
    expect(screen.getByText("20 µM")).toBeInTheDocument();
    expect(screen.getByText("100 µM")).toBeInTheDocument();
    expect(screen.getByText(/Nephelometry Solubility \(2 JSON record\(s\)\)/i)).toBeInTheDocument();
  });

  it("renders #15 qualitative unconvertible text without fabricating Fluorescence derived summary", () => {
    render(<ProtocolEvidencePanel compound={getCompoundOrThrow("ALP-POS-79636100-2")} />);

    expect(screen.getByText("(IC50 could not be calculated)")).toBeInTheDocument();
    expect(
      screen.getByText(/Unconvertible qualitative text — zero derived value/i),
    ).toBeInTheDocument();
    expect(
      screen.getByText(
        /Unavailable — unconvertible qualitative text; zero derived summary fabricated/i,
      ),
    ).toBeInTheDocument();
    expect(screen.getByText("pIC50 = 4.207")).toBeInTheDocument();
  });
});
