"""Read-only experiment parsing and deterministic cards for the demo."""
import json
import math
from pathlib import Path

MODES = ("baseline", "sleep-off", "adaptive")
LABELS = ("Baseline", "Zero sleep threshold", "Mass-aware linear PD")
DURATIONS = (6, 12, 11, 10, 10, 12, 9, 14, 6)
CAPTIONS = (
    "Automated simulation-ready asset pipeline",
    "Parametric geometry generated directly in Blender",
    "Independent joint preview and compound box collision proxies",
    "Analytical mass, center of mass and inertia (SI units)",
    "OpenUSD physics: fixed base, movable links and collision schemas",
    "Isaac Sim: sampled drive-driven motion; edited playback, not real time",
    "Seeded batch generation; renders rebuilt from stored parameters",
    "Existing experiment reports; unchanged assets and tolerances in the original experiment",
    "Blender Python  /  OpenUSD  /  Isaac Sim",
)


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def experiment(manifest, comparison):
    """Refuse mismatched/incomplete input instead of inventing results."""
    entries = manifest["assets"]
    names = [x["file"] for x in entries]
    if not names or len(set(names)) != len(names) or any(
            Path(n).name != n or "/" in n or "\\" in n or not n.endswith(".usda") for n in names):
        raise ValueError("Invalid manifest asset names")
    if any(x["status"] != "exported" for x in entries):
        raise ValueError("Demo needs a fully exported manifest")
    rows = comparison["runs"]
    runs = {x["mode"]: x for x in rows}
    if set(runs) != set(MODES) or len(rows) != len(MODES) or set(comparison["assets"]) != set(names):
        raise ValueError("Comparison modes or manifest asset names mismatch")
    metrics = {mode: [] for mode in MODES}
    statuses = {mode: [] for mode in MODES}
    for records in comparison["assets"].values():
        if len(records) != len(MODES) or {x["mode"] for x in records} != set(MODES):
            raise ValueError("Incomplete per-asset comparison")
        for record in records:
            mode = record["mode"]
            statuses[mode].append(record["status"])
            for d in record.get("diagnostics", []):
                if d["unit"] == "m":
                    m = d["opening"]
                    values = (float(m["overshoot"]) * 1000, float(m["final_error"]) * 1000)
                    if any(not math.isfinite(v) or v < 0 for v in values):
                        raise ValueError("Invalid diagnostic")
                    metrics[mode].append(values)
    result = []
    for mode in MODES:
        run = runs[mode]
        count = statuses[mode].count("passed")
        if (any(s not in ("passed", "failed") for s in statuses[mode])
                or run["counts"].get("passed", 0) != count
                or run["counts"].get("failed", 0) != len(names) - count
                or sum(run["counts"].values()) != len(names)
                or not math.isclose(run["pass_rate"], count / len(names))):
            raise ValueError("Inconsistent experiment counts")
        data = metrics[mode]
        result.append(dict(mode=mode, passed=count, total=len(names),
                           trials=len(data),
                           max_overshoot_mm=max((x[0] for x in data), default=None),
                           max_error_mm=max((x[1] for x in data), default=None)))
    return result


def srt_time(seconds):
    h, rem = divmod(seconds, 3600)
    m, s = divmod(rem, 60)
    return f"{h:02d}:{m:02d}:{s:02d},000"


def subtitles(path, skip_isaac=False, runtime_passed=None):
    captions = list(CAPTIONS)
    captions[7] = "Existing experiment reports; sample size and scope shown"
    if skip_isaac:
        captions[5] = "Isaac Sim capture skipped; no new runtime evidence"
    elif runtime_passed is not None:
        outcome = "PASS" if runtime_passed else "FAIL"
        captions[5] = f"Isaac Sim adaptive test: {outcome} | sampled viewport playback, not real time"
    t = 0
    blocks = []
    for i, (duration, caption) in enumerate(zip(DURATIONS, captions), 1):
        blocks.append(f"{i}\n{srt_time(t)} --> {srt_time(t + duration)}\n{caption}\n")
        t += duration
    Path(path).write_text("\n".join(blocks), encoding="utf-8")


