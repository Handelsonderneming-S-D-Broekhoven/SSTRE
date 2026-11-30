# SPDX-FileCopyrightText: 2026 Handelsonderneming S.D. Broekhoven, trading as ITEagle Europe
# SPDX-License-Identifier: GPL-3.0-only
"""REG2 unit tests: synthetic data only, no game, no GPU. Run from tests/regression:
    python -m unittest discover -s reg2/tests -t . -v
numpy/Pillow tests are skipped when the packages are missing."""
from __future__ import annotations

import hashlib
import json
import os
import random
import tempfile
import unittest
from pathlib import Path

from reg2 import adapters, refs, results, sequence, stages, thresholds, worker
from reg2.common import has_error, validate, write_json
from reg2.thresholds import PerfCell

try:
    import numpy as np
    from PIL import Image
    from reg2 import imgcmp
    HAVE_IMG = True
except ImportError:
    HAVE_IMG = False

EX = Path(__file__).resolve().parent.parent / "examples"


def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


class RefTests(unittest.TestCase):
    def setUp(self):
        self.t = Path(tempfile.mkdtemp(prefix="reg2-ref-"))
        self.src = self.t / "ref-src"
        self.files = {"a.bin": b"alpha" * 100, "TFE/Bin/Engine.dll": b"E" * 50, "TSE/x.gro": b"g" * 10}
        lines = []
        for rel, data in self.files.items():
            p = self.src / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(data)
            lines.append(f"{sha(data)} *./{rel}")
        self.listing = self.t / "accepted.sha256"
        self.listing.write_text("\n".join(lines) + "\n")
        os.environ["SSTRE_REG2_PROTECTED"] = str(self.src)

    def tearDown(self):
        os.environ.pop("SSTRE_REG2_PROTECTED", None)

    def test_snapshot_schema_and_quick_verify(self):
        m = refs.snapshot(self.listing, self.src, "ref-test", "0.0.1", 1, mutable_globs=["Temp/**"])
        self.assertEqual(m["file_count"], 3)
        self.assertFalse(has_error(validate(m, "reference-manifest.schema.json")))
        self.assertTrue(refs.verify_tree(m, self.src, "quick")["ok"])
        self.assertTrue(refs.verify_tree(m, self.src, "full")["ok"])

    def test_copy_refuses_when_protected_root_not_configured(self):
        m = refs.snapshot(self.listing, self.src, "ref-test", "0.0.1")
        os.environ.pop("SSTRE_REG2_PROTECTED", None)
        with self.assertRaises(refs.NotConfigured):
            refs.copy_tree(m, self.t / "other-src", self.t / "dst")

    def test_copy_refuses_protected_destination_and_nesting(self):
        m = refs.snapshot(self.listing, self.src, "ref-test", "0.0.1")
        with self.assertRaises(refs.RefusedCopy):
            refs.copy_tree(m, self.src, self.src / "copy")
        os.environ["SSTRE_REG2_PROTECTED"] = str(self.t / "elsewhere")
        with self.assertRaises(refs.RefusedCopy):
            refs.copy_tree(m, self.src, self.src / "inside")          # nested in the source

    def test_copy_verify_detects_corruption_and_extra_mutable(self):
        os.environ["SSTRE_REG2_PROTECTED"] = str(self.src)
        m = refs.snapshot(self.listing, self.src, "ref-test", "0.0.1", mutable_globs=["Temp/**", "**/PersistentSymbols.ini"])
        dst = self.t / "rt"
        r = refs.copy_tree(m, self.src, dst)
        self.assertTrue(r["ok"] and r["copied"] == 3)
        (dst / "Temp").mkdir()
        (dst / "Temp" / "log.txt").write_text("x")                     # mutable: not an 'extra'
        self.assertEqual(refs.verify_tree(m, dst, "full")["extra_count"], 0)
        (dst / "TFE/Bin/Engine.dll").write_bytes(b"X" * 50)           # same size, different content
        self.assertTrue(refs.verify_tree(m, dst, "quick")["ok"])      # quick cannot see it ...
        v = refs.verify_tree(m, dst, "full")                          # ... full can
        self.assertFalse(v["ok"])
        self.assertEqual(v["mismatched_count"], 1)

    def test_copy_aborts_when_source_drifted(self):
        m = refs.snapshot(self.listing, self.src, "ref-test", "0.0.1")
        (self.src / "a.bin").write_bytes(b"alpha" * 99 + b"beta!")      # same size, drifted content
        os.environ["SSTRE_REG2_PROTECTED"] = str(self.t / "elsewhere")
        with self.assertRaises(refs.RefusedCopy):
            refs.copy_tree(m, self.src, self.t / "rt2")

    def test_prefix_subset_copy(self):
        m = refs.snapshot(self.listing, self.src, "ref-test", "0.0.1")
        os.environ["SSTRE_REG2_PROTECTED"] = str(self.t / "elsewhere")
        dst = self.t / "tfe"
        r = refs.copy_tree(m, self.src, dst, only_prefix="TFE/", strip_prefix="TFE/")
        self.assertTrue(r["ok"] and (dst / "Bin" / "Engine.dll").is_file() and not (dst / "a.bin").exists())

    def test_manifest_versions_are_immutable(self):
        m = refs.snapshot(self.listing, self.src, "ref-test", "0.0.1")
        p = self.t / "m.json"
        refs.save_manifest(m, p)
        with self.assertRaises(FileExistsError):
            refs.save_manifest(m, p)

    def test_listing_rejects_unsafe_paths(self):
        with self.assertRaises(ValueError):
            refs.parse_listing(sha(b"x") + " *./../evil")


