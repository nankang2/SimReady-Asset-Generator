"""One-command automated portfolio demo, orchestrated by system Python."""
import argparse
import csv
import hashlib
import json
import os
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path, PureWindowsPath

from demo.presentation import DURATIONS, FRAME, RUNTIME_MARGIN, RUNTIME_TOP, experiment, read_json, render_cards, subtitles

ROOT = Path(__file__).resolve().parents[1]
WORKERS = ROOT / "scripts" / "demo"


def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def snapshot(dataset):
    return {str(p.relative_to(dataset)): digest(p) for p in sorted(dataset.rglob("*"))
            if p.is_file() and p.suffix.lower() in (".usda", ".usd", ".usdc", ".json", ".csv")}


def check_baseline_hashes(dataset, before, names):
    """Optional original Windows SHA256 export; verify by basename, not old drive path."""
    file = dataset / "baseline_hashes.csv"
    if not file.is_file():
        return None
    records = {}
    with file.open(encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            name = PureWindowsPath(row["Path"]).name
            if name in records:
                raise ValueError("Duplicate original asset hash: " + name)
            records[name] = row["Hash"].lower()
    if set(records) != set(names) or any(before.get(n) != records[n] for n in names):
        raise ValueError("Current assets do not match baseline_hashes.csv")
    return True


def executable(value):
    path = Path(value).expanduser()
    resolved = str(path.resolve()) if path.is_file() else shutil.which(value)
    if not resolved:
        raise ValueError(f"Executable not found: {value}")
    return resolved


def command(argv):
    argv = [str(x) for x in argv]
    if os.name == "nt" and Path(argv[0]).suffix.lower() in (".bat", ".cmd"):
        if any(any(c in s for c in '"%\r\n') for s in argv):
            raise ValueError("Unsupported cmd.exe argument characters")
        # /s strips the outer quotes; each token remains individually quoted.
        return 'cmd.exe /d /v:off /s /c "' + " ".join('"' + s + '"' for s in argv) + '"'
    return argv


def run(argv, log, timeout, cwd=ROOT):
    print("Running:", Path(str(argv[0])).name, "->", log.name, flush=True)
    with log.open("ab") as f:
        proc = subprocess.Popen(command(argv), cwd=cwd, stdout=f, stderr=subprocess.STDOUT,
                                stdin=subprocess.DEVNULL)
        try:
            rc = proc.wait(timeout=timeout)
        except (subprocess.TimeoutExpired, KeyboardInterrupt):
            if os.name == "nt":
                subprocess.run(["taskkill", "/PID", str(proc.pid), "/T", "/F"], stdout=f, stderr=f)
            else:
                proc.kill()
            proc.wait()
            raise
    if rc:
        raise RuntimeError(f"Exit {rc}; inspect {log}")


def verify_isaac_frames(out, count):
    from PIL import Image, ImageStat
    if type(count) is not int or count < 2:
        raise ValueError("Invalid Isaac capture count")
    signatures = set()
    for i in range(count):
        path = out / "isaac" / f"isaac_{i:06d}.png"
        with Image.open(path) as image:
            thumb = image.convert("RGB").resize((64, 36))
            if max(ImageStat.Stat(thumb).stddev) > 1:
                signatures.add(thumb.tobytes())
    if len(signatures) < 2:
        raise ValueError("Isaac capture appears blank or frozen; inspect the viewport and logs")


def reuse_isaac_capture(source, out):
    """Copy a prior genuine capture only if it belongs to the identical demo USD."""
    old_asset = source / "blender" / "demo_cabinet.usda"
    new_asset = out / "blender" / "demo_cabinet.usda"
    if digest(old_asset) != digest(new_asset):
        raise ValueError("Previous capture uses a different demo USD; rerun Isaac Sim")
    status = read_json(source / "demo_manifest.json")
    capture = read_json(source / "isaac" / "isaac_capture.json")
    report = read_json(source / "isaac" / "isaac_report.json")
    passed = report["validation"]["passed"]
    if (type(passed) is not bool or status["runtime_validation_passed"] is not passed
            or status["status"] not in ("complete", "captured_validation_failed")
            or capture["mode"] != "adaptive" or report["experiment"]["mode"] != "adaptive"):
        raise ValueError("Previous runtime capture is incomplete or inconsistent")
    verify_isaac_frames(source, capture["frames"])
    target = out / "isaac"
    for name in ("isaac_capture.json", "isaac_report.json"):
        shutil.copy2(source / "isaac" / name, target / name)
    for i in range(capture["frames"]):
        name = f"isaac_{i:06d}.png"
        shutil.copy2(source / "isaac" / name, target / name)


def assemble(out, ffmpeg, timeout, skip_isaac, burn, width=1920, durations=DURATIONS):
    # All segments share frame rate, pixel format, aspect and encoder.
    height = width * 9 // 16
    if width % 32 or height % 2:
        raise ValueError("Width must be a multiple of 32")
    log = out / "ffmpeg.log"
    base = [ffmpeg, "-hide_banner", "-nostdin", "-n", "-loglevel", "warning"]
    filters = f"scale={width}:{height}:force_original_aspect_ratio=decrease,pad={width}:{height}:(ow-iw)/2:(oh-ih)/2,setsar=1"
    encode = ["-an", "-c:v", "libx264", "-preset", "fast", "-crf", "19",
              "-pix_fmt", "yuv420p", "-r", "30", "-threads", "4"]
    for i, duration in enumerate(durations):
        video_filter = ["-vf", filters + ",fps=30,tpad=stop_mode=clone:stop_duration=1"]
        if i == 2:
            count = len(list(out.glob("kinematic_*.png")))
            if count < 3:
                raise ValueError("Missing Blender preview sequence")
            source = ["-framerate", str(count / duration), "-start_number", "0",
                      "-i", "kinematic_%04d.png"]
        elif i == 5 and not skip_isaac:
            capture = read_json(out / "isaac" / "isaac_capture.json")
            count = capture["frames"]
            verify_isaac_frames(out, count)
            source = ["-framerate", str(count / duration), "-start_number", "0",
                      "-i", "isaac/isaac_%06d.png",
                      "-loop", "1", "-framerate", "30", "-i", "card_05.png"]
            top = round(height * RUNTIME_TOP / FRAME[1])
            margin = round(width * RUNTIME_MARGIN / FRAME[0])
            slot_w, slot_h = width-2*margin, height-top-margin//2
            # Canvas is persistent at 30 fps; authentic frames remain uncropped and
            # are fitted below the unobstructed heading, regardless of viewport aspect.
            graph = (f"[0:v]scale={slot_w}:{slot_h}:force_original_aspect_ratio=decrease:force_divisible_by=2,setsar=1[scene];"
                     f"[1:v]scale={width}:{height},setsar=1[canvas];"
                     f"[canvas][scene]overlay=(W-w)/2:{top}+({slot_h}-h)/2:shortest=1,"
                     "fps=30,tpad=stop_mode=clone:stop_duration=1[v]")
            video_filter = ["-filter_complex_threads", "1", "-filter_complex", graph, "-map", "[v]"]
        else:
            source = ["-loop", "1", "-framerate", "30", "-i", f"card_{i:02d}.png"]
        run(base + source + video_filter + ["-frames:v", str(duration*30)] + encode + [f"segment_{i:02d}.mp4"],
            log, timeout, out)
    (out / "segments.txt").write_text("".join(f"file 'segment_{i:02d}.mp4'\n" for i in range(len(durations))), encoding="ascii")
    concat = base + ["-f", "concat", "-safe", "1", "-i", "segments.txt"]
    if burn:
        run(concat + ["-vf", "subtitles=captions_en.srt:force_style='FontName=Arial,FontSize=12,Outline=0,Shadow=0,BorderStyle=3,BackColour=&H60000000,MarginV=18'"]
            + encode + ["-movflags", "+faststart", "demo.mp4"], log, timeout, out)
    else:
        run(concat + ["-c", "copy", "-movflags", "+faststart", "demo.mp4"], log, timeout, out)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--blender", default=r"D:\Blender\blender.exe")
    p.add_argument("--isaac-python", default=r"D:\IsaacSim\python.bat")
    p.add_argument("--ffmpeg", default="ffmpeg")
    p.add_argument("--dataset", type=Path, default=ROOT / "datasets" / "seed42")
    p.add_argument("--comparison", type=Path)
    p.add_argument("--output", type=Path)
    p.add_argument("--timeout", type=int, default=1800, help="Per worker/FFmpeg process limit, seconds")
    p.add_argument("--skip-isaac", action="store_true", help="Explicitly labeled partial demo")
    captions = p.add_mutually_exclusive_group()
    captions.add_argument("--burn-subtitles", action="store_true", help="Optional accessible burned captions")
    captions.add_argument("--no-burn", action="store_true", help="Default behavior; separate SRT")
    p.add_argument("--reuse-isaac", type=Path, help="Reuse a previous complete demo folder's real Isaac capture")
    p.add_argument("--preview", action="store_true", help="640x360 output, smaller Blender renders")
    args = p.parse_args()
    if args.skip_isaac and args.reuse_isaac:
        p.error("--reuse-isaac and --skip-isaac are mutually exclusive")
    reuse = args.reuse_isaac.resolve() if args.reuse_isaac else None
    dataset = args.dataset.resolve()
    comparison = (args.comparison or dataset / "experiments" / "comparison.json").resolve()
    out = (args.output or ROOT / "output" / ("demo_" + datetime.now().strftime("%Y%m%d_%H%M%S"))).resolve()
    if out == dataset or dataset in out.parents or out.exists() or args.timeout <= 0:
        p.error("Choose a fresh output outside the dataset; timeout must be positive")
    if reuse and (out == reuse or reuse in out.parents):
        p.error("Choose an output outside the previous demo folder")
    if out in comparison.parents:
        p.error("Output cannot contain the input comparison")
    try:
        import PIL
        blender = executable(args.blender)
        ffmpeg = executable(args.ffmpeg)
        isaac = None if args.skip_isaac or reuse else executable(args.isaac_python)
        manifest = read_json(dataset / "manifest.json")
        metrics = experiment(manifest, read_json(comparison))
        for entry in manifest["assets"]:
            if not (dataset / entry["file"]).is_file():
                raise ValueError("Missing source asset: " + entry["file"])
        before = snapshot(dataset)
        comparison_hash = digest(comparison)
        baseline_verified = check_baseline_hashes(dataset, before, [x["file"] for x in manifest["assets"]])
        probe = subprocess.run([ffmpeg, "-hide_banner", "-encoders"], capture_output=True, text=True, check=True)
        if "libx264" not in probe.stdout:
            raise ValueError("FFmpeg requires libx264")
        if args.burn_subtitles:
            probe = subprocess.run([ffmpeg, "-hide_banner", "-filters"], capture_output=True, text=True, check=True)
            if "subtitles" not in probe.stdout:
                raise ValueError("FFmpeg requires libass subtitles filter (omit --burn-subtitles to avoid this dependency)")
    except (ImportError, ValueError, OSError, KeyError, TypeError, subprocess.SubprocessError) as exc:
        p.error(str(exc))
    out.mkdir(parents=True, exist_ok=False)
    (out / "blender").mkdir()
    (out / "isaac").mkdir()
    status = {"status": "incomplete", "dataset_seed": manifest["seed"], "experiment": metrics,
              "comparison_sha256": comparison_hash, "source_hashes_before": before,
              "original_baseline_hashes_verified": baseline_verified,
              "isaac_capture_requested": not args.skip_isaac and not reuse,
              "isaac_capture_reused_from": str(reuse) if reuse else None,
              "runtime_validation_passed": None, "burned_subtitles": args.burn_subtitles}
    try:
        run([blender, "--background", "--factory-startup", "--python-exit-code", "1",
             "--python", WORKERS / "capture_blender.py", "--", "--output", out / "blender",
             "--manifest", dataset / "manifest.json", "--size", 480 if args.preview else 960,
             "--motion-frames", 22 if args.preview else 66],
            out / "blender.log", args.timeout)
        if reuse:
            reuse_isaac_capture(reuse, out)
        elif isaac:
            run([isaac, WORKERS / "capture_isaac.py", "--asset", out / "blender" / "demo_cabinet.usda",
                 "--output", out / "isaac", "--mode", "adaptive"], out / "isaac.log", args.timeout)
        if not args.skip_isaac:
            report = read_json(out / "isaac" / "isaac_report.json")
            passed = report["validation"]["passed"]
            if type(passed) is not bool:
                raise ValueError("Invalid runtime validation status")
            status["runtime_validation_passed"] = passed
        subtitles(out / "captions_en.srt", args.skip_isaac, status["runtime_validation_passed"])
        render_cards(out, manifest, metrics, args.skip_isaac, status["runtime_validation_passed"])
        assemble(out, ffmpeg, args.timeout, args.skip_isaac, args.burn_subtitles, 640 if args.preview else 1920)
        status["status"] = "partial_demo" if args.skip_isaac else ("complete" if passed else "captured_validation_failed")
    except BaseException as exc:
        status["error"] = repr(exc)
        raise
    finally:
        try:
            status["source_hashes_unchanged"] = before == snapshot(dataset) and comparison_hash == digest(comparison)
        except OSError:
            status["source_hashes_unchanged"] = False
        (out / "demo_manifest.json").write_text(json.dumps(status, indent=2), encoding="utf-8")
        if not status["source_hashes_unchanged"]:
            raise RuntimeError("Source input fingerprints changed during demo")
    print("Output:", out / "demo.mp4", flush=True)
    if status["status"] == "captured_validation_failed":
        print("WARNING: new demo cabinet runtime validation failed; see report", flush=True)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
