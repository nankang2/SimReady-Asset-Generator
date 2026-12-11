"""Seeded cabinet parameter sampling, independent of Blender."""
import random
from types import SimpleNamespace

def sample_configs(count, seed, validate):
    if count < 1:
        raise ValueError("count must be positive")
    rng = random.Random(seed)
    accepted = []
    for _ in range(count * 100):
        s = dict(width=rng.uniform(.5,1.2), depth=rng.uniform(.3,.6),
                 height=rng.uniform(.65,1.4), thickness=rng.uniform(.015,.025),
                 clearance=rng.uniform(.001,.006), drawer_count=rng.randint(0,6),
                 has_door=rng.choice([True,False]), drawer_zone_ratio=rng.uniform(.35,.65),
                 add_handles=rng.choice([True,False]), panel_density=rng.uniform(450,850),
                 handle_density=rng.uniform(1000,7800))
        try:
            validate(SimpleNamespace(**s))
        except ValueError:
            continue
        accepted.append(s)
        if len(accepted) == count:
            return accepted
    raise RuntimeError("Could not sample enough valid layouts")
