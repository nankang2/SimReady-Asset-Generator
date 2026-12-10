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
| Composite mass, COM and inertia tensor | Implemented in PR #5; testing pending |
| OpenUSD Physics export | Planned |
| Isaac Sim integration and automated validation | Planned |
| Domain randomization and batch generation | Planned |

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

## Install and use

Build the extension ZIP from the desired branch. In Blender, open **Edit → Preferences → Get Extensions → menu → Install from Disk**, select the ZIP and enable the extension.

1. Open the 3D Viewport, press **N**, and select **SimReady**.
2. Configure cabinet dimensions, layout and density inputs.
3. Click **Generate Cabinet**.
4. Select a generated component to access kinematic preview, collision visibility and mass summaries.
5. Inspect link Custom Properties for the full physics metadata.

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
tests/
  test_mass.py          Analytical mass regression tests
```

## Testing

Run the pure-Python mass tests from the repository root:

```bash
python -m unittest discover -s tests
```

Tests cover a single cuboid, overlapping volumes, mixed densities and off-diagonal inertia terms. Execution and Blender integration testing for PR #5 are pending.

## Current limitations

- Kinematic previews and collision proxies are authoring representations, not actual physics constraints or collision simulation.
- Mass calculations assume generated, unedited, axis-aligned cuboids and one Blender unit per meter.
- Mixed-density overlaps use the higher density as a deterministic modeling assumption.
- Material densities are estimates, not measured properties. Mass metadata does not automatically update after manual geometry edits or scaling.
- Joint travel, contact behavior and physical accuracy have not been validated in Isaac Sim.
- OpenUSD physics schema authoring and export are not yet implemented.

## Roadmap

1. Complete mass-property regression and Blender integration testing.
2. Author OpenUSD rigid bodies, colliders, articulation joints and mass properties.
3. Import assets into Isaac Sim 6.2.0 and validate motion, collision and dynamics.
4. Automate analytical comparisons and validation reports.
5. Add parameter randomization, batch generation and portfolio demonstrations.