def render_cards(out, manifest, metrics, skip_isaac):
    from PIL import Image, ImageDraw, ImageFont, ImageOps
    import os

    out = Path(out)
    capture = out / "blender"
    mass = read_json(capture / "mass.json")
    bg = "#101923"
    white, muted, cyan, orange = "#f4f6f7", "#a3b4c5", "#6adbd4", "#e8af6a"
    win = Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts"

    def font(size, bold=False):
        choices = [win / ("segoeuib.ttf" if bold else "segoeui.ttf"),
                   Path("/usr/share/fonts/truetype/dejavu") / ("DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf")]
        for f in choices:
            if f.is_file():
                return ImageFont.truetype(str(f), size)
        raise RuntimeError("Install Segoe UI or DejaVu Sans fonts")

    def card(title, kicker="SIMREADY ASSET GENERATOR"):
        image = Image.new("RGB", (1920, 1080), bg)
        d = ImageDraw.Draw(image)
        d.text((90, 52), kicker, font=font(24, True), fill=cyan)
        d.text((90, 103), title, font=font(53, True), fill=white)
        d.line((90, 185, 1830, 185), fill="#344556", width=2)
        return image, d

    def txt(d, xy, text, size=32, color=white, bold=False):
        d.text(xy, str(text), font=font(size, bold), fill=color)

    def picture(image, path, box):
        x, y, w, h = box
        with Image.open(path) as src:
            thumb = ImageOps.contain(src.convert("RGB"), (w, h))
            image.paste(thumb, (x + (w - thumb.width)//2, y + (h - thumb.height)//2))

    def save(im, i):
        im.save(out / f"card_{i:02d}.png")

    im, d = card("Simulation-ready assets, automated")
    picture(im, capture / "open.png", (900, 200, 900, 770))
    txt(d, (90, 325), "From procedural geometry", 43, white, True)
    txt(d, (90, 385), "to validated physics assets", 43, white, True)
    txt(d, (90, 510), "Blender  /  OpenUSD  /  Isaac Sim", 31, muted)
    txt(d, (90, 650), "Nan Kang", 34, cyan)
    save(im, 0)

    im, d = card("Parametric cabinet generation")
    picture(im, capture / "closed.png", (70, 210, 850, 690))
    picture(im, capture / "variant_0000.png", (1000, 210, 850, 690))
    p = mass["parameters"]
    txt(d, (135, 895), f'Default layout: {p["drawer_count"]} drawers + door', 30)
    txt(d, (1060, 895), "Seeded layout: " + manifest["assets"][0]["file"], 30)
    save(im, 1)

    im, d = card("Articulation and collision geometry")
    picture(im, capture / "open.png", (70, 210, 850, 690))
    picture(im, capture / "collision.png", (1000, 210, 850, 690))
    txt(d, (135, 900), "Kinematic preview (not physics)", 32)
    txt(d, (1060, 900), "Actual box proxies / wire display", 32)
    save(im, 2)
    motion = sorted(capture.glob("preview_*.png"))
    if len(motion) < 3 or any(p.name != f"preview_{i:04d}.png" for i, p in enumerate(motion)):
        raise ValueError("Incomplete Blender kinematic preview sequence")
    for i, frame in enumerate(motion):
        animated = im.copy()
        ImageDraw.Draw(animated).rectangle((70, 210, 920, 900), fill=bg)
        picture(animated, frame, (70, 210, 850, 690))
        animated.save(out / f"kinematic_{i:04d}.png")

    im, d = card("Analytical link mass properties")
    txt(d, (90, 220), f'Total mass: {mass["total_mass_kg"]:.3f} kg', 42, cyan, True)
    txt(d, (90, 315), "Link                 Mass (kg)       Local COM (m)", 31, muted, True)
    for i, link in enumerate(sorted(mass["links"], key=lambda x: x["component_id"])):
        y = 380 + i * 63
        txt(d, (90, y), link["component_id"], 31)
        txt(d, (420, y), f'{link["mass_kg"]:.3f}', 31)
        txt(d, (660, y), ", ".join(f"{v:.4f}" for v in link["center_of_mass_m"]), 31)
    tensor = sorted(mass["links"], key=lambda x: x["component_id"])[0]["inertia_tensor_kg_m2"]
    txt(d, (90, 725), "Body inertia tensor (kg m²)", 31, muted, True)
    for i in range(3):
        txt(d, (90, 775 + i*41), "     ".join(f"{v: .5f}" for v in tensor[i*3:i*3+3]), 28)
    picture(im, capture / "closed.png", (1060, 230, 770, 700))
    save(im, 3)

    im, d = card("OpenUSD Physics export")
    usd = (capture / "demo_cabinet.usda").read_text(encoding="utf-8")
    terms = ("defaultPrim", 'def Xform "Cabinet"', "physics:mass", "physics:centerOfMass",
             "physics:diagonalInertia", "physics:principalAxes", "physics:collisionEnabled = true",
             "physxCollision:contactOffset", "physxCollision:restOffset", "PhysicsFixedJoint",
             "PhysicsRevoluteJoint", "PhysicsPrismaticJoint")
    for i, term in enumerate(terms):
        line = next((line.strip() for line in usd.splitlines() if term in line), None)
        if line is None:
            raise ValueError("Expected generated USD field: " + term)
        txt(d, (95, 225+i*57), line[:115], 27, cyan if i in (0, 9, 10, 11) else white)
    txt(d, (95, 945), "Selected authored lines from demo_cabinet.usda (not a contiguous excerpt)", 26, muted)
    save(im, 4)

    if skip_isaac:
        im, d = card("Runtime capture not performed")
        picture(im, capture / "closed.png", (970, 220, 850, 700))
        txt(d, (90, 380), "Blender render only", 48, orange, True)
        txt(d, (90, 480), "No new Isaac Sim runtime validation.", 34)
        save(im, 5)

    im, d = card(f'Seed {manifest["seed"]}: {len(manifest["assets"])} exported assets')
    shown = min(len(manifest["assets"]), 10)
    for i in range(shown):
        x, y = 90 + (i % 5)*350, 210 + (i // 5)*365
        picture(im, capture / f"variant_{i:04d}.png", (x, y, 320, 318))
        txt(d, (x+20, y+320), manifest["assets"][i]["file"], 24, muted)
    if shown < len(manifest["assets"]):
        txt(d, (90, 950), f"Showing first {shown} assets", 28, muted)
    save(im, 6)

    im, d = card("Controlled experiment: validation pass rate")
    txt(d, (90, 215), f'Seed {manifest["seed"]}  |  {metrics[0]["total"]} assets  |  Existing comparison.json', 31, muted)
    for i, (r, label) in enumerate(zip(metrics, LABELS)):
        y = 335 + 155*i
        rate = r["passed"] / r["total"]
        txt(d, (90, y), label, 34, white, True)
        d.rounded_rectangle((570, y, 1520, y+55), 12, fill="#304054")
        if rate:
            d.rounded_rectangle((570, y, 570+int(950*rate), y+55), 12, fill=orange if i == 0 else cyan)
        txt(d, (1560, y-4), f'{rate:.0%}  ({r["passed"]}/{r["total"]})', 35, white, True)
        if r["max_overshoot_mm"] is not None:
            txt(d, (570, y+65), f'Drawer opening: max overshoot {r["max_overshoot_mm"]:.3f} mm  |  max final error {r["max_error_mm"]:.3f} mm  |  n={r["trials"]}', 24, muted)
    txt(d, (90, 875), "Results are limited to the recorded dataset; not real-world calibration.", 30, muted)
    save(im, 7)

    im, d = card("An end-to-end asset pipeline")
    steps = ["Parameters", "Geometry + physics metadata", "OpenUSD", "Isaac Sim validation", "Diagnostics + dataset"]
    for i, step in enumerate(steps):
        y = 245+i*130
        d.rounded_rectangle((380, y, 1540, y+88), 15, fill="#203346", outline=cyan, width=2)
        d.text((960, y+44), step, font=font(37, True), fill=white, anchor="mm")
        if i < len(steps)-1:
            d.line((960, y+88, 960, y+120), fill=cyan, width=4)
            d.polygon([(950, y+113), (970, y+113), (960, y+125)], fill=cyan)
    save(im, 8)
