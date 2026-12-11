"""Compare per-asset outcomes and opening metrics across completed batches."""
import argparse
import json
from pathlib import Path

def main():
    p=argparse.ArgumentParser()
    p.add_argument("summaries", nargs="+", type=Path)
    p.add_argument("--output", required=True, type=Path)
    a=p.parse_args()
    runs=[json.loads(f.read_text(encoding="utf-8")) for f in a.summaries]
    first=runs[0]
    reference={x["file"]:x["parameters"] for x in first["assets"]}
    for r in runs:
        if r["seed"]!=first["seed"] or r["processed"]!=r["total"] or {x["file"]:x["parameters"] for x in r["assets"]}!=reference:
            raise ValueError("Incomplete or mismatched dataset")
    result={"runs":[{"mode":r["mode"],"counts":r["counts"],"pass_rate":r["pass_rate"]} for r in runs],
            "assets":{name:[{"mode":r["mode"],"status":x["status"],"diagnostics":x.get("diagnostics",[])} for r in runs for x in r["assets"] if x["file"]==name] for name in reference}}
    with a.output.open("x",encoding="utf-8") as f:
        json.dump(result,f,indent=2)
    print(a.output)
if __name__=="__main__":
    main()
