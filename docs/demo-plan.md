# Portfolio demo recording plan

Target: 90 seconds, 1920×1080, 30 fps, English captions, optional narration. Record separate clips, not one continuous take. Use Blender 4.2.22 LTS and Isaac Sim 6.2.0. Keep the original Seed 42 dataset and reports untouched.

| Time | Shot | On-screen caption |
| --- | --- | --- |
| 00–06 | Title over a cabinet opening in Isaac Sim | Automated Simulation-Ready Asset Pipeline |
| 06–18 | Blender sidebar: generate two different layouts | Parametric articulated asset generation |
| 18–29 | Select door/drawer roots, preview movement, toggle collision proxies | Joint hierarchy and compound collision geometry |
| 29–39 | Show link mass summary and custom properties | Analytical mass, center of mass and inertia |
| 39–49 | Export a new demo USDA, then show Isaac Sim stage and joint hierarchy | OpenUSD Physics export |
| 49–61 | Run interactive motion test; show one joint moving at a time | Automated articulation and runtime validation |
| 61–70 | Show existing Seed 42 manifest, assets and batch summary | Seeded batch generation and headless validation |
| 70–84 | Show actual comparison report and a 60% / 100% / 100% chart | Controlled experiment: unchanged assets and tolerances |
| 84–90 | Architecture overview and project title | Blender Python • OpenUSD • Isaac Sim |

The [automated demo generator](automated-demo.md) produces a separate edited cut using rendered geometry, live Isaac viewport frames, and report-derived slides. This storyboard remains available for manual recording of the actual Blender and Isaac UI.

## Capture checklist

- Use OBS or another screen recorder. Capture the application window, hide notifications and personal paths where possible. Use consistent viewport framing and readable UI scale.
- Record a default cabinet and a contrasting layout in a separate demo scene. Do not overwrite the original dataset.
- Capture collision proxies separately from the visual view. Show the link-level mass properties, not just total mass.
- Export to a new demo file. Open it in a dedicated Isaac Sim stage. Stop the timeline before running the existing interactive launcher; use a fresh report path. Do not save session overrides into the USD.
- Show the existing experiment outputs rather than rerunning 30 simulations. Label edited or sped-up footage; do not imply a live batch completed in seconds.
- Optional controlled motion comparison: record cabinet_0005 with the standalone launcher in baseline and adaptive modes, using separate new report paths and identical framing. Do not present illustrative curves as recorded data.
- Use existing report values for the result chart. State sample size (10 assets), 1 mm linear target tolerance, and unchanged USD hashes. Do not claim direct sleep-state measurement or real-world calibration.

## Suggested narration

I built a pipeline that generates articulated cabinets in Blender and prepares them for physics simulation. Each asset has separate visual and collision geometry, joint metadata, and analytically calculated mass properties. The pipeline exports OpenUSD physics assets and runs automated validation in Isaac Sim. Batch generation uses a reproducible random seed, and failed assets are retained for diagnosis. In a controlled experiment on ten assets, both the zero-sleep-threshold configuration and mass-aware PD drives improved the validation pass rate from sixty to one hundred percent, without changing the assets or validation tolerances.

## Deliverables

- Final 90-second MP4 and optional shorter cut.
- Four screenshots: generator UI, collision proxies, Isaac Sim articulation, experiment results.
- README media links after files are available.
- Verify captions and results, and review limitations before final PR acceptance.
