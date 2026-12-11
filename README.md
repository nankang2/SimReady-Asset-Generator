# SimReady Asset Generator

A Blender 4.2+ extension for generating procedural, simulation-oriented articulated assets. The project aims to automate asset authoring, physics metadata generation, OpenUSD export, and validation in Isaac Sim.

**Development environment:** Blender 4.2.22 LTS. Target simulator: Isaac Sim 6.2.0.

## Pipeline

```mermaid
flowchart LR
    A[Parameters] --> B[Procedural Geometry]
    B --> C[Articulation Metadata]
    C --> D[Collision Proxies]
    D --> E[Mass Properties]
    E --> F[OpenUSD Export]
    F --> G[Isaac Sim Validation]
```

## Features and development status

| Stage | Status |
| --- | --- |
| Parametric cabinet generation | Implemented; Blender tested |
| Component hierarchy and joint origins | Implemented; Blender tested |
| Joint metadata and kinematic preview | Implemented; Blender tested |
| Compound box collision proxies | Implemented; Blender tested |
| Composite mass, COM and inertia tensor | Implemented; analytical and Blender tests passed |
| OpenUSD Physics export | Implemented; export and Isaac Sim opening tests passed |
| Isaac Sim integration | All 10 user acceptance checks passed |
| Automated validation | Accepted; 10 unit tests and 229 checks in each launch mode passed in user testing |
| Domain randomization and batch generation | 17 unit tests passed; Seed 42 batch completed (6/10 physics passes) |

### Procedural geometry

- Configurable width, depth, height, panel thickness and clearance.
- Zero to six drawers, optional hinged door, drawer zone ratio and handles, subject to layout validation.
- Independent body, door and drawer transform groups.
- Asset-scoped names and semantic component IDs.

### Articulation and collision

- Revolute door and prismatic drawer metadata: body references, local anchors, axes and signed limits.
- Independent driver-based opening previews.
- Separate wireframe box proxies for generated cuboids, with owner, source, shape and dimension metadata.
- Per-asset collision visibility controls.

### Mass properties (PR #5)

- Configurable panel and handle densities (defaults: 650 and 2700 kg/m³).
- Integrates axis-aligned visual cuboid unions per rigid link, excluding collision proxies.
- Partitions overlapping volumes into disjoint cells to avoid double-counting.
- Computes mass, mass-weighted center of mass and the full inertia tensor using the parallel axis theorem.
- Stores mass in kg, COM in link-local meters and a row-major 3×3 inertia tensor about COM in link-local axes (kg·m²).

### USD Physics export (PR #6)

- Exports a standalone ASCII USDA file for the selected cabinet.
- Authors rigid bodies, mass properties, box collision shapes, revolute/prismatic joints and a world-fixed base articulation.
- Converts the full inertia tensor to principal moments and a principal-axis quaternion.
- Exports the canonical closed pose in asset-local coordinates, independent of Blender preview and root placement.
- Uses generated cuboids rather than a general-purpose mesh/material exporter.

### PhysX contact tuning (PR #7)

Interactive testing revealed transient motion of an inactive drawer. Disabling collision removed the motion; restoring collision and setting contact offset to 0.5 mm and rest offset to zero also removed it in the default 3 mm clearance cabinet. This supports a contact-parameter cause but does not isolate either offset independently.

The generator stores `clearance_m` on each asset root. The exporter applies `PhysxCollisionAPI` to each collision proxy, with contact offset = generated clearance / 6 and rest offset = 0. Collision remains enabled. This is an empirical starting policy, not a universal contact formula. Older cabinets must be regenerated before export; current UI settings are not used for previously generated assets.

## Install and use

Build the extension ZIP from the desired branch. In Blender, open **Edit → Preferences → Get Extensions → menu → Install from Disk**, select the ZIP and enable the extension.

1. Open the 3D Viewport, press **N**, and select **SimReady**.
2. Configure cabinet dimensions, layout and density inputs.
3. Click **Generate Cabinet**.
4. Select a generated component to access kinematic preview, collision visibility and mass summaries.
5. Inspect link Custom Properties for the full physics metadata.
6. Click **Export USD Physics** and save a .usda file.

Regenerate assets after changing generation parameters. Older assets are not automatically migrated.

## Build locally

With Blender on your PATH, from the repository root:

```powershell
blender --command extension build --source-dir simready --output-dir dist
```

## Repository structure

```text
simready/
  __init__.py            Extension registration
  blender_manifest.toml Extension metadata
  properties.py         Generation parameters
  panels.py             Sidebar UI
  operators.py          User actions
  layout.py             Layout calculation and validation
  cabinet.py            Procedural geometry and hierarchy
  naming.py             Asset and component identifiers
  joints.py             Joint metadata and preview drivers
  collision.py          Collision proxies
  mass.py               Composite mass properties
  usd_export.py         Standalone USDA physics authoring
simulation/
  cabinet_sim.py        Shared drive setup and motion test
  run_cabinet.py        Standalone launcher
  interactive_test.py   In-session asynchronous launcher
  validation.py         Joint trajectory checks
  runtime_validation.py Runtime tensor and static collision checks
tests/
  test_mass.py          Analytical mass regression tests
  test_validation.py    Positive and negative trajectory tests
```

