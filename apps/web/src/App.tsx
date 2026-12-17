import { CONTRACTS_STATUS } from "@sarlens/contracts";
import { getRuntimeConfig } from "./config/env";

export function App() {
  const runtimeConfig = getRuntimeConfig();

  return (
    <div className="min-h-screen flex flex-col bg-slate-50 text-slate-900">
      <header className="border-b border-slate-300 bg-white">
        <div className="mx-auto flex w-full max-w-5xl flex-wrap items-center justify-between gap-4 px-4 py-4 sm:px-6">
          <div className="flex items-center gap-3">
            <div
              aria-hidden="true"
              className="flex h-10 w-10 items-center justify-center rounded-lg bg-slate-900 text-sm font-bold tracking-tight text-white"
            >
              SL
            </div>
            <div>
              <h1 className="text-lg font-bold tracking-tight text-slate-900">SARLens</h1>
              <p className="text-sm text-slate-700">
                Structure–Activity &amp; 3D Binding Landscape Workbench
              </p>
            </div>
          </div>
          <span className="inline-flex items-center rounded-md border border-slate-400 bg-slate-100 px-3 py-1 text-xs font-semibold text-slate-900">
            Foundation · T01
          </span>
        </div>
      </header>

      <main className="mx-auto flex w-full max-w-5xl flex-1 flex-col justify-center px-4 py-12 sm:px-6">
        <section
          aria-labelledby="empty-workspace-heading"
          className="rounded-xl border border-slate-300 bg-white p-6 shadow-xs sm:p-8"
        >
          <p className="text-xs font-semibold uppercase tracking-wider text-slate-700">
            Workspace Shell Ready
          </p>
          <h2
            id="empty-workspace-heading"
            className="mt-2 text-2xl font-bold tracking-tight text-slate-900"
          >
            No campaign dataset loaded
          </h2>
          <p className="mt-3 max-w-2xl text-base leading-relaxed text-slate-700">
            The SARLens monorepo and web runtime are initialized. Domain schemas, ETL dataset
            bundles, RDKit WASM workers, and the Evidence Explorer will be wired in downstream
            milestones.
          </p>

          <dl className="mt-6 grid grid-cols-1 gap-4 border-t border-slate-200 pt-6 sm:grid-cols-3">
            <div className="rounded-lg border border-slate-200 bg-slate-50 p-4">
              <dt className="text-xs font-semibold uppercase tracking-wide text-slate-700">
                Assets Base URL
              </dt>
              <dd className="mt-1 font-mono text-sm font-medium text-slate-900 break-all">
                {runtimeConfig.assetsBaseUrl}
              </dd>
            </div>
            <div className="rounded-lg border border-slate-200 bg-slate-50 p-4">
              <dt className="text-xs font-semibold uppercase tracking-wide text-slate-700">
                Contracts State
              </dt>
              <dd className="mt-1 font-mono text-sm font-medium text-slate-900">
                {CONTRACTS_STATUS}
              </dd>
            </div>
            <div className="rounded-lg border border-slate-200 bg-slate-50 p-4">
              <dt className="text-xs font-semibold uppercase tracking-wide text-slate-700">
                Runtime Mode
              </dt>
              <dd className="mt-1 font-mono text-sm font-medium text-slate-900">
                {runtimeConfig.appEnv}
              </dd>
            </div>
          </dl>
        </section>
      </main>

      <footer className="border-t border-slate-300 bg-white">
        <div className="mx-auto flex w-full max-w-5xl flex-wrap items-center justify-between gap-2 px-4 py-4 text-xs text-slate-700 sm:px-6">
          <span>SARLens Open-Science SAR &amp; 3D Structural Workbench</span>
          <span>Foundation Scaffold (T01)</span>
        </div>
      </footer>
    </div>
  );
}
