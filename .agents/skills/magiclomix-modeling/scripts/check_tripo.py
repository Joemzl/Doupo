"""Read-only checks for one Doupo MagicLomix Tripo H3.5 four-view manifest."""
import argparse
import hashlib
import json
import re
import struct
from pathlib import Path

PORTS = {"main_view", "back_view", "left_view", "right_view"}
MODEL = "tripo-3d-3.5"


def require(condition, problem):
    if not condition:
        raise ValueError(problem)


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def unique(pairs):
    obj = dict(pairs)
    require(len(obj) == len(pairs), "Duplicate key or node")
    return obj


def read(path):
    return json.loads(path.read_bytes().decode("utf-8-sig"), object_pairs_hook=unique)


def inside(base, relative):
    # Both the manifest and workshop records contain relative paths.
    require(relative and not Path(relative).anchor and ":" not in relative and
            ".." not in Path(relative).parts, "Invalid relative path")
    path = (base / relative).resolve(strict=True)
    require(path.is_relative_to(base.resolve()), "Path escaped its directory")
    return path


def check_glb(path, revision):
    require(digest(path) == revision.lower(), "GLB hash mismatch")
    with path.open("rb") as f:
        magic, version, length, size, tag = struct.unpack("<4sIII4s", f.read(20))
        require((magic, version, length, tag) == (b"glTF", 2, path.stat().st_size, b"JSON"),
                "Bad GLB header")
        require(0 < size < length - 20, "Bad JSON chunk")
        model = json.loads(f.read(size))
        binary, tag = struct.unpack("<I4s", f.read(8))
        require(tag == b"BIN\0" and binary > 0 and length == 28 + size + binary, "Bad BIN chunk")
    require(model.get("meshes") and len(model["buffers"]) == 1, "Missing mesh or buffer")
    require(not any("uri" in entry for entry in model["buffers"] + model.get("images", [])),
            "GLB references external data")


def verify_inputs(spec, nodes, links, history):
    """Compare the source of each port instead of assuming array or filename order."""
    target = spec["node"]
    by_id = unique([(n["node_id" if history else "id"], n) for n in nodes])
    kind = "capability_id" if history else "typeId"
    params = "parameters" if history else "params"
    require(len(by_id) == 5 and by_id[target][kind] == "gen3d.image_to_high", "Wrong graph")
    require(by_id[target][params]["model"] == MODEL, "Wrong Tripo model")
    if history:
        edges = [(e["target_port"], e["node_id"]) for e in by_id[target]["input_bindings"]
                 if e["source_port"] == "out"]
        require(len(by_id[target]["input_bindings"]) == 4, "Wrong binding count")
    else:
        require(len(links) == 4, "Wrong edge count")
        edges = [(e["to"]["portId"], e["from"]["nodeId"]) for e in links
                 if e["to"]["nodeId"] == target and e["from"]["portId"] == "out"]
    ports = unique(edges)
    require(set(ports) == PORTS and len(set(ports.values())) == 4, "Wrong view bindings")
    for port, ref in ports.items():
        view = spec["views"][port]
        require(by_id[ref][kind] == "input.image", "Expected direct image input")
        image = by_id[ref][params]
        require(image["relative_path" if history else "path"] == view["asset"] and
                image["revision" if history else "sha256"].lower() == view["sha256"].lower(), port)


