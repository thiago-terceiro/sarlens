import { type WorkspaceRuntimeConfig, normalizeAssetsBaseUrl } from "@sarlens/contracts";

export function getRuntimeConfig(): WorkspaceRuntimeConfig {
  return {
    assetsBaseUrl: normalizeAssetsBaseUrl(import.meta.env.VITE_ASSETS_BASE_URL),
    appEnv: import.meta.env.MODE,
  };
}