class ThresholdTests(unittest.TestCase):
    @staticmethod
    def cell(vals, **kw):
        base = dict(warmup_discarded=1, identity={"mode": "N", "profile_sha256": "p1", "driver": "d1", "client": "2560x1440"})
        base.update(kw)
        return PerfCell(vals, **base)

    def test_threshold_formula_matches_adr(self):
        s = thresholds.cell_stats([100, 101, 99, 100, 100])
        thr = thresholds.regression_threshold(s)
        self.assertAlmostEqual(thr, max(0.01, 3 * s["cv"], 3 * s["mad_rel"]))
        self.assertGreaterEqual(thr, 0.01)

    def test_no_change_passes(self):
        r = thresholds.compare_perf(self.cell([100, 101, 99, 100, 100]), self.cell([100, 100.5, 99.5, 100, 100.2]))
        self.assertEqual(r["status"], "pass")

    def test_clear_regression_is_flagged_firm_not_failed(self):
        r = thresholds.compare_perf(self.cell([100, 101, 99, 100, 100]), self.cell([80, 81, 79, 80, 80]))
        self.assertEqual(r["status"], "flagged")
        self.assertEqual(r["confidence"], "firm")
        self.assertFalse(r["needs_confirmation"])

    def test_marginal_regression_needs_confirmation(self):
        r = thresholds.compare_perf(self.cell([100, 101, 99, 100, 100]), self.cell([97.2, 97.5, 96.9, 97.4, 97.1]))
        self.assertEqual(r["status"], "flagged")
        self.assertEqual(r["confidence"], "marginal")
        self.assertTrue(r["needs_confirmation"])

    def test_provisional_with_three_runs(self):
        r = thresholds.compare_perf(self.cell([100, 101, 99, 100, 100]), self.cell([80, 81, 79]))
        self.assertEqual((r["status"], r["confidence"]), ("flagged", "provisional"))
        self.assertTrue(r["needs_confirmation"])

    def test_improvement_is_a_pass(self):
        r = thresholds.compare_perf(self.cell([100, 101, 99, 100, 100]), self.cell([120, 121, 119, 120, 120]))
        self.assertEqual(r["status"], "pass")
        self.assertIn("improved", r["note"])

    def test_lower_is_better_metric(self):
        r = thresholds.compare_perf(self.cell([10, 10.1, 9.9, 10, 10]), self.cell([13, 13.1, 12.9, 13, 13]), higher_is_better=False, metric="p99_ms")
        self.assertEqual(r["status"], "flagged")

    def test_inconclusive_cases_never_flag(self):
        good = self.cell([100, 101, 99, 100, 100])
        cases = {
            "INSUFFICIENT-RUNS": self.cell([80, 81]),
            "UNSTABLE-CANDIDATE": self.cell([80, 95, 70, 100, 85]),
            "NO-WARMUP": self.cell([80, 81, 79, 80, 80], warmup_discarded=0),
            "DRIVER-DIFF": self.cell([80, 81, 79, 80, 80], identity={"mode": "N", "profile_sha256": "p1", "driver": "d2", "client": "2560x1440"}),
            "IDENT-MISMATCH-PROFILE-SHA256": self.cell([80, 81, 79, 80, 80], identity={"mode": "N", "profile_sha256": "p2", "driver": "d1", "client": "2560x1440"}),
            "IDENT-MISMATCH-CLIENT": self.cell([80, 81, 79, 80, 80], identity={"mode": "N", "profile_sha256": "p1", "driver": "d1", "client": "2560x1415"}),
            "HIGH-INVALID-SHARE": self.cell([80, 81, 79, 80, 80], invalid_runs=5),
        }
        for code, cand in cases.items():
            r = thresholds.compare_perf(good, cand)
            self.assertEqual(r["status"], "inconclusive", code)
            self.assertIn(code, r["reasons"], code)

    def test_unstable_baseline(self):
        r = thresholds.compare_perf(self.cell([60, 100, 80, 120, 70]), self.cell([100, 101, 99, 100, 100]))
        self.assertEqual(r["status"], "inconclusive")
        self.assertIn("UNSTABLE-BASELINE", r["reasons"])

    def test_cross_driver_allowed_is_labelled(self):
        c2 = self.cell([80, 81, 79, 80, 80], identity={"mode": "N", "profile_sha256": "p1", "driver": "d2", "client": "2560x1440"})
        r = thresholds.compare_perf(self.cell([100, 101, 99, 100, 100]), c2, allow_driver_diff=True)
        self.assertEqual(r["status"], "flagged")
        self.assertIn("CROSS-DRIVER", r["reasons"])

    def test_false_flag_rate_on_pure_noise(self):
        """Same distribution on both sides must almost never flag (estimate of the real false-flag rate)."""
        rnd = random.Random(7)
        n, flags = 600, 0
        for _ in range(n):
            a = [rnd.gauss(100, 1.0) for _ in range(5)]
            b = [rnd.gauss(100, 1.0) for _ in range(5)]
            r = thresholds.compare_perf(self.cell(a), self.cell(b))
            flags += r["status"] == "flagged"
        self.assertLess(flags / n, 0.02)

    def test_noise_floor_and_image_eval(self):
        self.assertEqual(thresholds.noise_floor([0.01, 0.03, 0.02]), 0.03)
        self.assertIsNone(thresholds.noise_floor([]))
        gross = thresholds.eval_image_metrics({"one_minus_ssim": 0.5}, {})
        self.assertEqual((gross["status"], gross["confidence"]), ("flagged", "provisional"))   # far beyond any plausible noise
        self.assertTrue(gross["needs_confirmation"])
        inc = thresholds.eval_image_metrics({"one_minus_ssim": 0.05}, {})
        self.assertEqual((inc["status"], inc["reasons"]), ("inconclusive", ["NO-NOISE-FLOOR"]))
        self.assertEqual(thresholds.eval_image_metrics({"one_minus_ssim": 0.001}, {})["status"], "pass")
        ok = thresholds.eval_image_metrics({"one_minus_ssim": 0.03}, {"one_minus_ssim": 0.02})   # 0.03 < max(0.02, 2*0.02)
        self.assertEqual(ok["status"], "pass")
        hi = thresholds.eval_image_metrics({"one_minus_ssim": 0.05}, {"one_minus_ssim": 0.02})
        self.assertEqual(hi["status"], "flagged")