def check(manifest, studio, mode, run):
    spec = read(manifest)
    flow, node = spec["flow"], spec["node"]
    require(re.fullmatch(r"Doupo_[A-Za-z0-9_]+", flow) and node and spec["model"] == MODEL,
            "Check flow, node and H3.5 model")
    require(re.fullmatch("[0-9a-fA-F]{64}", spec["recipe_sha256"]), "Invalid recipe digest")
    views = spec["views"]
    require(set(views) == PORTS and len({v["asset"] for v in views.values()}) == 4 and
            len({v["file"] for v in views.values()}) == 4,
            "Expected four distinct imported views")
    for port, view in views.items():
        path = inside(manifest.parent, view["file"])
        require(digest(path) == view["sha256"].lower(), "Project input changed: " + port)
    result = dict(check=mode, flow=flow, node=node, model=MODEL, views=4)
    prior = spec.get("output") or {}
    if mode == "local":
        check_glb(inside(manifest.parent, prior["file"]), prior["sha256"])
        return dict(result, glb_sha256=prior["sha256"], recorded_run=prior["run_id"])
    studio = studio.resolve(strict=True)
    assets = studio / "assets"
    folder = inside(studio, "workflows/" + flow)
    if mode == "preflight":
        recipe = inside(folder, flow + ".artflow.json")
        fingerprint = digest(recipe)
        require(fingerprint == spec["recipe_sha256"].lower(), "Recipe changed")
        data = read(recipe)
        require(data["flow_id"] == flow, "Wrong canvas")
        # Compare lexically. Never resolve or follow a path supplied by the recipe.
        require(isinstance(data.get("asset_root"), str) and Path(data["asset_root"]) == assets,
                "Canvas asset_root must match the selected studio/assets")
        require(assets.resolve(strict=True) == assets, "Redirected asset directory")
        require(len({v["sha256"].lower() for v in views.values()}) > 1,
                "All four views have identical content")
        verify_inputs(spec, data["bp"]["nodes"], data["bp"]["edges"], False)
        for port, view in views.items():
            require(view["asset"].startswith("imported/") and
                    digest(inside(assets, view["asset"])) == view["sha256"].lower(),
                    "Workshop input changed: " + port)
        require(not prior and not any((folder / part).exists() and any((folder / part).iterdir())
                                     for part in ("runs", "tasks")), "Existing job. Check history.")
        pending = Path(__file__).resolve().parents[4] / "Saved/ART12" / (flow + ".pending")
        require(not pending.exists(), "Pending submission. Check history.")
        return dict(result, recipe_sha256=fingerprint, billing="not_checked")

    require(re.fullmatch(r"[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}", run), "Run UUID required")
    require(not prior or prior["run_id"] == run, "Run does not match archived output")
    record = inside(folder, "runs/" + run + ".json")
    receipt_hash = digest(record)
    if "receipt_sha256" in prior:
        require(receipt_hash == prior["receipt_sha256"].lower(), "Archived receipt changed")
    data = read(record)
    require((data["flow_id"], data["run_id"], data["target_node_id"]) == (flow, run, node),
            "Wrong receipt identity")
    verify_inputs(spec, data["plan"], None, True)

    def target(section):
        hits = [v for v in data[section] if v["node_id"] == node]
        require(len(hits) == 1, "Missing or ambiguous " + section)
        return hits[0]

    local, cloud = target("node_states"), target("cloud_jobs")
    require(data["ok"] is True and data["execution_state"] == "finished" and
            local["state"] == cloud["status"] == "succeeded", "Run incomplete or unsuccessful")
    unverified = []
    for key in ("request_id", "job_id"):
        ids = (local.get(key), cloud.get(key))
        if any(value is None or not str(value).strip() for value in ids):
            unverified.append(key)
        else:
            require(isinstance(ids[0], str) and ids[0] == ids[1], "Mismatched " + key)
    receipt = target("receipts")
    if "reused" in prior:
        require(receipt.get("reused") is prior["reused"], "Inconsistent reuse flag")
    out = receipt["output"]
    rel = out["relative_path"]
    require(re.fullmatch(r"ai-generated/[0-9a-f]{64}/(?:original|consumer)\.glb", rel),
            "Invalid GLB location")
    require(not prior or out["revision"].lower() == prior["sha256"].lower(), "Wrong output")
    check_glb(inside(assets, rel), out["revision"])
    require(digest(record) == receipt_hash, "Receipt changed during check")
    settlement = (cloud.get("settlement") or {}).get("state") or "unknown"
    return dict(result, run_id=run, receipt_sha256=receipt_hash, reused=receipt.get("reused"),
                job_link="unverified" if unverified else "verified", unverified_ids=unverified,
                settlement="unknown" if unverified else settlement,
                observed_original_request=None if unverified else cloud.get("observed_original_request"),
                glb=rel, glb_sha256=out["revision"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("--studio", type=Path, default=Path.home() / ".magiclomix/studio/artstudio")
    flags = parser.add_mutually_exclusive_group(required=True)
    flags.add_argument("--local", action="store_true", help="Only check archived project files")
    flags.add_argument("--preflight", action="store_true", help="Check a fresh canvas without submitting")
    flags.add_argument("--run", metavar="UUID", help="Locate and verify one existing output")
    args = parser.parse_args()
    mode = "local" if args.local else "preflight" if args.preflight else "receipt"
    try:
        report = check(args.manifest.resolve(strict=True), args.studio, mode, args.run)
    except (ValueError, OSError, RuntimeError, KeyError, TypeError, AttributeError, struct.error) as e:
        parser.exit(1, f"Check failed: {e}\n")
    print(json.dumps(report))
