"""Prepare UE03 C3 diagnostic geometry offline, from an explicitly supplied handoff."""
import argparse
import hashlib
import json
from pathlib import Path
import struct

ROOT = Path(__file__).resolve().parents[2]
POST = ROOT / "Content/Doupo/Environments/XiaoFamily/HillCourt/Moonlit/SM_TrainingTarget.uasset"
CACHE = ROOT / "Config/Training/C3"
EXPORT = "3ff46ad0c082faab575310b06065824a33a0fde848523c3e816a3f9806f56f93"


def build_post(source):
    raw = source.read_bytes()
    if hashlib.sha256(raw).hexdigest() != EXPORT:
        raise ValueError("Expected ENV03.C3.UE03.1 from 3197d33")
    mesh = json.loads(raw)
    if hashlib.sha256(POST.read_bytes()).hexdigest() != mesh["asset_sha256"]:
        raise ValueError("UE03 post and C3 export are from different versions")
    # Keep triangle winding and even the recessed rope. Pin, knot, tails and
    # shoe pegs are visual detail only. The part-local arrays duplicate LOD0.
    parts = [p for p in mesh["parts"].values() if p["structural"]]
    indices = [i for p in parts for i in range(p["first_triangle"],
                                                p["first_triangle"] + p["triangle_count"])]
    out = bytearray(struct.pack("<4sI", b"C3T1", len(indices)))
    for i in indices:
        for vi in mesh["triangles"][i]:
            out.extend(struct.pack("<fff", *mesh["vertices_cm"][vi]))
    CACHE.mkdir(parents=True, exist_ok=True)
    (CACHE / "target.bin").write_bytes(out)
    print(f"{mesh['version']} faces={len(indices)} SHA256={hashlib.sha256(out).hexdigest()}")



HAND = "58184bbb6109595eb696713d49ec08ce1617a9a07a8c39dee38d5bb6b8757213"


def build_hands(source):
    raw = source.read_bytes()
    if hashlib.sha256(raw).hexdigest() != HAND:
        raise ValueError("Expected TA10 Hand02 c208bd5")
    hands = json.loads(raw)["hands"]
    out = bytearray(b"C3H1")
    for key in ("hand_l", "hand_r"):
        for group in ("Palm", "Thumb", "Index", "Middle", "Ring", "Pinky"):
            part = hands[key][group]
            weights = part.get("other_weights", [])
            out.extend(struct.pack("<III", len(part["vertices"]), len(part["triangles"]), len(weights)))
            for vertex in part["vertices"]:
                out.extend(struct.pack("<fff", *vertex))
            for face in part["triangles"]:
                out.extend(struct.pack("<HHH", *face))
            for vertex, bone, weight, x, y, z in weights:
                if bone != "lowerarm_" + key[-1]:
                    raise ValueError(f"Unexpected influence: {bone}")
                out.extend(struct.pack("<Hffff", vertex, weight, x, y, z))
    (CACHE / "hands.bin").write_bytes(out)
    print(f"Hand02 SHA256={hashlib.sha256(out).hexdigest()}")



ARC = "39c65d100d4ef4e59c0403e296e5d27f726353cd2acddfee3cdffc2242c3e6e5"
CHECKS = "2f8911c10920742b81b47fbaf735660509ca5a9195f66747b216f28a9f50d89c"


def build_arc(folder):
    raw = (folder / "chain.json").read_bytes()
    refs = (folder / "readback.json").read_bytes()
    if hashlib.sha256(raw).hexdigest() != ARC or hashlib.sha256(refs).hexdigest() != CHECKS:
        raise ValueError("Expected ANIM03 Arc 6698822")
    doc = json.loads(raw)
    if doc["sources"]["Hand02_closed.json"] != HAND:
        raise ValueError("Arc hand revision mismatch")
    out = bytearray(b"C3A1")
    for name, parent, pt in zip(doc["order"], doc["parent"], doc["bind"]):
        # Rebase the component-axis translation to the parent bind pivot.
        # Rotations are xyzw deltas. Only ref_wxyz needs reordering.
        j = doc["order"].index(parent) if parent != "root" else -1
        offset = [a - b for a, b in zip(pt, doc["bind"][j])] if j >= 0 else pt
        ref = doc["ref_wxyz"][name]
        out.extend(struct.pack("<i7d", j, *offset, *ref[4:], ref[3]))
    for i in (1, 2, 3):
        keys = [f"Punch{i}", f"AirPunch{i}"] + [f"Arc{i}_{d:03}" for d in doc["nodes"]]
        for k in keys:
            for q in doc["tracks"][k]:
                out.extend(struct.pack("<7d", *q))
    for k in ("Jump", "Land", "Idle"):
        for q in doc["base"][k]["pelvis"]:
            out.extend(struct.pack("<7d", *q))
    (CACHE / "arc.bin").write_bytes(out)
    # Never alter the shared source or the original nine-band comparison.
    changes = (folder / "yield.json").read_bytes()
    if hashlib.sha256(changes).hexdigest() != "7c38385aeeefba160e46295a27fd97baf027f5b92eeb351e949e16ed37fcfdba":
        raise ValueError("Expected Yield 6c40383")
    variant = bytearray()
    for i in (1, 2, 3):
        for q in json.loads(changes)["replace"][f"Arc{i}_066"]:
            variant.extend(struct.pack("<7d", *q))
    (CACHE / "yield.bin").write_bytes(variant)
    tests = bytearray()
    for case in json.loads(refs):
        tests.extend(struct.pack("<iidd", case["i"], int(case["k"] == "air"), case["x"], case["band"][0]))
    (CACHE / "checks.bin").write_bytes(tests)
    print(f"Arc SHA256={hashlib.sha256(out).hexdigest()}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--post", type=Path, required=True)
    parser.add_argument("--hand", type=Path, required=True)
    parser.add_argument("--arc", type=Path, required=True)
    args = parser.parse_args()
    build_post(args.post)
    build_hands(args.hand)
    build_arc(args.arc)
