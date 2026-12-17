const svgModules = import.meta.glob<string>("../assets/structures/*.svg", {
  eager: true,
  import: "default",
});

const svgUrlByCompoundId = new Map<string, string>();

for (const [modulePath, assetUrl] of Object.entries(svgModules)) {
  const fileName = modulePath.split("/").pop() ?? "";
  if (fileName.endsWith(".svg")) {
    const compoundId = fileName.slice(0, -4);
    svgUrlByCompoundId.set(compoundId, assetUrl);
  }
}

export const RENDERED_STRUCTURE_COUNT = svgUrlByCompoundId.size;

export function getStructureSvgUrl(sourceCompoundId: string): string | null {
  return svgUrlByCompoundId.get(sourceCompoundId) ?? null;
}
