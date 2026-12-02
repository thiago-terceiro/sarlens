# SARLens

**Open-Science Structure–Activity Relationship (SAR), Multi-Parameter Optimization (MPO), and 3D Binding-Pocket Diff Workbench**

> **Status: In Active Development**  
> Scientific data contracts, cheminformatics pipelines, and the interactive workbench are currently under active design and implementation.

---

## Overview

**SARLens** implements the medicinal chemistry decision loop downstream of molecular design: formulating multi-parameter **Design Specifications**, navigating **2D Pareto frontiers** across thousands of experimentally assayed compounds, auditing **Matched Molecular Pairs (MMPs)** and **SALI activity cliffs**, and comparing **pre-aligned experimental 3D binding poses** side-by-side inside a single-WebGL2-context browser viewport.

Rather than fabricating black-box potency predictions or unbound conformers, SARLens focuses on high-density interactive triage grounded in experimental provenance, censoring awareness, and structural evidence.

---

## Core Capabilities

* **Multi-Parameter Optimization (MPO) & Pareto Triage**
  * Piecewise trapezoidal arithmetic and geometric desirability scoring across continuous physicochemical and potency endpoints (`pIC50`/`pKD`, `cLogP`, `MW`, `TPSA`, `HBD`).
  * Real-time $O(N \log N)$ 2D Pareto frontier extraction and linked brushing across Canvas 2D scatter plots, UMAP activity-cliff maps, and a virtualized SAR table.
* **Activity Cliffs & Matched Molecular Pairs (`mmpdb`)**
  * Protocol-isolated, mechanism-matched Structure-Activity Landscape Index (SALI) cliff analysis distinguishing defined chiral cliffs, provenance-verified unknown-absolute-stereo cliffs, R-group cliffs, and scaffold cliffs.
  * Cohort and on-demand `mmpdb` transformation rules with empirical delta distributions, Benjamini–Hochberg FDR adjustments, and explicit insufficient-sample labeling (`n < 5`).
* **Client-Side Cheminformatics (RDKit WebAssembly Worker Pool)**
  * Isolated Web Worker pool (`1` Search Worker + `2` Render Workers) keeping C++ WASM memory off the browser main thread with RAII handle lifecycle hygiene.
  * Scaffold-aligned 2D molecular SVGs, two-color MMP substituent diff highlights, sub-15 ms SMARTS substructure search, and topological vs. chirality-aware 2048-bit Morgan Tanimoto similarity.
* **3D Binding-Pocket Diff Viewer (Custom Mol\* Viewport)**
  * Single-WebGL2-context headless Mol\* `PluginContext` with persistent aligned reference receptor loading and sub-120 ms dual-ligand overlays without camera resets.
  * Pocket representation toggles (`[A][L][P][C][S]` + on-demand holo complexes) and tiered contact inspection separating validated crystallographic covalent bonds from geometric proximity heuristics.
* **Shareable Analysis Snapshots**
  * Browser-native compressed URL snapshots (`CompressionStream`) restoring active assay protocols, design specifications, selections, and 3D camera state.

---

## Scientific & Epistemic Hygiene

* **Raw vs. Derived Separation:** Unmodified lab measurements (original units, qualifiers, and threshold assays such as nephelometry solubility) are stored separately from derived logarithmic activities (`pIC50` / `pKD`), with strict censoring polarity inversion and zero silent imputation of inactive readouts.
* **Chemical Identity & Stereochemical Provenance:** Distinct compound registrations, enhanced stereochemistry (`defined_single_isomer`, `known_relative_stereo`, `unknown_absolute_stereo`, `unresolved_mixture_racemate`, `achiral`), and sample-level chiral-separation provenance are tracked explicitly without collapsing or fabricating stereocenters.
* **Crystallographic vs. Geometric Evidence:** Confirmed covalent linkages derived from deposited bond records are strictly distinguished from distance-only geometric contacts, alongside explicit UI disclosure that experimental X-ray structures generally lack refined hydrogen positions and protonation states.

---

## Planned Architecture & Open-Source Stack

* **Frontend:** TypeScript, React, Tailwind CSS, Canvas 2D + `d3-quadtree`, virtualized tables, RDKit WebAssembly workers, and a custom Mol\* WebGL2 viewport.
* **Cheminformatics & ETL:** Python, RDKit, `mmpdb`, Biotite (BinaryCIF `.bcif.gz` packing), Pydantic v2 + Zod schema parity, and immutable versioned scientific asset bundles.
* **Backend & Persistence Layer:** FastAPI, Strawberry GraphQL with request-scoped DataLoaders, PostgreSQL with composite relational integrity constraints, and bounded Server-Sent Events (SSE) `mmpdb transform` ideation jobs.

---

## Open-Science Datasets & Licensing

SARLens is built around open-license experimental medicinal chemistry and structural biology datasets, beginning with publicly released SARS-CoV-2 main protease (`Mpro`) SAR campaigns and aligned X-ray crystal structures (`CC0-1.0` / `CC-BY-4.0`), with an extensible schema designed for multi-target protease benchmarks.

---

## Development Roadmap

1. **Phase 0–1 — Contracts & Feasibility Spikes:** Locked scientific data contract, edge-case cohort audit, RDKit WASM memory plateau spike, Mol\* single-WebGL-context lifecycle spike, and `mmpdb` runtime validation.
2. **Release 1 — Local-First SAR & 3D Workbench:** Full offline/static-asset web workbench deployed on immutable versioned scientific asset bundles with zero backend dependency.
3. **Release 2 — Full-Stack API & Performance Profiling:** Containerized GraphQL + PostgreSQL + bounded SSE `mmpdb` transformation service, atomic rate limiting, and quantitative Cold/Warm hardware profiling.
4. **Release 3 — Multi-Target Extension & Portability:** Additional open-science protease target ingestion with automated count reconciliation and validated container portability manifests.
