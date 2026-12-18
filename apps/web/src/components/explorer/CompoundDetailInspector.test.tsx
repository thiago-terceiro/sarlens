import { fireEvent, render, screen, within } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { ALL_COHORT_COMPOUNDS, type CompoundViewModel } from "../../data/moonshotEdge25";
import { CompoundDetailInspector } from "./CompoundDetailInspector";

function getCompoundOrThrow(sourceCompoundId: string): CompoundViewModel {
  const found = ALL_COHORT_COMPOUNDS.find(
    (item) => item.record.identity.source_compound_id === sourceCompoundId,
  );
  if (!found) {
    throw new Error(`Compound ${sourceCompoundId} not found`);
  }
  return found;
}

describe("CompoundDetailInspector modal & evidence behavior", () => {
  it("opens as a modal dialog via showModal(), focuses inside, and traps Tab/Shift+Tab", () => {
    const onClose = vi.fn();
    const onSelectIndex = vi.fn();

    render(
      <CompoundDetailInspector
        compound={getCompoundOrThrow("EDG-MED-971238d3-5")}
        totalCount={ALL_COHORT_COMPOUNDS.length}
        onClose={onClose}
        onSelectIndex={onSelectIndex}
      />,
    );

    const dialog = screen.getByRole("dialog");
    expect(dialog).toHaveAttribute("open");
    expect(dialog).toHaveAttribute("data-modal", "true");
    expect(dialog).not.toHaveAttribute("aria-modal");
    expect(
      screen.queryByRole("button", { name: /Dismiss inspector overlay/i }),
    ).not.toBeInTheDocument();

    const closeBtn = screen.getByRole("button", { name: "Close Inspector" });
    expect(document.activeElement).toBe(closeBtn);

    // Tab on last focusable element wraps to first enabled element (Previous)
    const prevBtn = screen.getByRole("button", { name: "Previous" });
    fireEvent.keyDown(dialog, { key: "Tab" });
    expect(document.activeElement).toBe(prevBtn);

    // Shift+Tab on first enabled element wraps to last focusable element (Close Inspector)
    fireEvent.keyDown(dialog, { key: "Tab", shiftKey: true });
    expect(document.activeElement).toBe(closeBtn);
  });

  it("supports Previous/Next navigation and Escape cancel handling", () => {
    const onClose = vi.fn();
    const onSelectIndex = vi.fn();
    const compound4 = getCompoundOrThrow("EDG-MED-971238d3-5");

    render(
      <CompoundDetailInspector
        compound={compound4}
        totalCount={ALL_COHORT_COMPOUNDS.length}
        onClose={onClose}
        onSelectIndex={onSelectIndex}
      />,
    );

    fireEvent.click(screen.getByRole("button", { name: "Previous" }));
    expect(onSelectIndex).toHaveBeenCalledWith(3);

    fireEvent.click(screen.getByRole("button", { name: "Next" }));
    expect(onSelectIndex).toHaveBeenCalledWith(5);

    const dialog = screen.getByRole("dialog");
    fireEvent(dialog, new Event("cancel", { cancelable: true }));
    expect(onClose).toHaveBeenCalledTimes(1);
  });

  it("displays verbatim registration SMILES, suspected SMILES, and selection rationale for #04", () => {
    render(
      <CompoundDetailInspector
        compound={getCompoundOrThrow("EDG-MED-971238d3-5")}
        totalCount={ALL_COHORT_COMPOUNDS.length}
        onClose={vi.fn()}
        onSelectIndex={vi.fn()}
      />,
    );

    const dialog = screen.getByRole("dialog");
    expect(
      within(dialog).getByText("NC[C@]1(CCOc2ccc(Cl)cc12)C(=O)Nc1cncc2ccccc12"),
    ).toBeInTheDocument();
    expect(
      within(dialog).getByText("Cl.Cl.NC[C@@]1(C(=O)Nc2cncc3ccccc23)CCOc2ccc(Cl)cc21 |o1:4|"),
    ).toBeInTheDocument();
    expect(within(dialog).getByText(/valid_suspected_smiles_override/i)).toBeInTheDocument();
  });

  it("displays #19 source trace rows, full pinned commit SHAs, contradiction, and limitations", () => {
    render(
      <CompoundDetailInspector
        compound={getCompoundOrThrow("AAR-POS-d2a4d1df-27")}
        totalCount={ALL_COHORT_COMPOUNDS.length}
        onClose={vi.fn()}
        onSelectIndex={vi.fn()}
      />,
    );

    const dialog = screen.getByRole("dialog");
    expect(within(dialog).getByText("csv row 4736")).toBeInTheDocument();
    expect(within(dialog).getByText("csv row 2426")).toBeInTheDocument();
    expect(within(dialog).getByText("csv row 2115")).toBeInTheDocument();
    expect(within(dialog).getByText("csv row 3")).toBeInTheDocument();
    expect(
      within(dialog).getAllByText(/06c1a333dd6a6a80846ef57176489ef91ce39771/).length,
    ).toBeGreaterThan(0);
    expect(
      within(dialog).getAllByText(/bb7317c5f8c122de5190fbaf7fc9e92d1077841b/).length,
    ).toBeGreaterThan(0);
    expect(
      within(dialog).getByText(/Cross-source mechanism contradiction: PostEra flags a covalent/i),
    ).toBeInTheDocument();
  });
});