class ResultTests(unittest.TestCase):
    def test_only_assertions_can_fail(self):
        d = results.new_result("t-run-1", "reg2-cli", {"build_label": "x"})
        with self.assertRaises(ValueError):
            results.add_cell(d, "c", "heuristic", "fail")

    def test_exit_ordering_and_schema(self):
        d = results.new_result("t-run-2", "reg2-cli", {"build_label": "x"})
        results.add_cell(d, "a", "assertion", "pass")
        results.add_cell(d, "b", "heuristic", "inconclusive", ["NO-NOISE-FLOOR"])
        results.finalize(d)
        self.assertEqual((d["summary"]["exit"], results.exit_code(d)), ("inconclusive", 4))
        results.add_cell(d, "c", "measurement", "flagged", ["REGRESSION-BEYOND-THRESHOLD"])
        self.assertEqual(results.finalize(d)["summary"]["exit"], "flagged")
        results.add_cell(d, "e", "assertion", "fail", ["UNEXPECTED-FAIL"])
        self.assertEqual(results.exit_code(results.finalize(d)), 1)
        self.assertFalse(has_error(validate(d, "run-result.schema.json")))

    def test_reg_adapter(self):
        rows = [
            {"test": "REG-LOAD-001", "cell": "tse-rt", "class": "assertion", "state": "active", "verdict": "pass", "expected": "pass",
             "outcome": "as-expected", "reasons": [], "evidence": "x.log", "label": "p41", "facts": {"lock_ok": True, "persist_leak": False, "engine_md5": "89A307C49651F75DFE792C7CE6331768", "alive_after_load_s": 15.2, "elapsed_s": 60.1, "exit_code": 0}},
            {"test": "REG-LOAD-001", "cell": "tsec-rt", "class": "assertion", "state": "active", "verdict": "fail", "expected": "fail",
             "outcome": "as-expected (known defect RDF-026 detected)", "reasons": ["exit 0xC0000005"], "evidence": "", "label": "p41", "facts": {"lock_ok": True, "persist_leak": False, "engine_md5": "89A307C49651F75DFE792C7CE6331768"}},
            {"test": "REG-LOAD-001", "cell": "tse-vk", "class": "assertion", "state": "active", "verdict": "invalid", "expected": "pass",
             "outcome": "INVALID", "reasons": ["INV-NO-HEARTBEAT: scripted quicksave missing"], "evidence": "", "label": "p41", "facts": {"lock_ok": True, "persist_leak": False}},
            {"test": "REG-SKY-009", "cell": "", "class": "heuristic", "state": "active", "verdict": "fail", "expected": "pass", "outcome": "UNEXPECTED",
             "reasons": ["luma over"], "evidence": "", "label": "p41", "facts": None},
        ]
        with tempfile.TemporaryDirectory() as t:
            p = Path(t) / "results.json"
            p.write_text("\ufeff" + json.dumps(rows), encoding="utf-8")
            d = adapters.reg_results_to_run_result(p, "reg-test-1")
        by = {c["id"]: c for c in d["cells"]}
        self.assertEqual(by["REG-LOAD-001/tse-rt"]["status"], "pass")
        self.assertEqual(by["REG-LOAD-001/tsec-rt"]["status"], "pass")        # expected failure of a known defect = detector works
        self.assertEqual(by["REG-LOAD-001/tse-vk"]["status"], "inconclusive")
        self.assertEqual(by["REG-LOAD-001/tse-vk"]["reasons"], ["INV-NO-HEARTBEAT"])
        self.assertEqual(by["REG-SKY-009"]["status"], "flagged")               # advisory heuristic never fails
        self.assertEqual(d["summary"]["exit"], "flagged")
        self.assertFalse(has_error(validate(d, "run-result.schema.json")), validate(d, "run-result.schema.json"))

    def test_perf1_adapter(self):
        def run(i, v, valid=True, warm=False):
            return {"run": f"run-{i:02d}", "warmup": warm, "valid": valid, "mean_fps": v}
        cell = {"label": "tfe-d2-N", "mode": "N", "profile": "High-v1", "profile_sha256": "ab" * 32, "n_valid": 5, "n_invalid": 1,
                "cv_fps": 0.01, "unstable": False, "client_sizes": ["2560x1440"], "medians": {"mean_fps": 68.3, "p99_ms": 21.4},
                "runs": [run(0, 60, warm=True)] + [run(i, 68 + i * 0.1) for i in range(1, 6)] + [run(9, 10, valid=False)]}
        pc = adapters.perf1_cell_to_perfcell(cell)
        self.assertEqual((len(pc.values), pc.invalid_runs, pc.warmup_discarded), (5, 1, 1))
        with tempfile.TemporaryDirectory() as t:
            p = Path(t) / "s.json"
            write_json(p, {"cells": [cell]})
            d = adapters.perf1_cells_to_run_result(p, "perf1-test-1", "p41")
        self.assertFalse(has_error(validate(d, "run-result.schema.json")), validate(d, "run-result.schema.json"))
        self.assertEqual(d["cells"][0]["status"], "pass")
        self.assertEqual(d["environment"]["profile"]["name"], "High-v1")


