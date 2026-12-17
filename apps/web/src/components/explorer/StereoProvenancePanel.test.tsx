import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import type { ObservedChiralProvenance } from "../../data/moonshotEdge25";
import { StereoProvenancePanel } from "./StereoProvenancePanel";

const BASE_PROVENANCE: ObservedChiralProvenance = {
  batch_numbers: [],
  batch_ids: [],
  cdd_id: "CVD-TEST-001",
  chiral_separation_performed: null,
  chiral_separation_batch_id_available: false,
  enantiomer_fraction_label_available: false,
  chiral_provenance_confidence: "none",
  eligible_for_chirality_cliff_unknown_abs: false,
  evidence_note: "Test provenance record.",
};

describe("StereoProvenancePanel D-10a three-state renderer", () => {
  it("renders null explicitly as unknown/unrecorded and never as false", () => {
    render(
      <StereoProvenancePanel
        effectiveStereoStatus="unknown_absolute_stereo"
        excludedReason={null}
        chiralProvenance={{ ...BASE_PROVENANCE, chiral_separation_performed: null }}
      />,
    );

    expect(screen.getByText(/Unknown \/ unrecorded \(null\)/i)).toBeInTheDocument();
    expect(screen.getByText(/null \(unknown \/ unrecorded\)/i)).toBeInTheDocument();
    expect(screen.queryByText(/Not performed \(false\)/i)).not.toBeInTheDocument();
  });

  it("renders true distinctly when positive separation evidence exists", () => {
    render(
      <StereoProvenancePanel
        effectiveStereoStatus="defined_single_isomer"
        excludedReason={null}
        chiralProvenance={{
          ...BASE_PROVENANCE,
          chiral_separation_performed: true,
          chiral_provenance_confidence: "verified_experimental",
        }}
      />,
    );

    expect(screen.getByText(/Performed \(true\)/i)).toBeInTheDocument();
    expect(screen.getByText("true")).toBeInTheDocument();
  });

  it("renders false distinctly when independent evidence confirms no separation", () => {
    render(
      <StereoProvenancePanel
        effectiveStereoStatus="unresolved_mixture_racemate"
        excludedReason={null}
        chiralProvenance={{
          ...BASE_PROVENANCE,
          chiral_separation_performed: false,
          chiral_provenance_confidence: "curated_metadata",
        }}
      />,
    );

    expect(screen.getByText(/Not performed \(false\)/i)).toBeInTheDocument();
    expect(screen.getByTestId("chiral-separation-performed-value")).toHaveTextContent("false");
  });
});
