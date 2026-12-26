"""Estimate axial separation from the tapered ENV-02 post at ANIM-02 contact."""
import argparse
import hashlib
import json
import math
from pathlib import Path


def estimate(raw):
    actions = json.loads(raw)["actions"]
    rows = []
    for i, (t, route, replay) in enumerate(zip((.22, .20, .32), (108, 82, 66), (98, 72, 66)), 1):
        key = f"Punch{i}"
        action = actions[key]
        if not math.isclose(action["t"], t, abs_tol=.00001):
            raise ValueError(f"{key}: contact time changed")
        x, y, z = (100 * v for v in action["frontmost_hand_m"])
        if not (125 <= z <= 160 and y < 0):
            raise ValueError(f"{key}: recheck rig axis and rope or post geometry")
        radius = 19.3 - 1.1 * (z - 12.5) / 147.5
        half = math.sqrt(radius * radius - x * x)
        rows.append(dict(action=key, radius_cm=round(radius, 3),
                         gap_cm={d: round(d + y - half, 2) for d in (66, 108, 136)},
                         beyond_back_at_66_cm=round(max(0, -y - half - 66), 2),
                         tutorial_gap_cm=round(route + y - half, 2),
                         replay_gap_cm=round(replay + y - half, 2)))
    return dict(mesh_checks_sha256=hashlib.sha256(raw).hexdigest(), estimates=rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mesh_checks", type=Path)
    print(json.dumps(estimate(parser.parse_args().mesh_checks.read_bytes()), indent=2, allow_nan=False))
