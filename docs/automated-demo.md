# Automated Demo Generator

Generate the portfolio montage from a **read-only existing dataset** and a fresh demo cabinet. No Blender UI macros, desktop recorder, or manual editing needed for the automated cut. It intentionally does not recreate the original interactive UI walkthrough; see [manual recording plan](demo-plan.md) for optional UI footage.

## Windows setup (one time)

- Blender **4.2.22 LTS** installed at `D:\Blender\blender.exe`.
- Isaac Sim **6.2.0**, GPU/driver configured, with standalone Python launcher at `D:\IsaacSim\python.bat`. Close other Isaac instances. The capture opens its own **windowed** SimulationApp; it does not modify your normal opened stage or control desktop windows. A working viewport/GPU is required.
- System Python 3.10+ on PATH (not Isaac's Python), Pillow installed: `python -m pip install Pillow`.
- FFmpeg on PATH (or supply `--ffmpeg "D:\path\ffmpeg.exe"`). It must provide `libx264`. Captions are separate by default; only optional `--burn-subtitles` requires the `subtitles` filter (libass). Use `ffmpeg -version` to check the installation. Arial and Consolas (Windows) or Liberation Sans and DejaVu Sans Mono (Linux) fonts must be available.
- Keep the existing `datasets/seed42/manifest.json`, ten `cabinet_*.usda`, `experiments/comparison.json` and, if available, `baseline_hashes.csv` in place. No need to rerun the 30 simulations. Do not download or commit dataset copies to the repository.

## Run

From the repository root in PowerShell:

```powershell
python scripts/generate_demo.py
```

The defaults point to Nan's known executable paths and the existing Seed 42 dataset. For another setup:

```powershell
python scripts/generate_demo.py --blender "D:\Blender\blender.exe" --isaac-python "D:\IsaacSim\python.bat" --dataset datasets/seed42 --output output/demo_final
```

Use a fresh output path each time; default is `output/demo_YYYYMMDD_HHMMSS`. All output is ignored by Git. A run may take several minutes or longer, depending on CPU rendering, GPU/Isaac startup and FFmpeg. The new Cycles renders generally take longer than the previous Workbench renders; use `--preview` for a quicker first check. No files in the dataset are written. Before/after SHA256 snapshots cover USD, JSON and CSV files; if the original PowerShell hash CSV is present, the script also verifies the current USDA hashes against that CSV before rendering (case-insensitive hex; basename from the old Windows path). The separate comparison JSON is hashed too. The optional CSV check is not a substitute for the original controlled experiment's provenance.

For a faster 640x360 test:

```powershell
python scripts/generate_demo.py --preview
```

If Isaac is unavailable, generate a clearly labeled partial video (not accepted as the complete demo):

```powershell
python scripts/generate_demo.py --skip-isaac --preview
```

## Restyle an existing successful capture

To avoid repeating Isaac simulation, point to the previous completed demo folder:

```powershell
python scripts/generate_demo.py --reuse-isaac "output/demo_YYYYMMDD_HHMMSS"
```

A new Blender render and new video are created; the original demo folder is read-only. The existing genuine Isaac capture, adaptive report and frame count are verified, including an exact SHA256 match between the old and newly exported demo USDA. If the asset or prior capture differs, run the normal command instead. Reuse is not a new runtime validation.

## Outputs

| File | Contents |
| --- | --- |
| `demo.mp4` | Silent 90-second H.264 montage, 1920x1080, 30 fps (640x360 with preview) |
| `captions_en.srt` | Optional editable English subtitles, not burned in or auto-selected by matching video name |
| `demo_manifest.json` | Completion status, observed runtime pass/fail, original-hash check, before/after integrity result, derived experiment metrics |
| `blender/` | Rendered geometry, actual joint-property animation, collision wire display, seeded layouts, new demo USDA and link mass properties |
| `isaac/` | Actual drive-driven viewport PNG frames, new validation report, capture metadata |
| `card_*.png`, `kinematic_*.png`, `segment_*.mp4` | Edit-ready cards/frames and normalized video segments |
| `*.log` | Blender, Isaac and FFmpeg diagnostics |

The Blender worker uses the actual procedural generator and exporter, creates a separate default cabinet with two drawers and a door, animates the existing kinematic preview properties sequentially, and renders up to ten seeded parameter layouts. The collision wire view modifies only the transient render scene, after USD export. The visual renders use a Cycles three-point studio rig, matte gray materials, fine render-only bevel modifiers and transparent backgrounds, composited on a light-gray canvas. No ground plane or floor shadow is created; self-shadowing and specular edge highlights are preserved. Collision proxy wire views retain Workbench for legibility. All studio changes occur in the transient scene after USD export. CPU Cycles is used for portability, with OpenImageDenoise when the Blender build supports it; motion and batch thumbnails use reduced sample counts and image sizes. The output is Blender-generated render footage rather than a screen recording of the addon sidebar, and **the kinematic preview is not physics**.

The Isaac worker references only the fresh demo USD into a new stage. It calls the existing `prepare` and `exercise` routines with opt-in adaptive drives, captures the live viewport using Kit's asynchronous viewport capture, and produces its own report. It does not save session opinions or modify the source file. The viewport frames are sampled at render updates, then rescaled to fit the 12-second shot: playback is edited, not real-time physics timing. It runs one demo cabinet, not the original batch. A failed validation produces a FAIL status in the fixed upper-left header, a separate report and nonzero exit code 2; no acceptance thresholds are changed. Blank/frozen-looking captures fail the video assembly rather than silently substituting mock simulation footage. This heuristic cannot verify scene framing; visually review.

The chart uses the original `comparison.json` and manifest, checks matching asset names, modes, counts, and rates, and computes drawer-only maximum overshoot and final error from meter-valued opening diagnostics. The original Seed 42 results are 6/10 baseline, 10/10 sleep-off and 10/10 adaptive over ten assets; 32 drawer opening trials per mode. The chart does not imply real-world calibration or direct sleep-state observation. No metrics are inferred from animation frames.

## Visual style

Light gray background, Arial regular headings, muted gray labels, monospace USD excerpt and zero bottom captions by default. The runtime header is rendered separately above the actual captured frames, preserving framing and stating the actual PASS/FAIL status and sampled playback timing. Use `captions_en.srt` when an accessibility track is needed; `--burn-subtitles` is opt-in only.

## Validation status / acceptance

- [x] 23 pre-existing unit tests and 7 new demo-contract tests (30 total) pass in the development environment.
- [x] Actual supplied Seed 42 manifest/comparison JSON parsed: 60%, 100%, 100%; maximum drawer opening errors and overshoot match PR #10.
- [x] Blender background generation, Workbench stills, sequential kinematic frame sequence and wire proxy renders exercised under Linux Blender 4.3.2; visually inspected.
- [x] Delivered-manifest parameters reproduced all ten layouts in a temporary dataset; existing comparison parsed without rerunning simulations. A partial 640x360 MP4 with burned captions was generated and verified with ffprobe (90 seconds, 30 fps, H.264); temporary dataset hashes unchanged. No original USD files were available in this environment.
- [x] Restyled 640x360, 90-second H.264 partial montage verified at 30 fps, no burned subtitles; actual-supplied comparison metrics unchanged. FFmpeg runtime header/uncropped viewport layout tested with non-physics image fixtures, not Isaac footage. Reuse provenance checks unit-tested.
- [x] Shadow-free Cycles studio renders (closed/open poses, 22 kinematic frames, ten seeded thumbnails) and render-only collision view visually inspected in Linux Blender 4.3.2. Verified a 90-second 640x360 H.264 partial MP4 at 30 fps; no burned subtitles, temporary dataset hashes unchanged, demo USDA SHA256 identical to the pre-studio export.
- [ ] Windows Blender 4.2.22 LTS studio-rendered capture and 1080p export.
- [ ] Isaac Sim 6.2.0 windowed capture on Windows, including viewport API compatibility, camera framing, GPU driver behavior and the new demo cabinet validation.
- [ ] Review complete MP4 at 1080p, captions, runtime shot and GitHub media links.

The automated cut is silent (no narration/music). The capture scripts are isolated from the extension, validator and simulation modules; no source tolerance/default drive changes. Linux development smoke tests are not Windows/Isaac acceptance. If something fails, inspect the corresponding log and `demo_manifest.json`; use a new output directory for another attempt. A failed or explicitly skipped Isaac phase must not be represented as a complete simulation demo.

Kit viewport capture reference: https://docs.omniverse.nvidia.com/kit/docs/omni.kit.viewport.utility/latest/USAGE_PYTHON.html (API compatibility with the installed Isaac 6.2 build still needs local verification).
