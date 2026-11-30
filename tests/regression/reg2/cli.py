# SPDX-FileCopyrightText: 2026 Handelsonderneming S.D. Broekhoven, trading as ITEagle Europe
# SPDX-License-Identifier: GPL-3.0-only
"""Command line: python -m reg2 <command> (run from tests/regression, or with that directory on PYTHONPATH).

Exit codes: 0 ok, 1 an assertion failed, 2 usage/environment error, 3 flagged for review, 4 inconclusive.
Only exit code 1 is ever a product failure; 3 and 4 are for a human and must not block unrelated work.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

from . import refs, results, sequence, stages, thresholds
from .common import has_error, lower_priority, read_json, validate, write_json


def _out(obj, path=None):
    if path:
        write_json(path, obj)
    else:
        print(json.dumps(obj, indent=2))


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="reg2", description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("ref-snapshot", help="build a LOCAL reference manifest from an accepted checksum listing (stat only)")
    p.add_argument("--listing", required=True); p.add_argument("--root", required=True); p.add_argument("--id", required=True)
    p.add_argument("--label", required=True); p.add_argument("--version", type=int, default=1); p.add_argument("--accepted-by", default="")
    p.add_argument("--mutable-glob", action="append", default=[]); p.add_argument("--out", required=True)
    p = sub.add_parser("ref-verify", help="compare a directory with a manifest (quick = presence+size, full = SHA-256)")
    p.add_argument("--manifest", required=True); p.add_argument("--dir", required=True); p.add_argument("--mode", default="quick", choices=["quick", "full"])
    p.add_argument("--only-prefix", default=""); p.add_argument("--strip-prefix", default=""); p.add_argument("--out")
    p = sub.add_parser("ref-copy", help="verified copy of the reference into a new test runtime (never writes to the reference)")
    p.add_argument("--manifest", required=True); p.add_argument("--src", required=True); p.add_argument("--dst", required=True)
    p.add_argument("--only-prefix", default=""); p.add_argument("--strip-prefix", default=""); p.add_argument("--update", action="store_true")
    p.add_argument("--size-only-verify", action="store_true")

    p = sub.add_parser("provenance", help="print the environment block (os, cpu, gpu/driver, toolchain)")
    p.add_argument("--no-gpu-probe", action="store_true")

    p = sub.add_parser("plan", help="staged check plan for changed paths")
    p.add_argument("--event", default="change", choices=["change", "merge", "release"])
    p.add_argument("--paths", nargs="*", default=[]); p.add_argument("--git-repo"); p.add_argument("--base"); p.add_argument("--head", default="HEAD")
    p.add_argument("--revision", default=""); p.add_argument("--ledger"); p.add_argument("--out")

    p = sub.add_parser("compare-perf", help="baseline vs candidate harness v2 cell summaries -> run-result (flagged/inconclusive/pass)")
    p.add_argument("--baseline", required=True); p.add_argument("--candidate", required=True); p.add_argument("--run-id", required=True)
    p.add_argument("--metric", default="mean_fps"); p.add_argument("--lower-is-better", action="store_true")
    p.add_argument("--allow-driver-diff", action="store_true"); p.add_argument("--label", default="candidate"); p.add_argument("--out")

    p = sub.add_parser("convert-reg", help="REG results.json -> run-result")
    p.add_argument("--results", required=True); p.add_argument("--run-id", required=True); p.add_argument("--label", default=""); p.add_argument("--out", required=True)
    p = sub.add_parser("convert-perf1", help="harness v2 cell summary -> run-result (cell validity)")
    p.add_argument("--summary", required=True); p.add_argument("--configs"); p.add_argument("--run-id", required=True); p.add_argument("--label", required=True); p.add_argument("--out", required=True)
    p = sub.add_parser("validate", help="validate a run-result / reference manifest / sequence / worker job against its schema")
    p.add_argument("file"); p.add_argument("--schema", required=True, choices=["run-result", "reference-manifest", "sequence", "worker-job"])

    p = sub.add_parser("sequence", help="validate/compile a deterministic sequence to the test-hook script")
    p.add_argument("file"); p.add_argument("--out-dir")
    p = sub.add_parser("determinism", help="compare the marks of two hook replay logs")
    p.add_argument("log_a"); p.add_argument("log_b"); p.add_argument("--pos-tol", type=float, default=0.001); p.add_argument("--heading-tol", type=float, default=0.001)

    p = sub.add_parser("image-compare", help="compare two capture folders (local files; numbers only)")
    p.add_argument("--ref", required=True); p.add_argument("--cand", required=True); p.add_argument("--ref-repeat", help="second capture set of the reference build (noise floor)")
    p.add_argument("--exposure-fixed", action="store_true"); p.add_argument("--run-id", required=True); p.add_argument("--out")
    p = sub.add_parser("temporal", help="static-camera sequence metrics of one capture folder")
    p.add_argument("--cand", required=True); p.add_argument("--run-id", required=True); p.add_argument("--out")

    p = sub.add_parser("worker-run-once", help="process the local job queue once (no network, no GPU)")
    p.add_argument("--queue", required=True); p.add_argument("--config", required=True)

    a = ap.parse_args(argv)
    lower_priority()
    try:
        return _dispatch(a)
    except (FileNotFoundError, ValueError, refs.RefusedCopy, refs.NotConfigured, PermissionError, RuntimeError) as e:
        print(f"reg2: {type(e).__name__}: {e}", file=sys.stderr)
        return 2


def _finish(doc, out) -> int:
    results.finalize(doc)
    probs = validate(doc, "run-result.schema.json")
    if has_error(probs):
        print("reg2: internal error, invalid run-result: " + "; ".join(probs[:3]), file=sys.stderr)
        return 2
    _out(doc, out)
    print(f"reg2: {doc['summary']['exit']} {doc['summary']['counts']}", file=sys.stderr)
    return results.exit_code(doc)


def _dispatch(a) -> int:
    c = a.cmd
    if c == "ref-snapshot":
        m = refs.snapshot(a.listing, a.root, a.id, a.label, a.version, a.accepted_by, a.mutable_glob)
        refs.save_manifest(m, a.out)
        print(f"reg2: manifest {a.id} v{a.version}: {m['file_count']} files, {m['total_bytes']} bytes")
        return 0
    if c == "ref-verify":
        v = refs.verify_tree(read_json(a.manifest), a.dir, a.mode, a.only_prefix, a.strip_prefix)
        _out(v, a.out)
        print(f"reg2: verify {a.mode}: ok={v['ok']} checked={v['checked']} missing={v['missing_count']} mismatched={v['mismatched_count']} extra={v['extra_count']}", file=sys.stderr)
        return 0 if v["ok"] else 1
    if c == "ref-copy":
        r = refs.copy_tree(read_json(a.manifest), a.src, a.dst, a.only_prefix, a.strip_prefix, a.update, not a.size_only_verify)
        print(json.dumps({k: r[k] for k in ("copied", "skipped", "bytes", "ok")}))
        return 0 if r["ok"] else 1
    if c == "provenance":
        _out(results.collect_environment(not a.no_gpu_probe))
        return 0
    if c == "plan":
        paths = list(a.paths)
        if a.git_repo:
            paths += subprocess.run(["git", "-C", a.git_repo, "diff", "--name-only", f"{a.base}...{a.head}"],
                                    capture_output=True, text=True, check=True).stdout.split()
        _out(stages.plan(paths, a.event, a.revision, a.ledger), a.out)
        return 0
    if c == "compare-perf":
        from .adapters import perf1_cell_to_perfcell
        b, cd = read_json(a.baseline), read_json(a.candidate)
        bc = {x["label"]: x for x in (b["cells"] if isinstance(b, dict) else b)}
        doc = results.new_result(a.run_id, "reg2-cli", {"build_label": a.label}, environment=results.collect_environment(False))
        for cc in (cd["cells"] if isinstance(cd, dict) else cd):
            if cc["label"] not in bc:
                results.add_cell(doc, cc["label"], "measurement", "inconclusive", ["NO-BASELINE-CELL"])
                continue
            cmp = thresholds.compare_perf(perf1_cell_to_perfcell(bc[cc["label"]], a.metric), perf1_cell_to_perfcell(cc, a.metric),
                                          not a.lower_is_better, a.metric, a.allow_driver_diff)
            doc["cells"].append(results.cell_from_comparison(cc["label"], "", cmp))
        nflag = sum(1 for x in doc["cells"] if x["status"] == "flagged")
        if nflag:
            print(f"reg2: {nflag} flagged of {len(doc['cells'])} cells (expected false flags at the assumed rate: {thresholds.expected_false_flags(len(doc['cells'])):.2f})", file=sys.stderr)
        return _finish(doc, a.out)
    if c == "convert-reg":
        from .adapters import reg_results_to_run_result
        doc = reg_results_to_run_result(a.results, a.run_id, a.label)
        return _finish(doc, a.out)
    if c == "convert-perf1":
        from .adapters import perf1_cells_to_run_result
        doc = perf1_cells_to_run_result(a.summary, a.run_id, a.label, a.configs)
        return _finish(doc, a.out)
    if c == "validate":
        probs = validate(read_json(a.file), a.schema + ".schema.json")
        for p in probs:
            print(p)
        return 1 if has_error(probs) else 0
    if c == "sequence":
        s = sequence.load_sequence(a.file)
        comp = sequence.write_script(s, a.out_dir) if a.out_dir else sequence.compile_sequence(s)
        print(json.dumps({"id": s["id"], "version": s["version"], "script_lines": len(comp["script"]), "duration_s": comp["duration_s"], "captures": comp["schedule"]}, indent=1))
        return 0
    if c == "determinism":
        r = sequence.check_determinism(a.log_a, a.log_b, a.pos_tol, a.heading_tol)
        _out(r)
        return 0 if r["status"] == "pass" else 4
    if c == "image-compare":
        from . import imgcmp
        doc = results.new_result(a.run_id, "reg2-cli", {"build_label": "image-compare"}, environment=results.collect_environment(False))
        if not a.exposure_fixed:
            results.add_cell(doc, "image-compare", "heuristic", "inconclusive", ["EXPOSURE-NOT-FIXED"])
            return _finish(doc, a.out)
        r = imgcmp.compare_folders(a.ref, a.cand)
        if "error" in r or not r["pairs"]:
            results.add_cell(doc, "image-compare", "heuristic", "inconclusive", [r.get("error") or "CAPTURE-BLANK"])
            return _finish(doc, a.out)
        floors = {}
        if a.ref_repeat:
            fr = imgcmp.compare_folders(a.ref, a.ref_repeat)
            for k in fr.get("aggregate", {}):
                floors[k] = thresholds.noise_floor([m[k] for m in fr["pairs"]])
        doc["cells"].append(results.cell_from_comparison("image-compare", "", thresholds.eval_image_metrics(r["aggregate"], floors), "heuristic"))
        return _finish(doc, a.out)
    if c == "temporal":
        from . import imgcmp
        doc = results.new_result(a.run_id, "reg2-cli", {"build_label": "temporal"}, environment=results.collect_environment(False))
        st = imgcmp.temporal_stats(imgcmp.load_sequence(a.cand))
        if st.get("too_short"):
            results.add_cell(doc, "temporal", "heuristic", "inconclusive", ["TOO-FEW-UNIQUE-FRAMES"], metrics={"n_unique": st["n_unique"]})
        else:
            vals = {k: st[k] for k in ("flicker_events_per_100f", "step_p99_ev", "temporal_diff_p95")}
            ev = thresholds.eval_image_metrics(vals, {})
            ev["metrics"].update(n_unique=st["n_unique"], dup_fraction=st["dup_fraction"])
            doc["cells"].append(results.cell_from_comparison("temporal", "", ev, "heuristic"))
        return _finish(doc, a.out)
    if c == "worker-run-once":
        from . import worker
        done = worker.run_once(a.queue, read_json(a.config))
        print(json.dumps({"processed": done}))
        return 0
    return 2


if __name__ == "__main__":
    sys.exit(main())
