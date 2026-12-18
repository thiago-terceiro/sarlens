import { fireEvent, render, screen, within } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { App } from "./App";

describe("Moonshot Evidence Explorer (AI-180)", () => {
  it("renders all 25 audited compounds, disclaimer, and protocol-separated cards", () => {
    render(<App />);

    expect(
      screen.getByRole("heading", { level: 1, name: /SARLens · Moonshot Evidence Explorer/i }),
    ).toBeInTheDocument();
    expect(
      screen.getByText(
        /Deterministic Stratified Test Cohort — Not the Full COVID Moonshot Dataset/i,
      ),
    ).toBeInTheDocument();
    expect(screen.getByText(/Showing 25 of 25 audited compounds/i)).toBeInTheDocument();

    const invalidCard = screen.getByTestId("compound-card-JON-UIO-82a15e73-12");
    expect(within(invalidCard).getByText(/Invalid SMILES Excluded/i)).toBeInTheDocument();
    expect(within(invalidCard).getByText(/Excluded \(invalid_smiles\)/i)).toBeInTheDocument();
  });

  it("never labels suspected_override as confirmed and keeps protocols separated", () => {
    render(<App />);

    const overrideCard = screen.getByTestId("compound-card-EDG-MED-971238d3-5");
    expect(within(overrideCard).getByText(/Structure: Suspected override/i)).toBeInTheDocument();
    expect(within(overrideCard).queryByText(/Structure: Confirmed/i)).not.toBeInTheDocument();
    expect(within(overrideCard).getByText(/Fluorescence \(f_\*\)/i)).toBeInTheDocument();
    expect(within(overrideCard).getByText(/RapidFire \(r_\*\)/i)).toBeInTheDocument();
  });

  it("preserves censored < / > polarity inversion and unconvertible qualitative text", () => {
    render(<App />);

    const upperCensoredCard = screen.getByTestId("compound-card-AAR-POS-5507155c-1");
    expect(within(upperCensoredCard).getByText(/pIC50 < 4\.002/i)).toBeInTheDocument();
    expect(within(upperCensoredCard).queryByText(/pIC50 = 4\.002/i)).not.toBeInTheDocument();

    const lowerCensoredCard = screen.getByTestId("compound-card-ALP-POS-c59291d4-5");
    expect(within(lowerCensoredCard).getByText(/pIC50 > 7\.301/i)).toBeInTheDocument();
    expect(within(lowerCensoredCard).queryByText(/pIC50 = 7\.301/i)).not.toBeInTheDocument();

    const unconvCard = screen.getByTestId("compound-card-ALP-POS-79636100-2");
    expect(
      within(unconvCard).getByText(/No derived summary \(unconvertible text\)/i),
    ).toBeInTheDocument();
    expect(within(unconvCard).getByText(/pIC50 = 4\.207/i)).toBeInTheDocument();
  });

  it("opens Detail Inspector, navigates Previous/Next, closes on Escape, and restores trigger focus", () => {
    render(<App />);

    const triggerButton = screen.getByRole("button", { name: /Inspect #19 AAR-POS-d2a4d1df-27/i });
    triggerButton.focus();
    fireEvent.click(triggerButton);

    const dialog = screen.getByRole("dialog");
    expect(dialog).toHaveAttribute("data-modal", "true");
    expect(document.activeElement).toBe(
      within(dialog).getByRole("button", { name: "Close Inspector" }),
    );
    expect(
      within(dialog).getByRole("heading", { level: 2, name: "AAR-POS-d2a4d1df-27" }),
    ).toBeInTheDocument();
    expect(
      within(dialog).getByText("PostEra Covalent Flag vs. ASAP Non-Covalent Contradiction"),
    ).toBeInTheDocument();
    expect(within(dialog).getByText("covalent_linkage_status_from_csv")).toBeInTheDocument();
    expect(within(dialog).getByText("Pinned Source File & Row Traceability")).toBeInTheDocument();

    fireEvent.click(within(dialog).getByRole("button", { name: "Next" }));
    expect(
      within(dialog).getByRole("heading", { level: 2, name: "ALP-POS-568d9d36-1" }),
    ).toBeInTheDocument();

    fireEvent(dialog, new Event("cancel", { cancelable: true }));
    expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
    expect(document.activeElement).toBe(triggerButton);
  });

  it("toggles Full-Dataset Audit Context separately without conflating 25-compound cohort counts", () => {
    render(<App />);

    expect(screen.getByText(/Showing 25 of 25 audited compounds/i)).toBeInTheDocument();
    expect(screen.queryByText(/20,997/)).not.toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: "Show Full-Dataset Audit Context" }));
    expect(
      screen.getByText(
        /Full-Dataset Empirical Audit Summary \(Kept Separate from 25-Compound Cohort Counts\)/i,
      ),
    ).toBeInTheDocument();
    expect(screen.getByText(/20,997 \/ 20,996/)).toBeInTheDocument();
    expect(screen.getByText(/Showing 25 of 25 audited compounds/i)).toBeInTheDocument();
  });

  it("filters cohort locally by quick flags and search query", () => {
    render(<App />);

    fireEvent.click(screen.getByRole("button", { name: /CID Mismatch \(7\)/i }));
    expect(screen.getByText(/Showing 7 of 25 audited compounds/i)).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: /Reset Filters/i }));
    expect(screen.getByText(/Showing 25 of 25 audited compounds/i)).toBeInTheDocument();

    fireEvent.change(screen.getByLabelText(/Search ID, InChIKey, or Tag/i), {
      target: { value: "ALP-POS-ce760d3f-8" },
    });
    expect(screen.getByText(/Showing 1 of 25 audited compounds/i)).toBeInTheDocument();
  });
});
