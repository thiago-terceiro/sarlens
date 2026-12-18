import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { App } from "./App";

describe("App foundation shell", () => {
  it("renders the SARLens identity and empty workspace state", () => {
    render(<App />);

    expect(screen.getByRole("heading", { level: 1, name: "SARLens" })).toBeInTheDocument();
    expect(
      screen.getByRole("heading", { level: 2, name: "No campaign dataset loaded" }),
    ).toBeInTheDocument();
    expect(screen.getByText("/assets")).toBeInTheDocument();
    expect(screen.getByText("foundation-pending-t03")).toBeInTheDocument();
  });
});
