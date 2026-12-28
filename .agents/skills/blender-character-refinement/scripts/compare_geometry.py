"""Check ordered base meshes. World-space limits include both endpoints of every move."""
import argparse
from pathlib import Path
import sys

import bpy
import numpy as np

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from inspect_asset import extent, run, snapshot


def pixels(name):
    """Blender-decoded RGBA. Large images allocate a float buffer, so opt in."""
    image = bpy.data.images.get(name)
    if not image or image.source != "FILE" or not image.packed_file:
        raise ValueError(f"Expected a packed single image: {name}")
    w, h = image.size
    if not w or not h or len(image.pixels) != w * h * 4:
        raise ValueError(f"Unsupported pixel buffer: {name}")
    data = np.empty(w * h * 4, dtype=np.float32)
    image.pixels.foreach_get(data)
    if not np.isfinite(data).all():
        raise ValueError(f"Nonfinite image: {name}")
    return data.reshape(h, w, 4), (image.colorspace_settings.name, image.alpha_mode)


def region(mask):
    x = np.flatnonzero(mask.any(axis=0))
    y = np.flatnonzero(mask.any(axis=1))
    box = [int(x[0]), int(y[0]), int(x[-1]), int(y[-1])] if len(x) else None
    return dict(count=int(mask.sum()), size_px=list(mask.shape[::-1]),
                bbox_bottom_left_inclusive=box, fraction=float(mask.mean()))


def image_report(args, bases):
    result = {"decoded_changes": [], "after_alpha_nonzero": {}}
    for (a, b), (base, semantics) in zip(args.texture_pair, bases):
        target, meta = pixels(b)
        opaque = np.all(base[:, :, 3] == 1) and np.all(target[:, :, 3] == 1)
        if base.shape != target.shape or semantics[0] != meta[0] or (semantics[1] != meta[1] and not opaque):
            raise ValueError(f"Incompatible size, color space or alpha mode: {a}, {b}")
        mask = np.any(base != target, axis=2)
        result["decoded_changes"].append(dict(before=a, after=b, color_space=meta[0],
                                              alpha_modes=[semantics[1], meta[1]], **region(mask)))
    for name in args.coverage:
        mask = pixels(name)[0][:, :, 3] > 0
        result["after_alpha_nonzero"][name] = region(mask)
    return result


def displacement(old, new, box):
    distances = np.linalg.norm(new - old, axis=1)
    indices = np.flatnonzero(distances > 0)
    result = dict(moved_vertices=len(indices), max_mm=float(distances.max(initial=0)),
                  before_bounds_mm=extent(old[indices]), after_bounds_mm=extent(new[indices]))
    if len(indices):
        peak = int(distances.argmax())
        result.update(peak_vertex=peak, from_mm=old[peak].tolist(), to_mm=new[peak].tolist())
    if box is not None:
        outside = np.zeros(len(indices), dtype=bool)
        for points in (old[indices], new[indices]):
            outside |= ((points < box[:3]) | (points > box[3:])).any(axis=1)
        result.update(outside_count=int(outside.sum()), outside_sample=indices[outside][:10].tolist())
    return result


def compare(args):
    box = args.bounds_mm
    limit = args.max_mm
    if box is not None and (not np.isfinite(box).all() or np.any(np.array(box[:3]) > box[3:])):
        raise ValueError("Expected finite --bounds-mm xmin ymin zmin xmax ymax zmax")
    if limit is not None and (not np.isfinite(limit) or limit < 0):
        raise ValueError("--max-mm must be finite and nonnegative")

    before, old = snapshot(args.before)
    bases = [pixels(a) for a, _ in args.texture_pair]
    after, new = snapshot(args.after)
    errors, results = [], []
    report = dict(before=before, after=after, comparisons=results, errors=errors,
                  bounds_mm=box, limit_mm=limit, textures_same=before["textures"] == after["textures"])
    if args.texture_pair or args.coverage:
        report["pixel_audit"] = image_report(args, bases)
    if not old or not new:
        errors.append("Expected meshes in both active scenes")
        return report
    if len(old) == len(new) == 1:
        pairs = [(next(iter(old)), next(iter(new)))]
    elif old.keys() == new.keys():
        pairs = [(key, key) for key in sorted(old)]
    else:
        errors.append(f"Unmatched meshes: {sorted(old.keys() ^ new.keys())}")
        return report
    if any(before[k] != after[k] for k in ("unit_system", "mm_per_unit")):
        errors.append("Scene units changed")

    for source, target in pairs:
        a, b = before["meshes"][source], after["meshes"][target]
        topology = all(a[k] == b[k] for k in ("vertices", "faces", "topology_sha256"))
        # Reshaping can alter corner normals without changing connectivity.
        normals = all(a[k] == b[k] for k in
                      ("custom_normals", "custom_normals_sha256", "corner_normals_sha256"))
        primary = a["primary_uv"]
        same_uv = (primary == b["primary_uv"] and
                   a["uv_sha256"].get(primary) == b["uv_sha256"].get(primary))
        entry = dict(before=source, after=target, topology_same=topology, normals_same=normals,
                     primary_uv_same=same_uv, transform_same=a["matrix_world"] == b["matrix_world"])
        results.append(entry)
        if not topology:
            errors.append(f"{source}: topology or order changed; skipped vertex comparison")
            continue
        if not same_uv:
            errors.append(f"{source}: render UV changed")
        if not entry["transform_same"]:
            errors.append(f"{source}: world transform changed")
        entry.update(displacement(old[source], new[target], box))
        if entry.get("outside_count"):
            errors.append(f"{source}: {entry['outside_count']} moved vertices outside bounds")
        if limit is not None and entry["max_mm"] > limit:
            errors.append(f"{source}: {entry['max_mm']:.9g} mm exceeds {limit} mm")

    if all(row["topology_same"] for row in results):
        report["moved_vertices"] = sum(row["moved_vertices"] for row in results)
        report["max_mm"] = max(row["max_mm"] for row in results)
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--before", required=True, type=Path)
    parser.add_argument("--after", required=True, type=Path)
    parser.add_argument("--bounds-mm", type=float, nargs=6,
                        metavar=("XMIN", "YMIN", "ZMIN", "XMAX", "YMAX", "ZMAX"))
    parser.add_argument("--max-mm", type=float)
    parser.add_argument("--texture-pair", nargs=2, metavar=("OLD_IMAGE", "NEW_IMAGE"),
                        action="append", default=[])
    parser.add_argument("--coverage", metavar="NEW_IMAGE", action="append", default=[])
    run(parser, compare)
