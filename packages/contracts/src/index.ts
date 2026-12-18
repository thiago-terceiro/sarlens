export const CONTRACTS_PACKAGE_NAME = "@sarlens/contracts";
export const CONTRACTS_STATUS = "foundation-pending-t03";

export interface WorkspaceRuntimeConfig {
  readonly assetsBaseUrl: string;
  readonly appEnv: string;
}

const DEFAULT_ASSETS_BASE_URL = "/assets";

/**
 * Normalize VITE_ASSETS_BASE_URL to a clean relative root path or HTTP(S) URL
 * without trailing slashes, rejecting unsafe schemes such as javascript:.
 */
export function normalizeAssetsBaseUrl(rawUrl: string | undefined): string {
  if (rawUrl === undefined) {
    return DEFAULT_ASSETS_BASE_URL;
  }

  const trimmed = rawUrl.trim();
  if (trimmed === "") {
    return DEFAULT_ASSETS_BASE_URL;
  }

  if (trimmed.startsWith("/")) {
    if (trimmed.startsWith("//")) {
      throw new Error(
        `Invalid VITE_ASSETS_BASE_URL "${rawUrl}": protocol-relative URLs are not permitted.`,
      );
    }
    const stripped = trimmed.replace(/\/+$/, "");
    return stripped === "" ? "/" : stripped;
  }

  let parsed: URL;
  try {
    parsed = new URL(trimmed);
  } catch {
    throw new Error(
      `Invalid VITE_ASSETS_BASE_URL "${rawUrl}": expected a leading "/" path or http(s):// URL.`,
    );
  }

  if (parsed.protocol !== "http:" && parsed.protocol !== "https:") {
    throw new Error(
      `Invalid VITE_ASSETS_BASE_URL "${rawUrl}": unsupported protocol "${parsed.protocol}".`,
    );
  }

  return trimmed.replace(/\/+$/, "");
}