## Testing

Run the pure-Python mass tests from the repository root:

```bash
python -m unittest discover -s tests
```

Tests cover a single cuboid, overlapping volumes, mixed densities and off-diagonal inertia terms. All four analytical tests and the Blender integration checklist passed in user testing.

## Current limitations

- Kinematic previews and collision proxies are authoring representations, not actual physics constraints or collision simulation.
- Mass calculations assume generated, unedited, axis-aligned cuboids and one Blender unit per meter.
- Mixed-density overlaps use the higher density as a deterministic modeling assumption.
- Material densities are estimates, not measured properties. Mass metadata does not automatically update after manual geometry edits or scaling.
- Joint motion and contact behavior passed manual smoke tests; automated sampled trajectory checks passed; real-world physical accuracy remains unverified.
- USDA export and opening in Isaac Sim passed user testing; full dynamics validation remains pending. No joint drives, materials or general mesh export.

## Isaac Sim integration (PR #7)

Both modes share drive setup, articulation discovery, motion sampling and JSON reporting.

### Interactive mode (manual inspection)

Open Isaac Sim normally, open the exported USDA, and stop the timeline. In Script Editor run:

```python
import sys
sys.path.insert(0, r"D:\SimReadyGenerator\SimReady-Asset-Generator\simulation")
import interactive_test
interactive_test.start("/Cabinet", r"D:\SimReadyGenerator\SimReady-Asset-Generator\cabinet_interactive_report.json")
```

Change the root path if the cabinet was imported under a different prim. The test uses the current stage, does not change UI preferences or camera settings, and yields to Kit asynchronously. It adds test drives and a physics scene if missing to the session layer; these opinions remain until the stage is reopened or the session layer is cleared. Do not save or flatten test opinions into the asset. To interrupt, run `interactive_test.cancel()`. Other dynamic objects in the stage may also simulate. Use a dedicated test stage.

### Standalone mode (batch testing)

Run from the repository root using Isaac Sim 6.2.0's Python launcher:

```powershell
& 'D:\IsaacSim\python.bat' simulation/run_cabinet.py 'D:\Assets\Cabinet_000.usda' --headless --report cabinet_report.json
```

Omit `--headless` to keep the simulator window open. The script creates a separate stage, references the exported asset, adds temporary position drives, discovers the articulation, exercises each joint and records target and actual positions. Angular runtime values are radians; linear values are meters. The original PR #7 smoke test recorded authored masses; PR #8 extends it with runtime tensor and static collision checks as described below. The initial standalone smoke test passed user testing (four links, three DOFs, midpoint errors below 0.15%). The refactored interactive smoke test passed, but transient inactive-drawer motion required contact tuning. All 10 contact-fix acceptance checks passed in user testing. Both modes produced identical sampled target-joint positions for Cabinet_004.usda (door error 0.1075 degrees; drawer errors 0.1731 mm). This does not establish trajectory-level accuracy.

### Contact fix acceptance checklist

- Regenerate and export the default 3 mm cabinet; verify 0.0005 m contact offset and zero rest offset on every collider, with collision enabled.
- Generate 1 mm and 6 mm clearance cabinets; verify contact offsets of approximately 0.000166667 m and 0.001 m.
- Change UI clearance without regenerating; export must retain the original asset clearance.
- Open a fresh exported stage without session overrides; run interactive motion test and inspect inactive drawers, base stability and visible interference.
- Verify interactive report and automatic stop; run standalone headless on the same asset and compare sampled positions.
- Repeat motion tests for alternate clearances; document failures rather than assuming the heuristic works universally.

## Automated validation (PR #8)

Both launchers now attempt post-physics-step sampling, with four simulated seconds per opening/closing phase. Reports include step durations, joint trajectories, runtime tensor mass/COM/inertia comparisons, base drift, collision configuration and closed-pose cross-link AABB overlap checks. User acceptance: Cabinet_004.usda passed 229/229 checks in both Interactive and Standalone Headless modes on Isaac Sim 6.2.0; all 10 pure Python tests passed.

Provisional tolerances: target/close 0.5 degrees or 1 mm; inactive joint 0.2 degrees or 0.5 mm; limit violation 0.1 degrees or 0.1 mm; base drift 0.1 mm/0.1 degrees; runtime mass and inertia relative error 0.1%, COM 0.1 mm. Closed-pose overlap tolerance 0.1 mm. These are engineering choices, not measured physical accuracy.

Collision checks are conservative static bounds checks for generated cuboids, not swept collision or contact-force validation. Adjacent-link collision filtering remains as exported. Runtime tensor comparisons passed on the tested cabinet. Repeated settled samples do not establish independent tensor refresh at every physics step. Dynamic collision, overshoot and settling-time checks remain future work. Base drift is relative to the first runtime sample. Run the pure Python unit tests with `python -m unittest discover -s tests`.