class StageTests(unittest.TestCase):
    def kinds(self, plan, stage):
        return [e["check"] for e in plan["checks"] if e["stage"] == stage]

    def test_docs_only_change_is_static_only(self):
        p = stages.plan(["docs/research/RD-014-lights.md", "tests/regression/reg2/thresholds.py", ".github/workflows/x.yml"])
        self.assertEqual({e["stage"] for e in p["checks"]}, {"S0"})
        self.assertEqual(p["estimated_gpu_minutes"], 0)

    def test_runtime_change_adds_smoke_only(self):
        p = stages.plan(["Engine/Raytracing/RT_Light.cpp"], "change")
        self.assertEqual(self.kinds(p, "S1"), ["REG-LOAD-001", "REG-CRASH-001"])
        self.assertEqual(self.kinds(p, "S2"), [])

    def test_merge_targets_by_area(self):
        p = stages.plan(["SeriousSam/MenuLayout.cpp"], "merge")
        self.assertEqual(self.kinds(p, "S2"), ["IMG-SEQ:ui-resolutions"])
        p = stages.plan(["Engine/Raytracing/RT_Light.cpp"], "merge")
        self.assertIn("PERF-CELLS:light-heavy", self.kinds(p, "S2"))
        self.assertNotIn("IMG-SEQ:ui-resolutions", self.kinds(p, "S2"))

    def test_unknown_code_gets_smoke_but_not_s2(self):
        p = stages.plan(["Foo/Whatever.cpp"], "merge")
        self.assertTrue(p["unclassified_code"])
        self.assertEqual(self.kinds(p, "S2"), [])
        self.assertTrue(self.kinds(p, "S1"))

    def test_release_is_everything(self):
        p = stages.plan([], "release")
        self.assertTrue(self.kinds(p, "S3"))

    def test_ledger_reuse_ignores_inconclusive(self):
        with tempfile.TemporaryDirectory() as t:
            lp = Path(t) / "runs.jsonl"
            lp.write_text("\n".join(json.dumps(o) for o in [
                {"id": "A", "revision": "m01/x@abc1234", "config": "REG|REG-LOAD-001|tse-rt", "result": "pass"},
                {"id": "B", "revision": "m01/x@abc1234", "config": "REG|REG-CRASH-001|tse-vk", "result": "inconclusive"}]) + "\n")
            p = stages.plan(["Engine/Raytracing/RT_Light.cpp"], "change", "abc1234", lp)
        by = {e["check"]: e for e in p["checks"]}
        self.assertEqual(by["REG-LOAD-001"]["reuse_candidate"], "A")
        self.assertIsNone(by["REG-CRASH-001"]["reuse_candidate"])


