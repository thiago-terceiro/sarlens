import { CONTRACTS_STATUS } from "@sarlens/contracts";
import { useCallback, useEffect, useRef, useState } from "react";
import { CohortOverview } from "./components/explorer/CohortOverview";
import { CompoundDetailInspector } from "./components/explorer/CompoundDetailInspector";
import { StatusBadge } from "./components/explorer/StatusBadge";
import { getRuntimeConfig } from "./config/env";
import {
  ALL_COHORT_COMPOUNDS,
  edge25Fixture,
  sourceProvenanceFixture,
} from "./data/moonshotEdge25";
import { RENDERED_STRUCTURE_COUNT } from "./data/structureSvgs";

export function App() {
  const runtimeConfig = getRuntimeConfig();
  const [selectedCompoundId, setSelectedCompoundId] = useState<string | null>(null);
  const lastTriggerRef = useRef<HTMLButtonElement | null>(null);
  const wasInspectorOpenRef = useRef<boolean>(false);

  const selectedCompound =
    selectedCompoundId === null
      ? null
      : (ALL_COHORT_COMPOUNDS.find(
          (item) => item.record.identity.compound_id === selectedCompoundId,
        ) ?? null);

  useEffect(() => {
    const isOpen = selectedCompoundId !== null;
    if (wasInspectorOpenRef.current && !isOpen) {
      lastTriggerRef.current?.focus();
    }
    wasInspectorOpenRef.current = isOpen;
  }, [selectedCompoundId]);

  const handleInspectCompound = useCallback(
    (compoundId: string, triggerElement: HTMLButtonElement) => {
      lastTriggerRef.current = triggerElement;
      setSelectedCompoundId(compoundId);
    },
    [],
  );

  const handleCloseInspector = useCallback(() => {
    setSelectedCompoundId(null);
  }, []);

  const handleSelectIndex = useCallback((nextCohortIndex: number) => {
    const target = ALL_COHORT_COMPOUNDS[nextCohortIndex - 1];
    if (target) {
      setSelectedCompoundId(target.record.identity.compound_id);
    }
  }, []);

  return (
    <div className="flex min-h-screen flex-col bg-slate-50 text-slate-900">
      <header className="border-b border-slate-300 bg-white">
        <div className="mx-auto flex w-full max-w-6xl flex-wrap items-center justify-between gap-4 px-4 py-4 sm:px-6">
          <div className="flex items-center gap-3">
            <div
              aria-hidden="true"
              className="flex h-10 w-10 items-center justify-center rounded-lg bg-slate-900 text-sm font-bold tracking-tight text-white"
            >
              SL
            </div>
            <div>
              <h1 className="text-lg font-bold tracking-tight text-slate-950">
                SARLens · Moonshot Evidence Explorer
              </h1>
              <p className="text-sm text-slate-700">
                Local-Only Read-Only Audit Workbench — 25 COVID Moonshot Edge-Case Compounds
              </p>
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <StatusBadge label="Read-Only · Local Fixtures" tone="info" symbol="ℹ" />
            <StatusBadge
              label={`${RENDERED_STRUCTURE_COUNT} Static RDKit SVGs / 1 Excluded`}
              tone="neutral"
              symbol="•"
            />
          </div>
        </div>
      </header>

      <main className="mx-auto w-full max-w-6xl flex-1 px-4 py-6 sm:px-6">
        <CohortOverview
          selectedCompoundId={selectedCompoundId}
          onInspectCompound={handleInspectCompound}
        />
      </main>

      <footer className="border-t border-slate-300 bg-white">
        <div className="mx-auto flex w-full max-w-6xl flex-wrap items-center justify-between gap-2 px-4 py-4 text-xs text-slate-700 sm:px-6">
          <span>
            Pinned sources: PostEra{" "}
            <code>{edge25Fixture.provenance_ref.postera_commit_sha.slice(0, 8)}</code> · ASAP{" "}
            <code>{edge25Fixture.provenance_ref.asap_commit_sha.slice(0, 8)}</code> ·{" "}
            {sourceProvenanceFixture.ticket_id}
          </span>
          <span className="font-mono">
            assets={runtimeConfig.assetsBaseUrl} · contracts={CONTRACTS_STATUS} · mode=
            {runtimeConfig.appEnv}
          </span>
        </div>
      </footer>

      <CompoundDetailInspector
        compound={selectedCompound}
        totalCount={ALL_COHORT_COMPOUNDS.length}
        onClose={handleCloseInspector}
        onSelectIndex={handleSelectIndex}
      />
    </div>
  );
}
