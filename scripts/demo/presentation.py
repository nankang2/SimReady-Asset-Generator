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


# The composition is deliberately quiet: no repetitive kickers or decorative borders.
BG = "#f5f5f2"
INK = "#17191a"
MUTED = "#55595c"
RULE = "#d5d7d5"
FRAME = (1920, 1080)
RUNTIME_TOP = 150
RUNTIME_MARGIN = 60


def runtime_label(passed):
    if type(passed) is not bool:
        raise ValueError("Runtime status must be taken from the validation report")
    return f"Adaptive test: {'PASS' if passed else 'FAIL'} · Sampled playback (not real time)"


def render_cards(out, manifest, metrics, skip_isaac, runtime_passed=None):
    from PIL import Image, ImageDraw, ImageFont, ImageOps
    import os

    out = Path(out)
    capture = out / "blender"
    mass = read_json(capture / "mass.json")
    win = Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts"

    def font(size, bold=False, mono=False):
        if mono:
            choices = [win / "consola.ttf",
                       Path("/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf")]
        else:
            choices = [win / ("arialbd.ttf" if bold else "arial.ttf"),
                       Path("/usr/share/fonts/truetype/liberation") / ("LiberationSans-Bold.ttf" if bold else "LiberationSans-Regular.ttf"),
                       Path("/usr/share/fonts/truetype/liberation2") / ("LiberationSans-Bold.ttf" if bold else "LiberationSans-Regular.ttf")]
        for f in choices:
            if f.is_file():
                return ImageFont.truetype(str(f), size)
        raise RuntimeError("Install Arial / Consolas (Windows) or Liberation Sans / DejaVu Sans Mono (Linux)")

    def txt(d, xy, text, size=32, color=INK, bold=False, mono=False, anchor=None):
        d.text(xy, str(text), font=font(size, bold, mono), fill=color, anchor=anchor)

    def canvas():
        im = Image.new("RGB", FRAME, BG)
        return im, ImageDraw.Draw(im)

    def card(title):
        im, d = canvas()
        txt(d, (90, 72), title, 53)
        return im, d

    def picture(image, path, box):
        x, y, w, h = box
        with Image.open(path) as src:
            thumb = ImageOps.contain(src.convert("RGBA"), (w, h))
            image.paste(thumb, (x + (w - thumb.width)//2, y + (h - thumb.height)//2), thumb)

    def save(im, i):
        im.save(out / f"card_{i:02d}.png")

    im, d = canvas()
    picture(im, capture / "closed.png", (890, 75, 970, 930))
    txt(d, (115, 255), "SimReady", 87)
    txt(d, (115, 355), "Asset Generator", 87)
    txt(d, (118, 530), "Blender / OpenUSD / Isaac Sim", 38, MUTED)
    txt(d, (118, 715), "Nan Kang", 35)
    save(im, 0)

    im, d = card("Parametric generation")
    picture(im, capture / "closed.png", (70, 165, 850, 720))
    picture(im, capture / "variant_0000.png", (1000, 165, 850, 720))
    p = mass["parameters"]
    txt(d, (495, 910), f'Default · {p["drawer_count"]} drawers + door', 30, MUTED, anchor="mt")
    txt(d, (1425, 910), "Seeded · " + manifest["assets"][0]["file"], 30, MUTED, anchor="mt")
    save(im, 1)

    im, d = card("Joint preview and collision geometry")
    picture(im, capture / "open.png", (70, 165, 850, 720))
    picture(im, capture / "collision.png", (1000, 165, 850, 720))
    txt(d, (495, 910), "Kinematic preview (not physics)", 30, MUTED, anchor="mt")
    txt(d, (1425, 910), "Collision box proxies", 30, MUTED, anchor="mt")
    save(im, 2)
    motion = sorted(capture.glob("preview_*.png"))
    if len(motion) < 3 or any(p.name != f"preview_{i:04d}.png" for i, p in enumerate(motion)):
        raise ValueError("Incomplete Blender kinematic preview sequence")
    for i, frame in enumerate(motion):
        animated = im.copy()
        ImageDraw.Draw(animated).rectangle((70, 165, 920, 885), fill=BG)
        picture(animated, frame, (70, 165, 850, 720))
        animated.save(out / f"kinematic_{i:04d}.png")

    im, d = card("Mass properties")
    txt(d, (90, 190), f'{mass["total_mass_kg"]:.3f} kg', 62)
    txt(d, (90, 270), "Total mass", 29, MUTED)
    columns = (90, 415, 635)
    for x, label in zip(columns, ("Link", "Mass (kg)", "Local COM (m)")):
        txt(d, (x, 350), label, 29, MUTED)
    d.line((90, 394, 1100, 394), fill=RULE, width=2)
    for i, link in enumerate(sorted(mass["links"], key=lambda x: x["component_id"])):
        y = 420 + i * 57
        txt(d, (columns[0], y), link["component_id"], 30)
        txt(d, (columns[1], y), f'{link["mass_kg"]:.3f}', 30)
        txt(d, (columns[2], y), ", ".join(f"{v:.4f}" for v in link["center_of_mass_m"]), 29)
    tensor = sorted(mass["links"], key=lambda x: x["component_id"])[0]["inertia_tensor_kg_m2"]
    txt(d, (90, 720), "Body inertia tensor (kg m²)", 29, MUTED)
    for i in range(3):
        txt(d, (90, 775 + i*48), "   ".join(f"{v: .5f}" for v in tensor[i*3:i*3+3]), 29, mono=True)
    picture(im, capture / "closed.png", (1115, 190, 730, 770))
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
        txt(d, (90, 175+i*61), line[:115], 26, mono=True)
    txt(d, (90, 950), "Selected lines from demo_cabinet.usda (not a contiguous excerpt)", 27, MUTED)
    save(im, 4)

    if skip_isaac:
        im, d = card("Isaac Sim — Physics validation")
        txt(d, (90, 150), "Runtime capture skipped; no new runtime evidence", 30, MUTED)
        picture(im, capture / "closed.png", (570, 240, 780, 735))
        txt(d, (960, 980), "Blender render only", 29, MUTED, anchor="mt")
    else:
        # FFmpeg places genuine viewport frames below this fixed header, never over text.
        im, d = canvas()
        txt(d, (90, 47), "Isaac Sim — Physics validation", 42)
        txt(d, (90, 105), runtime_label(runtime_passed), 28, MUTED)
    save(im, 5)

    im, d = card("Domain randomization")
    txt(d, (90, 143), f'Seed {manifest["seed"]} · {len(manifest["assets"])} exported assets', 29, MUTED)
    shown = min(len(manifest["assets"]), 10)
    for i in range(shown):
        x, y = 90 + (i % 5)*350, 205 + (i // 5)*360
        picture(im, capture / f"variant_{i:04d}.png", (x, y, 320, 315))
        txt(d, (x+160, y+320), manifest["assets"][i]["file"], 23, MUTED, anchor="mt")
    if shown < len(manifest["assets"]):
        txt(d, (90, 980), f"Showing first {shown} assets", 27, MUTED)
    save(im, 6)

    im, d = card("Physics validation pass rate")
    txt(d, (90, 155), f'Seed {manifest["seed"]} · {metrics[0]["total"]} assets · Recorded experiment', 30, MUTED)
    for i, (r, label) in enumerate(zip(metrics, LABELS)):
        y = 290 + 190*i
        rate = r["passed"] / r["total"]
        txt(d, (90, y+7), label, 36)
        d.rectangle((560, y, 1500, y+48), fill="#e2e3e0")
        if rate:
            d.rectangle((560, y, 560+int(940*rate), y+48), fill=("#9b9f9e" if i == 0 else "#465e64"))
        txt(d, (1540, y), f'{rate:.0%}  ({r["passed"]}/{r["total"]})', 36)
        if r["max_overshoot_mm"] is not None:
            txt(d, (560, y+68), f'Max overshoot {r["max_overshoot_mm"]:.3f} mm  ·  Max final error {r["max_error_mm"]:.3f} mm', 28, MUTED)
            txt(d, (560, y+106), f'Drawer opening trials: {r["trials"]}', 25, MUTED)
    txt(d, (90, 940), "Recorded dataset only; not real-world calibration.", 29, MUTED)
    save(im, 7)

    im, d = card("Asset pipeline")
    steps = ["Parameters", "Geometry & physics metadata", "OpenUSD", "Isaac Sim validation", "Diagnostics & dataset"]
    for i, step in enumerate(steps):
        y = 240+i*145
        txt(d, (300, y), step, 48)
        if i < len(steps)-1:
            d.line((315, y+64, 315, y+120), fill="#7b8282", width=3)
            d.polygon([(307, y+111), (323, y+111), (315, y+126)], fill="#7b8282")
    picture(im, capture / "open.png", (1070, 190, 770, 770))
    save(im, 8)