class SequenceTests(unittest.TestCase):
    def test_examples_validate_and_compile(self):
        for f in EX.glob("*.sequence.json"):
            s = sequence.load_sequence(f)
            c = sequence.compile_sequence(s)
            self.assertTrue(c["script"][-1].startswith('{"op":"stop"'))
            for ln in c["script"]:
                json.loads(ln)
            self.assertTrue(all(x["script_t"] >= s["warmup_s"] for x in c["schedule"]))

    def test_semantics_rejected(self):
        s = sequence.load_sequence(EX / "static-camera-temporal.sequence.json")
        bad = json.loads(json.dumps(s))
        bad["captures"][0]["at_mark"] = "nope"
        with self.assertRaises(ValueError):
            sequence.check_semantics(bad)
        bad = json.loads(json.dumps(s))
        bad["warmup_s"] = 30
        with self.assertRaises(ValueError):
            sequence.check_semantics(bad)
        bad = json.loads(json.dumps(s))
        bad["steps"].insert(0, {"op": "turn", "yaw": 10})
        with self.assertRaises(ValueError):
            sequence.check_semantics(bad)

    def test_schema_rejects_unlisted_ops_and_paths(self):
        s = json.loads((EX / "static-camera-temporal.sequence.json").read_text())
        s["steps"].append({"op": "exec", "cmd": "calc"})
        self.assertTrue(has_error(validate(s, "sequence.schema.json")))

    def test_determinism(self):
        def log(path, pos, h):
            path.write_text("\n".join(json.dumps(o) for o in [
                {"ev": "start"}, {"ev": "mark", "id": "m0", "pos": pos, "rot": [0, 0, 0], "view_h": h}, {"ev": "done"}]))
        with tempfile.TemporaryDirectory() as t:
            a, b, c = (Path(t) / n for n in "abc")
            log(a, [1, 2, 3], 10.0); log(b, [1, 2, 3], 10.0005); log(c, [1, 2.5, 3], 10.0)
            self.assertEqual(sequence.check_determinism(a, b)["status"], "pass")
            r = sequence.check_determinism(a, c)
            self.assertEqual((r["status"], r["reasons"]), ("inconclusive", ["REPLAY-DIVERGENCE"]))


