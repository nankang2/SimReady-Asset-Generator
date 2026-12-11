"""Run Blender --background --python scripts/generate_batch.py -- --output PATH."""
import argparse
import json
import sys
from pathlib import Path
from types import SimpleNamespace
import bpy

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from simready.randomization import sample_configs
from simready.layout import calculate_layout
from simready.cabinet import generate_cabinet
from simready.usd_export import export_cabinet

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--count", type=int, default=10)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    configs = sample_configs(args.count, args.seed, calculate_layout)
    args.output.mkdir(parents=True, exist_ok=False)
    manifest = dict(seed=args.seed, assets=[])
    for i, config in enumerate(configs):
        name = f"cabinet_{i:04d}.usda"
        record = dict(file=name, parameters=config, status="error")
        before = {kind: set(getattr(bpy.data, kind)) for kind in ("objects", "collections", "meshes")}
        try:
            s = SimpleNamespace(**config)
            root = generate_cabinet(bpy.context, s, calculate_layout(s))
            export_cabinet(root, args.output / name)
            record["status"] = "exported"
        except Exception as exc:
            record["error"] = repr(exc)
        finally:
            # Remove only datablocks created by this iteration, including partial failures.
            for kind in ("objects", "collections", "meshes"):
                data = getattr(bpy.data, kind)
                for item in list(data):
                    if item not in before[kind]:
                        data.remove(item, do_unlink=True)
        manifest["assets"].append(record)
        (args.output / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print("Export complete; inspect manifest.json for failures.")

if __name__ == "__main__":
    main()