## Batch generation and validation (PR #9)

From the repository root in PowerShell, with Blender on PATH (or substitute its full executable path):

```powershell
blender --background --factory-startup --python-exit-code 1 --python scripts/generate_batch.py -- --output datasets/seed42 --count 10 --seed 42
python scripts/validate_batch.py datasets/seed42 --isaac-python 'D:\IsaacSim\python.bat'
```

Use a new output directory for each run. The sampler uses a local seeded RNG and rejects invalid layouts; it does not guarantee a balanced distribution. Ranges are defined in simready/randomization.py. Generation removes newly created objects, collections and meshes after each asset, including partial failures. The validator starts one isolated simulator process per exported asset, with a 600-second default timeout. This prioritizes isolation over throughput.

The manifest records all sampled configurations and export outcomes. validation/summary.json records passed, failed, export_error and runtime_error statuses, pass rate over all requested assets, failed checks and report/log names. Assets and logs are retained, not deleted. A completed batch may contain failures; inspect the summary. New directories prevent stale report reuse. Process isolation does not guarantee cleanup of every external process in all crash scenarios.

Run `python -m unittest discover -s tests -v` for the 17 expected tests. Seed 42 end-to-end execution completed: 10/10 exports, 6/10 validation passes, 4 validation failures, zero reported runtime/export errors. All 17 unit tests passed in user testing. SHA256 baseline recording command completed without reported errors; hash contents and memory-cleanup performance have not been independently verified. Existing PR #8 validation limitations still apply; this is asset parameter randomization, not sensor or environment randomization.

### Seed 42 baseline (10 assets)

All four failures were single-drawer, no-door layouts. The only reported failed check was target_position_error (1 mm tolerance).

| Asset | Drawer mass (kg) | Final error (mm) | Peak overshoot (mm) |
| --- | ---: | ---: | ---: |
| 0001 | 22.53 | 2.051 | 33.76 |
| 0005 | 36.57 | 4.963 | 73.14 |
| 0006 | 17.53 | 1.376 | 35.91 |
| 0008 | 25.28 | 1.928 | 54.44 |

The opening trajectories oscillate and then repeat an identical position outside tolerance. Fixed force-drive gains and premature sleep are hypotheses; tensor refresh and actual sleep state have not been independently verified. Preserve the original local datasets/seed42 assets, manifest, reports and logs. No tolerance or asset changes are part of this baseline. The 60% pass rate describes this sample only, not general asset quality.

### Planned PR #10 — Adaptive Physics Configuration & Dynamics Diagnostics

- Preserve baseline defaults and add opt-in experiment configurations.
- Compare baseline, sleep-only change, and mass-aware linear drive independently; record actual gains, force limits, sleep settings and runtime state where available.
- Measure peak overshoot, final error and sustained settling time from sampled trajectories; flag repeated samples without assuming sleep.
- Keep original USD files, four-second phases and existing tolerances unchanged; write reports to separate output paths.
- Regress all ten assets, add analytical unit tests, and compare errors and pass rates. Do not claim physical calibration or guaranteed improvement.

## PR #10 experiment execution

Use the original dataset, not a regenerated one. From PowerShell:

```powershell
python -m unittest discover -s tests -v
foreach ($mode in @("baseline","sleep-off","adaptive")) {
    python scripts/validate_batch.py datasets/seed42 --isaac-python "D:\IsaacSim\python.bat" --mode $mode --output "datasets/seed42/experiments/$mode"
}
python scripts/compare_experiments.py datasets/seed42/experiments/baseline/summary.json datasets/seed42/experiments/sleep-off/summary.json datasets/seed42/experiments/adaptive/summary.json --output datasets/seed42/experiments/comparison.json
```

Expected 23 unit tests. Baseline retains original gains; sleep-off authors zero articulation sleep threshold (runtime effectiveness must be verified); adaptive changes linear gains only, using authored moving-link mass, omega=8 rad/s and damping ratio=1. Max force remains 100 N and angular drives remain unchanged. These are provisional experimental settings, not calibrated actuator properties. Reports record authored drive settings, sleep threshold and opening/closing diagnostics. Identical sample tails are not direct sleep-state measurements. Settling time means the first sampled time after the last out-of-band sample through the end of the finite observation window; null means not settled. Existing acceptance checks and four-second phases remain unchanged. No asset files are rewritten. Isaac Sim 6.2.0 batch execution completed successfully in user testing.

## Version history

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

## Roadmap

1. Mass-property regression and Blender integration testing (completed).
2. OpenUSD physics export testing (completed).
3. Import assets into Isaac Sim 6.2.0 and validate motion, collision and dynamics.
4. Automate analytical comparisons and validation reports.
5. Add parameter randomization, batch generation and portfolio demonstrations.