@unittest.skipUnless(HAVE_IMG, "numpy/Pillow not installed")
class ImageTests(unittest.TestCase):
    @staticmethod
    def scene(seed=1, h=96, w=128):
        rnd = np.random.RandomState(seed)
        base = np.linspace(40, 200, w)[None, :, None].repeat(h, 0).repeat(3, 2)
        return np.clip(base + rnd.randn(h, w, 3) * 3, 0, 255).astype(np.uint8)

    def test_identical_images(self):
        a = self.scene()
        m = imgcmp.compare_images(a, a)
        self.assertAlmostEqual(m["one_minus_ssim"], 0.0, places=9)
        self.assertEqual(m["pct_pixels_changed"], 0.0)
        self.assertEqual(m["region_luma_ev_max"], 0.0)

    def test_exposure_shift_is_measured_in_ev(self):
        a = self.scene()
        lin = imgcmp.srgb_to_linear(a) * 2.0                          # +1 EV in linear light
        b = (np.clip(np.where(lin <= 0.0031308, lin * 12.92, 1.055 * np.power(np.minimum(lin, 1.0), 1 / 2.4) - 0.055), 0, 1) * 255).round().astype(np.uint8)
        m = imgcmp.compare_images(a, b)
        self.assertGreater(m["global_luma_ev"], 0.7)                  # clipping at 1.0 reduces the shift, the sign and magnitude hold
        self.assertGreater(m["global_luma_ev_signed"], 0)

    def test_local_change_is_seen_in_region_grid(self):
        a = self.scene()
        b = a.copy()
        b[:24, :32] = 255 - b[:24, :32] // 2
        m = imgcmp.compare_images(a, b)
        self.assertGreater(m["region_luma_ev_max"], 0.3)
        self.assertGreater(m["ssim_region_min_loss"], 0.1)
        m2 = imgcmp.compare_images(a, b, ignore_rects=[(0.0, 0.0, 0.3, 0.3)])   # masked (for example a viewmodel area)
        self.assertEqual(m2["region_luma_ev_max"], 0.0)

    def test_size_mismatch_and_blank(self):
        with self.assertRaises(ValueError):
            imgcmp.compare_images(self.scene(h=96), self.scene(h=64))
        self.assertTrue(imgcmp.is_blank(np.zeros((8, 8, 3), np.uint8)))

    def test_flicker_events_match_analyze6_definition(self):
        x = np.zeros(60)
        x[30] = 0.1                                                     # single-frame excursion
        ev, _ = imgcmp.flicker_events(x, 0.05)
        self.assertEqual(ev, [30])
        x2 = np.zeros(60)
        x2[30:] = 0.1                                                   # level change: not flicker
        self.assertEqual(imgcmp.flicker_events(x2, 0.05)[0], [])

    def test_temporal_stats_static_vs_flickering(self):
        base = self.scene()
        rnd = np.random.RandomState(3)
        still = [np.clip(base.astype(int) + rnd.randint(-1, 2, base.shape), 0, 255).astype(np.uint8) for _ in range(60)]
        flick = [f.copy() for f in still]
        for i in range(5, 60, 6):
            flick[i] = np.clip(flick[i].astype(int) * 1.25, 0, 255).astype(np.uint8)
        s0, s1 = imgcmp.temporal_stats(still), imgcmp.temporal_stats(flick)
        self.assertLess(s0["flicker_events_per_100f"], s1["flicker_events_per_100f"])
        self.assertLess(s0["step_p99_ev"], s1["step_p99_ev"])
        dup = imgcmp.temporal_stats([still[0]] * 30)
        self.assertTrue(dup.get("too_short"))                           # identical frames collapse: inconclusive, not a pass

    def test_ghost_lag_detects_delayed_sequence(self):
        w = 160
        def frame(shift):
            im = np.full((64, w, 3), 30, np.uint8)
            x = int(shift) % (w - 12)
            im[20:44, x:x + 12] = 220
            return im
        ref = [frame(i * 6) for i in range(20)]
        on_time = [f.copy() for f in ref]
        lagging = [ref[0]] + ref[:-1]                                   # one frame behind
        self.assertLess(imgcmp.ghost_lag(on_time, ref)["ghost_lag_fraction"], 0.05)
        self.assertGreater(imgcmp.ghost_lag(lagging, ref)["ghost_lag_fraction"], 0.8)

    def test_folder_compare_and_worker_job(self):
        a, b = self.scene(1), self.scene(1)
        c = a.copy()
        c[:, :64] = np.clip(c[:, :64].astype(int) + 40, 0, 255).astype(np.uint8)
        with tempfile.TemporaryDirectory() as t:
            t = Path(t)
            for d, im in (("ref", a), ("same", b), ("cand", c)):
                (t / "in" / d).mkdir(parents=True)
                Image.fromarray(im).save(t / "in" / d / "f_00000.png")
            cfg = {"worker_id": "w-test", "inputs_roots": {"scratch": str(t / "in")}}
            job = {"schema_version": 1, "kind": "sstre-worker-job", "job_id": "job-img-1", "job_type": "image-compare",
                   "inputs": {"root": "scratch", "items": [{"role": "ref", "rel_path": "ref"}, {"role": "cand", "rel_path": "cand"}, {"role": "ref_repeat", "rel_path": "same"}]},
                   "params": {"exposure_fixed": True}, "submitted_utc": "2026-11-30T00:00:00Z", "submitted_by": "test"}
            q = worker.init_queue(t / "q")
            write_json(q / "inbox" / "job-img-1.job.json", job)
            self.assertEqual(worker.run_once(q, cfg), ["job-img-1"])
            res = json.loads((q / "outbox" / "job-img-1.result.json").read_text())
            self.assertFalse(has_error(validate(res, "run-result.schema.json")))
            self.assertEqual(res["cells"][0]["status"], "flagged")       # brightened half vs a zero noise floor
            self.assertTrue((q / "done" / "job-img-1.job.json").exists() and not list((q / "inbox").glob("*")))
            job["job_id"] = "job-img-2"
            job["params"]["exposure_fixed"] = False
            write_json(q / "inbox" / "job-img-2.job.json", job)
            worker.run_once(q, cfg)
            r2 = json.loads((q / "outbox" / "job-img-2.result.json").read_text())
            self.assertEqual((r2["cells"][0]["status"], r2["cells"][0]["reasons"]), ("inconclusive", ["EXPOSURE-NOT-FIXED"]))


