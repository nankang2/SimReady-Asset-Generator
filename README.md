# SimReady Asset Generator

**Automated Simulation-Ready Asset Pipeline**

A Blender Python extension and Isaac Sim validation pipeline for procedural articulated cabinets. It generates geometry, collision proxies, joint metadata and analytical mass properties, exports OpenUSD physics assets, and tests them in simulation.

Tested with Blender 4.2.22 LTS and Isaac Sim 6.2.0.

## Results

| Controlled Seed 42 experiment | Passed |
| --- | ---: |
| Baseline | 6/10 (60%) |
| Zero sleep threshold | 10/10 (100%) |
| Mass-aware linear PD | 10/10 (100%) |

All 30 simulation runs completed; 23/23 unit tests passed. The original USD hashes matched and validation tolerances remained unchanged. These results describe ten generated cabinets, not general real-world accuracy.

## Architecture

```mermaid
flowchart TD
    A[UI parameters or seeded sampler] --> B[Layout validation and procedural geometry]
    B --> C[Link hierarchy and joint metadata]
    C --> D[Visual cuboids]
    C --> E[Collision proxies]
    D --> F[Composite mass COM and inertia]
    D --> G[OpenUSD physics export]
    E --> G
    F --> G
    C --> G
    G --> H[Isaac Sim interactive or headless]
    I[Test drive and sleep configuration] --> H
    H --> J[Runtime checks and sampled motion diagnostics]
    J --> K[JSON reports and pass/fail dataset summary]
```

## Key engineering decisions

- Separate visual and collision geometry; use compound box proxies for generated cuboids.
- Integrate overlapping cuboid volumes per link, compute COM and full inertia tensor, and export principal moments and axes.
- Author fixed-base articulation, revolute door and prismatic drawer joints in USDA.
- Use isolated headless simulator processes for batch validation; retain failed assets and logs.
- Diagnose motion with final error, overshoot, settling time and repeated samples. Compare sleep threshold and mass-aware drive changes independently.

## Quick start

Build from the repository root with Blender on PATH:

```powershell
blender --command extension build --source-dir simready --output-dir dist
```

Install the ZIP through Blender Preferences > Get Extensions > Install from Disk. Open the SimReady sidebar (N), configure dimensions and densities, generate a cabinet, inspect preview and collision proxies, then export USD Physics.

Run unit tests:

```powershell
python -m unittest discover -s tests -v
```

Generate and validate a fresh dataset (substitute local executable paths):

```powershell
blender --background --factory-startup --python-exit-code 1 --python scripts/generate_batch.py -- --output datasets/demo --count 10 --seed 42
python scripts/validate_batch.py datasets/demo --isaac-python 'D:\IsaacSim\python.bat'
```

Use new output directories. For controlled experiments on the original dataset, see the [technical reference](docs/technical-reference.md).

## Demonstration

Generate a silent 90-second portfolio montage from the existing Seed 42 results and a freshly generated demo cabinet. After installing Pillow, FFmpeg and the local Blender/Isaac Sim dependencies:

```powershell
python scripts/generate_demo.py
```

The script captures Blender-generated studio-lit product renders without ground shadows and kinematic motion, attempts real Isaac Sim viewport capture using the existing adaptive test, builds charts from the original comparison report and assembles MP4 + SRT. Original assets and results are read-only; output goes under `output/`.

[Automated demo setup, options and test status](docs/automated-demo.md) · [Manual recording plan](docs/demo-plan.md). Windows Isaac Sim capture and final media acceptance are pending.

## Scope and limitations

Generated cuboids only; no general mesh/material exporter. Estimated densities and overlap policy are modeling assumptions. Static collision checks do not establish swept collision safety. Direct sleep-state measurement, broader seed coverage, memory profiling and real-world calibration remain pending. Adaptive linear gains are opt-in experimental settings; baseline remains the default. No sensor or environment randomization.

[Technical reference, commands and detailed validation history](docs/technical-reference.md)

## Version history

### v0.0.12 — Portfolio & Pipeline Demonstration (in development)
- Architecture, concise project README and demo recording plan.
- Automated Demo Generator: Blender Cycles studio renders and Workbench collision views, Isaac Sim viewport capture worker, experiment cards, English SRT (separate by default) and FFmpeg assembly.
- 30/30 pure-Python tests pass; Windows/Isaac Sim capture and final media review pending.

### v0.0.11 — Adaptive Physics Configuration & Dynamics Diagnostics
- Opt-in baseline, zero-sleep-threshold and mass-aware linear drive experiments.
- Overshoot, final error, sampled settling time and identical-tail diagnostics.
- Separate batch outputs and comparison report; six new unit tests.
- Functional acceptance: 23/23 unit tests passed; original USD SHA256 comparison reported no differences; all 30 simulations completed. Baseline 6/10, sleep-off 10/10, adaptive 10/10. Direct runtime sleep-state instrumentation, broader seed coverage and real-world calibration remain future work. Adaptive gains are experimental; no universal accuracy or performance guarantee. Default baseline behavior remains unchanged.


### v0.0.10 — Domain Randomization & Batch Generation
- Seeded layout-constrained sampling, batch USDA export and manifest.
- Per-asset Blender cleanup, isolated headless validation and dataset summary.
- Randomization and report classification unit tests; Seed 42 batch execution and all 17 unit tests passed functional acceptance; physics failures retained for PR #10.


### v0.0.9 — Automated Validation
- Joint trajectory checks and negative-case unit tests.
- Post-step sampling, runtime mass properties, base drift and static collision checks.
- PR #8; user acceptance passed in both modes.


### v0.0.8 — Isaac Sim Integration
- Shared Isaac Sim 6.2 articulation smoke test with standalone and interactive entry points.
- Temporary position drives, joint-state sampling and JSON report.
- Clearance-dependent PhysX contact offsets; collision remains enabled.
- PR #7; all 10 regression checks passed.

### v0.0.7 — USD Physics Export
- Standalone USDA export with physics schemas and fixed-base articulation.
- Principal inertia decomposition and closed-pose export.
- PR #6; all 10 acceptance checks passed.

### v0.0.6 — Mass Properties
- Configurable material densities.
- Composite mass, local center of mass and full inertia tensor.
- Overlap-aware volume integration and analytical regression tests.
- PR #5; all 10 acceptance checks passed.

### v0.0.5 — Collision Geometry
- Independent compound box collision proxies and per-asset visibility controls.
- PR #4; Blender tested.

### v0.0.4 — Joint Metadata & Kinematic Preview
- Joint anchors, axes, limits and independent opening previews.
- Asset-scoped naming and semantic component IDs.
- PR #3; Blender tested.

### v0.0.3 — Articulation Origins
- Independent body, drawer and door transform groups with appropriate origins.
- PR #2; Blender tested.

### v0.0.2 — Modular Code Architecture
- Separated UI, settings, operators, layout and geometry generation.
- PR #1; regression tested.

### v0.0.1 (starter)
- Initial Blender extension and configurable cabinet geometry.

Version numbers above track development milestones; packaged extension releases and manifest versions are managed separately.

