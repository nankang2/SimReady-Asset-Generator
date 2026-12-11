"""Run with system Python; each asset gets a separate Isaac Sim process."""
import argparse
import json
import subprocess
import sys
from collections import Counter
from pathlib import Path

def classify(report):
    checks = report["validation"]["checks"]
    if not checks or any(type(c["passed"]) is not bool for c in checks):
        raise ValueError("Missing or invalid validation checks")
    passed = all(c["passed"] for c in checks)
    if report["validation"]["passed"] is not passed:
        raise ValueError("Inconsistent validation result")
    return "passed" if passed else "failed"

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("dataset", type=Path)
    parser.add_argument("--isaac-python", type=Path, required=True)
    parser.add_argument("--timeout", type=int, default=600)
    parser.add_argument("--mode", choices=("baseline", "sleep-off", "adaptive"), default="baseline")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    dataset = args.dataset.resolve()
    launcher = args.isaac_python.resolve()
    if not launcher.is_file() or args.timeout <= 0:
        parser.error("Invalid Isaac launcher or timeout")
    manifest = json.loads((dataset / "manifest.json").read_text(encoding="utf-8"))
    output = args.output.resolve() if args.output else dataset / "validation"
    output.mkdir(parents=True, exist_ok=False)
    runner = Path(__file__).resolve().parents[1] / "simulation" / "run_cabinet.py"
    records = []
    for entry in manifest["assets"]:
        name = entry["file"]
        asset = dataset / name
        record = dict(entry, status="export_error")
        if entry["status"] == "exported":
            report = output / (asset.stem + ".json")
            log = output / (asset.stem + ".log")
            record.update(status="runtime_error", report=report.name, log=log.name)
            cmd = [str(launcher), str(runner), str(asset), "--headless", "--report", str(report), "--mode", args.mode]
            if sys.platform == "win32" and launcher.suffix.lower() in (".bat", ".cmd"):
                cmd = ["cmd.exe", "/d", "/c", subprocess.list2cmdline(cmd)]
            try:
                with log.open("wb") as stream:
                    proc = subprocess.Popen(cmd, stdout=stream, stderr=subprocess.STDOUT)
                    try:
                        rc = proc.wait(timeout=args.timeout)
                    except subprocess.TimeoutExpired:
                        if sys.platform == "win32":
                            subprocess.run(["taskkill", "/PID", str(proc.pid), "/T", "/F"], stdout=stream, stderr=stream)
                        else:
                            proc.kill()
                        proc.wait()
                        raise
                if rc:
                    raise RuntimeError(f"Simulator exit code {rc}")
                data = json.loads(report.read_text(encoding="utf-8"))
                record["status"] = classify(data)
                record["diagnostics"] = [{"joint": m["joint"], **m["diagnostics"]} for m in data["motion"]]
                record["failed_checks"] = [c for c in data["validation"]["checks"] if not c["passed"]]
            except Exception as exc:
                record["error"] = repr(exc)
        records.append(record)
        counts = Counter(r["status"] for r in records)
        summary = dict(mode=args.mode, seed=manifest["seed"], total=len(manifest["assets"]),
                       processed=len(records), counts=dict(counts),
                       pass_rate=counts["passed"]/len(manifest["assets"]), assets=records)
        (output / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
        print(name, record["status"], flush=True)
    print("Summary:", output / "summary.json")

if __name__ == "__main__":
    main()