class WorkerSecurityTests(unittest.TestCase):
    def run_job(self, job, cfg=None):
        with tempfile.TemporaryDirectory() as t:
            t = Path(t)
            (t / "in").mkdir()
            cfg = cfg or {"worker_id": "w-test", "inputs_roots": {"scratch": str(t / "in")}}
            q = worker.init_queue(t / "q")
            return worker.run_job(job, cfg, q)

    def base(self, **kw):
        j = {"schema_version": 1, "kind": "sstre-worker-job", "job_id": "job-sec-1", "job_type": "stage-plan",
             "inputs": {"root": "scratch", "items": [{"role": "x", "rel_path": "f.txt"}]}, "params": {"paths": ["docs/a.md"]},
             "submitted_utc": "2026-11-30T00:00:00Z", "submitted_by": "test"}
        j.update(kw)
        return j

    def test_rejections(self):
        for rel in ("../secret", "/etc/passwd", "C:\\Windows\\x", "a/../../b", "\\\\host\\share\\x"):
            j = self.base()
            j["inputs"]["items"][0]["rel_path"] = rel
            r = self.run_job(j)
            self.assertEqual(r["cells"][0]["status"], "skipped", rel)
            self.assertEqual(r["cells"][0]["reasons"], ["REJECTED-PATH"], rel)
        r = self.run_job(self.base(requires={"gpu": True}))
        self.assertEqual(r["cells"][0]["reasons"], ["REJECTED-GPU"])
        j = self.base()
        j["inputs"]["root"] = "unknown"
        self.assertEqual(self.run_job(j)["cells"][0]["reasons"], ["REJECTED-ROOT"])
        r = self.run_job(self.base(job_type="shell"))
        self.assertEqual(r["cells"][0]["reasons"], ["REJECTED-SCHEMA"])
        self.assertEqual(r["summary"]["exit"], "ok")                     # a rejected job is skipped, not a failure

    def test_stage_plan_job_runs(self):
        with tempfile.TemporaryDirectory() as t:
            t = Path(t)
            (t / "in").mkdir()
            (t / "in" / "f.txt").write_text("x")
            cfg = {"worker_id": "w-test", "inputs_roots": {"scratch": str(t / "in")}}
            q = worker.init_queue(t / "q")
            r = worker.run_job(self.base(), cfg, q)
            self.assertEqual(r["cells"][0]["status"], "pass")
            self.assertTrue((q / "artifacts" / "job-sec-1" / "stage-plan.json").is_file())

    def test_worker_has_no_network_imports(self):
        src = (Path(worker.__file__).read_text() + (Path(worker.__file__).parent / "imgcmp.py").read_text())
        for bad in ("import socket", "import urllib", "import http", "import requests", "import subprocess", "os.system"):
            self.assertNotIn(bad, src)


class SchemaTests(unittest.TestCase):
    def test_all_schemas_are_valid_draft_2020_12(self):
        try:
            import jsonschema
        except ImportError:
            self.skipTest("jsonschema not installed")
        for f in (Path(worker.__file__).parent / "schemas").glob("*.json"):
            jsonschema.Draft202012Validator.check_schema(json.loads(f.read_text()))


if __name__ == "__main__":
    unittest.main()
