"""Offline checks of four-view preflight and receipt matching, with in-memory examples."""
import runpy
import unittest
from pathlib import Path
from unittest.mock import patch

SCRIPT = Path(__file__).resolve().with_name("check_tripo.py")
MODULE = runpy.run_path(str(SCRIPT))
CHECK = MODULE["check"]
ROOT = SCRIPT.parent / "synthetic"
STUDIO = ROOT / "studio"
ASSETS = STUDIO / "assets"
FLOW = "Doupo_TestOnly"
FOLDER = STUDIO / "workflows" / FLOW
MANIFEST = ROOT / "manifest.json"
RECIPE = FOLDER / (FLOW + ".artflow.json")
RUN = "00000000-0000-0000-0000-000000000000"
RECORD = FOLDER / "runs" / (RUN + ".json")
MODEL = "tripo-3d-3.5"
NODE = "target"


class OfflineTest(unittest.TestCase):
    def setUp(self):
        views, sources, bindings, history, edges = {}, [], [], [], []
        self.hashes = {RECIPE: "f" * 64, RECORD: "e" * 64}
        for i, port in enumerate(sorted(MODULE["PORTS"])):
            file = port + ".png"
            asset, sha = "imported/" + file, str(i) * 64
            views[port] = dict(file=file, asset=asset, sha256=sha)
            self.hashes[ROOT / file] = self.hashes[ASSETS / asset] = sha
            sources.append(dict(id=port, typeId="input.image", params=dict(path=asset, sha256=sha)))
            history.append(dict(node_id=port, capability_id="input.image",
                                parameters=dict(relative_path=asset, revision=sha)))
            bindings.append(dict(node_id=port, target_port=port, source_port="out"))
            edges.append({"from": dict(nodeId=port, portId="out"), "to": dict(nodeId=NODE, portId=port)})
        sources.append(dict(id=NODE, typeId="gen3d.image_to_high", params=dict(model=MODEL)))
        history.append(dict(node_id=NODE, capability_id="gen3d.image_to_high",
                            input_bindings=bindings, parameters=dict(model=MODEL)))
        self.local = dict(node_id=NODE, request_id="req", job_id="job", state="succeeded")
        self.cloud = dict(node_id=NODE, request_id="req", job_id="job", status="succeeded",
                          observed_original_request=True, settlement=dict(state="test_only"))
        output = dict(relative_path="ai-generated/" + "c" * 64 + "/original.glb", revision="d" * 64)
        self.hashes[ASSETS / output["relative_path"]] = output["revision"]
        self.spec = dict(flow=FLOW, node=NODE, views=views, model=MODEL, recipe_sha256=self.hashes[RECIPE])
        self.recipe = dict(flow_id=FLOW, asset_root=str(ASSETS), bp=dict(nodes=sources, edges=edges))
        self.record = dict(run_id=RUN, target_node_id=NODE, flow_id=FLOW, ok=True, execution_state="finished",
                           plan=history, node_states=[self.local], cloud_jobs=[self.cloud],
                           receipts=[dict(node_id=NODE, output=output, reused=True)])

    def check(self, mode, history=None):
        directories = {} if history is None else {FOLDER / history: [FOLDER / history / "old.json"]}
        records = {MANIFEST: self.spec, RECIPE: self.recipe, RECORD: self.record}
        allowed = {ROOT, SCRIPT, STUDIO, ASSETS, FOLDER, *self.hashes}

        def resolve(path, strict=False):
            if path not in allowed:
                raise AssertionError("Resolved an unknown path")
            return path

        with (
            patch.dict(CHECK.__globals__, read=records.__getitem__, digest=self.hashes.__getitem__,
                       check_glb=lambda path, revision: self.assertEqual(self.hashes[path], revision)),
            patch.object(Path, "resolve", resolve),
            patch.object(Path, "exists", lambda path: path in directories),
            patch.object(Path, "iterdir", lambda path: iter(directories[path])),
        ):
            return CHECK(MANIFEST, STUDIO, mode, RUN)

    def test_new_canvas(self):
        self.assertEqual(self.check("preflight")["billing"], "not_checked")

    def test_existing_history_blocks_submission(self):
        for folder in ("runs", "tasks"):
            with self.subTest(folder=folder), self.assertRaisesRegex(ValueError, "Existing job"):
                self.check("preflight", history=folder)

    def test_wrong_root(self):
        for wrong in (str(ROOT / "other"), str(STUDIO / "elsewhere"), "assets", None):
            with self.subTest(wrong=wrong), self.assertRaisesRegex(ValueError, "asset_root"):
                self.recipe["asset_root"] = wrong
                self.check("preflight")

    def set_image(self, port, sha):
        view = self.spec["views"][port]
        view["sha256"] = sha
        self.hashes[ROOT / view["file"]] = self.hashes[ASSETS / view["asset"]] = sha
        next(n for n in self.recipe["bp"]["nodes"] if n["id"] == port)["params"]["sha256"] = sha

    def test_same_images(self):
        for port in self.spec["views"]:
            self.set_image(port, "a" * 64)
        with self.assertRaisesRegex(ValueError, "identical content"):
            self.check("preflight")

    def test_symmetry(self):
        self.set_image("left_view", self.spec["views"]["right_view"]["sha256"])
        self.assertEqual(self.check("preflight")["views"], 4)

    def test_job_link(self):
        result = self.check("receipt")
        self.assertEqual(result["job_link"], "verified")
        self.assertEqual(result["settlement"], "test_only")

    def test_job_conflicts(self):
        for key in ("job_id", "request_id"):
            with self.subTest(key=key), patch.dict(self.cloud, {key: "other"}):
                with self.assertRaisesRegex(ValueError, "Mismatched " + key):
                    self.check("receipt")

    def test_incomplete_job(self):
        for key in ("job_id", "request_id"):
            for side in (self.local, self.cloud):
                with self.subTest(key=key), patch.dict(side):
                    del side[key]
                    result = self.check("receipt")
                    self.assertEqual(result["job_link"], "unverified")
                    self.assertEqual(result["unverified_ids"], [key])
                    self.assertEqual(result["settlement"], "unknown")
                    self.assertIsNone(result["observed_original_request"])

    def test_partial_conflict(self):
        del self.local["request_id"]
        self.cloud["job_id"] = "other"
        with self.assertRaisesRegex(ValueError, "Mismatched job_id"):
            self.check("receipt")


if __name__ == "__main__":
    unittest.main(verbosity=2)
