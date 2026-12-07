from pathlib import Path
import tomllib

ROOT = Path(__file__).resolve().parents[1]


def test_manifest():
    with (ROOT / "simready" / "blender_manifest.toml").open("rb") as f:
        data = tomllib.load(f)
    assert data["blender_version_min"] == "4.2.0"
    assert data["version"] == "0.0.1"


def test_extension_entrypoint_exists():
    assert (ROOT / "simready" / "__init__.py").exists()
