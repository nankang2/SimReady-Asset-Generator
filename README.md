# SimReady Asset Generator

A Blender 4.2+ extension for procedural simulation-oriented assets. Designed as the first step towards an automated Blender → OpenUSD → Isaac Sim asset-validation pipeline.

## v0.0.1 (starter)
- Sidebar in 3D Viewport → `N` → **SimReady**
- Configurable cabinet width, depth, height, wall thickness, and clearance
- Configurable number of drawers (0–6), optional door, drawer zone ratio, and handles
- One Blender object hierarchy per articulated component, prepared for future physics authoring

**Current limitations:** Geometry only. No collision proxies, mass/inertia, physics joints, USD physics schema, or Isaac Sim validation yet. Drawer/door objects will not animate physically until those are implemented. Generated cabinets use a separate Collection each time. Geometry has not been verified inside Blender 4.2.22 yet.

## Install (Blender 4.2.22 LTS)
Download `simready_asset_generator-0.0.1.zip`. In Blender open **Edit → Preferences → Get Extensions → menu (top-right) → Install from Disk**, choose the ZIP and enable the extension. Navigate to the 3D Viewport, press `N`, then select **SimReady**.

## Build locally
With Blender on your PATH, from repository root:

```powershell
blender --command extension build --source-dir simready --output-dir dist
```

The `simready/` directory contains the extension manifest and add-on module. It can be developed independently of Isaac Sim.

## Roadmap
1. Physically valid cabinet topology and configurable multi-drawer layouts
2. Collision mesh generation and mass properties
3. OpenUSD articulation authoring and export
4. Isaac Sim 6.2.0 validation and reports
5. Asset randomization and batch generation
