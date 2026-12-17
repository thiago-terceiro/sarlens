import { describe, expect, it } from "vitest";
import { CONTRACTS_PACKAGE_NAME, CONTRACTS_STATUS, normalizeAssetsBaseUrl } from "./index.js";

describe("@sarlens/contracts foundation", () => {
  it("exports foundation metadata constants", () => {
    expect(CONTRACTS_PACKAGE_NAME).toBe("@sarlens/contracts");
    expect(CONTRACTS_STATUS).toBe("foundation-pending-t03");
  });

  it("defaults to /assets when undefined or blank", () => {
    expect(normalizeAssetsBaseUrl(undefined)).toBe("/assets");
    expect(normalizeAssetsBaseUrl("")).toBe("/assets");
    expect(normalizeAssetsBaseUrl("   ")).toBe("/assets");
  });

  it("normalizes relative paths and strips trailing slashes", () => {
    expect(normalizeAssetsBaseUrl("/assets")).toBe("/assets");
    expect(normalizeAssetsBaseUrl("/assets/")).toBe("/assets");
    expect(normalizeAssetsBaseUrl(" /cdn/sarlens/// ")).toBe("/cdn/sarlens");
    expect(normalizeAssetsBaseUrl("/")).toBe("/");
  });

  it("accepts http and https URLs and strips trailing slashes", () => {
    expect(normalizeAssetsBaseUrl("https://assets.sarlens.org/v1/")).toBe(
      "https://assets.sarlens.org/v1",
    );
    expect(normalizeAssetsBaseUrl("http://localhost:8787/assets")).toBe(
      "http://localhost:8787/assets",
    );
  });

  it("rejects unsafe schemes, protocol-relative URLs, and malformed values", () => {
    expect(() => normalizeAssetsBaseUrl("javascript:alert(1)")).toThrow();
    expect(() => normalizeAssetsBaseUrl("data:text/plain,hello")).toThrow();
    expect(() => normalizeAssetsBaseUrl("//evil.example/assets")).toThrow();
    expect(() => normalizeAssetsBaseUrl("assets/relative")).toThrow();
  });
});
