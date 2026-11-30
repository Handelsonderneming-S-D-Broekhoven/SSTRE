# SPDX-FileCopyrightText: 2026 Handelsonderneming S.D. Broekhoven, trading as ITEagle Europe
# SPDX-License-Identifier: GPL-3.0-only
"""Local worker contract for future distributed CPU/headless workers (NOT deployed anywhere).

    <queue>/inbox/<job_id>.job.json     submitted by the lead/harness (schema worker-job.schema.json)
    <queue>/claimed/<job_id>.job.json   atomic claim (rename); a crashed worker leaves the file here for the lead
    <queue>/outbox/<job_id>.result.json run-result document (schema run-result.schema.json)
    <queue>/artifacts/<job_id>/         files the job produced (size-capped)
    <queue>/done/<job_id>.job.json      processed jobs

Properties: file based, no sockets and no listeners (this module imports no networking), no GPU and no game
launch, no shell: a job names a registered job type and scalar parameters, never a command. Inputs are
(root name, relative path) pairs resolved against roots configured in the worker's own local config; absolute
paths, drive letters, UNC paths and '..' are rejected. A rejected or failing job yields an inconclusive/skipped
result with a reason code, never a pass and never a product failure. Moving this to another machine is a
configuration and authorization decision for the lead; nothing here opens a port or touches credentials.
"""
from __future__ import annotations

import os
import platform
import re
import time
import traceback
from pathlib import Path
from typing import Callable, Optional

from . import __version__
from .common import has_error, lower_priority, read_json, sha256_file, validate, write_json
from .results import add_cell, finalize, new_result, collect_environment, cell_from_comparison
from . import thresholds

QUEUE_DIRS = ("inbox", "claimed", "outbox", "artifacts", "done")


def init_queue(queue) -> Path:
    q = Path(queue)
    for d in QUEUE_DIRS:
        (q / d).mkdir(parents=True, exist_ok=True)
    return q


def safe_rel(rel: str) -> Path:
    r = rel.replace("\\", "/")
    if not r or r.startswith("/") or re.match(r"^[A-Za-z]:", r) or r.startswith("//") or ".." in r.split("/") or "\x00" in r:
        raise PermissionError(f"REJECTED-PATH: {rel!r}")
    return Path(*r.split("/"))


def resolve_inputs(job: dict, cfg: dict) -> dict:
    roots = cfg.get("inputs_roots", {})
    name = job["inputs"]["root"]
    if name not in roots:
        raise PermissionError(f"REJECTED-ROOT: {name}")
    root = Path(roots[name]).resolve()
    out = {}
    for it in job["inputs"]["items"]:
        p = (root / safe_rel(it["rel_path"])).resolve()
        if root != p and root not in p.parents:
            raise PermissionError(f"REJECTED-PATH: {it['rel_path']!r}")
        if not p.exists():
            raise FileNotFoundError(f"INPUT-MISSING: {it['role']}")
        if it.get("sha256") and p.is_file() and sha256_file(p) != it["sha256"]:
            raise ValueError(f"INPUT-HASH-MISMATCH: {it['role']}")
        out[it["role"]] = p
    return out


# ---- job types: fn(doc, inputs, params, artifacts_dir) -> None (adds cells) ------------------------------------

def _jt_image_compare(doc, inp, params, art):
    from . import imgcmp
    ign = params.get("ignore_rects") or []
    if not params.get("exposure_fixed", False):
        add_cell(doc, "image-compare", "heuristic", "inconclusive", ["EXPOSURE-NOT-FIXED"])
        return
    r = imgcmp.compare_folders(inp["ref"], inp["cand"], ignore_rects=ign, ssim_scale=int(params.get("ssim_scale", 2)))
    if "error" in r:
        add_cell(doc, "image-compare", "heuristic", "inconclusive", [r["error"]])
        return
    if r["invalid"] and not r["pairs"]:
        add_cell(doc, "image-compare", "heuristic", "inconclusive", sorted({i["code"] for i in r["invalid"]}))
        return
    floors = {}
    if "ref_repeat" in inp:
        fr = imgcmp.compare_folders(inp["ref"], inp["ref_repeat"], ignore_rects=ign, ssim_scale=int(params.get("ssim_scale", 2)))
        for k in fr.get("aggregate", {}):
            floors[k] = thresholds.noise_floor([m[k] for m in fr["pairs"]])
    ev = thresholds.eval_image_metrics(r["aggregate"], floors)
    if r["invalid"]:
        ev["note"] = (ev.get("note", "") + f" {len(r['invalid'])} capture pair(s) invalid").strip()
    doc["cells"].append(cell_from_comparison("image-compare", "", ev, "heuristic"))
    write_json(art / "image-compare.json", r)


def _jt_temporal(doc, inp, params, art):
    from . import imgcmp
    frames = imgcmp.load_sequence(inp["cand"])
    st = imgcmp.temporal_stats(frames, flicker_thr_ev=float(params.get("flicker_thr_ev", 0.02)))
    if st.get("too_short"):
        add_cell(doc, "temporal", "heuristic", "inconclusive", ["TOO-FEW-UNIQUE-FRAMES"], metrics={"n_unique": st["n_unique"]})
        return
    vals = {k: st[k] for k in ("flicker_events_per_100f", "step_p99_ev", "temporal_diff_p95")}
    floors = params.get("floors") or {}
    ev = thresholds.eval_image_metrics(vals, floors)
    ev["metrics"] = {**ev["metrics"], "n_unique": st["n_unique"], "dup_fraction": st["dup_fraction"]}
    doc["cells"].append(cell_from_comparison("temporal", "", ev, "heuristic"))


def _jt_threshold(doc, inp, params, art):
    from .adapters import perf1_cell_to_perfcell
    b, c = read_json(inp["baseline"]), read_json(inp["candidate"])
    bc = {x["label"]: x for x in (b["cells"] if isinstance(b, dict) else b)}
    metric = params.get("metric", "mean_fps")
    hib = bool(params.get("higher_is_better", True))
    for cc in (c["cells"] if isinstance(c, dict) else c):
        if cc["label"] not in bc:
            add_cell(doc, cc["label"], "measurement", "inconclusive", ["NO-BASELINE-CELL"])
            continue
        cmp = thresholds.compare_perf(perf1_cell_to_perfcell(bc[cc["label"]], metric), perf1_cell_to_perfcell(cc, metric), hib, metric,
                                      allow_driver_diff=bool(params.get("allow_driver_diff", False)))
        doc["cells"].append(cell_from_comparison(cc["label"], "", cmp, "measurement"))


def _jt_ref_verify(doc, inp, params, art):
    from . import refs
    man = read_json(inp["manifest"])
    v = refs.verify_tree(man, inp["dir"], params.get("mode", "quick"), params.get("only_prefix", ""), params.get("strip_prefix", ""))
    add_cell(doc, "ref-verify", "assertion", "pass" if v["ok"] else "fail", [] if v["ok"] else ["REFERENCE-COPY-DIFFERS"],
             metrics={"checked": v["checked"], "missing": v["missing_count"], "mismatched": v["mismatched_count"], "extra": v["extra_count"]})


def _jt_stage_plan(doc, inp, params, art):
    from . import stages
    p = stages.plan(list(params.get("paths", [])), params.get("event", "change"), params.get("revision", ""), params.get("ledger"))
    write_json(art / "stage-plan.json", p)
    add_cell(doc, "stage-plan", "measurement", "pass", [], metrics={"checks": len(p["checks"]), "gpu_minutes": p["estimated_gpu_minutes"]})


JOB_TYPES: dict[str, tuple[Callable, tuple[str, ...], tuple[str, ...]]] = {
    # type: (function, required packages, required input roles)
    "image-compare": (_jt_image_compare, ("numpy", "pillow"), ("ref", "cand")),
    "temporal-analyze": (_jt_temporal, ("numpy", "pillow"), ("cand",)),
    "threshold-eval": (_jt_threshold, (), ("baseline", "candidate")),
    "ref-verify": (_jt_ref_verify, (), ("manifest", "dir")),
    "stage-plan": (_jt_stage_plan, (), ()),
}


def _have(pkg: str) -> bool:
    try:
        __import__({"pillow": "PIL"}.get(pkg, pkg))
        return True
    except ImportError:
        return False


def _rejected(job_id: str, worker_id: str, code: str, msg: str, job: Optional[dict]) -> dict:
    doc = new_result(job_id or "unknown-job", "reg2-worker", {"build_label": "n/a"}, track="REG2", environment={}, job_id=job_id or "", worker_id=worker_id)
    add_cell(doc, "job", "measurement", "skipped", [code], note=msg[:200])
    return finalize(doc)


def run_job(job: dict, cfg: dict, queue: Path) -> dict:
    wid = cfg.get("worker_id", "local")
    jid = job.get("job_id", "")
    problems = validate(job, "worker-job.schema.json")
    if has_error(problems):
        return _rejected(jid, wid, "REJECTED-SCHEMA", "; ".join(problems[:3]), job)
    if job.get("requires", {}).get("gpu"):
        return _rejected(jid, wid, "REJECTED-GPU", "workers have no GPU access", job)
    jt = job["job_type"]
    if jt not in JOB_TYPES or jt not in cfg.get("allowed_types", list(JOB_TYPES)):
        return _rejected(jid, wid, "REJECTED-TYPE", jt, job)
    fn, pkgs, roles = JOB_TYPES[jt]
    for p in pkgs:
        if not _have(p):
            return _rejected(jid, wid, "MISSING-PACKAGE", p, job)
    os_ok = job.get("requires", {}).get("os")
    if os_ok and {"Windows": "windows", "Linux": "linux", "Darwin": "macos"}.get(platform.system()) not in os_ok:
        return _rejected(jid, wid, "REJECTED-OS", platform.system(), job)
    art = Path(queue) / "artifacts" / jid
    art.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    doc = new_result(jid, "reg2-worker", {"build_label": str(job.get("params", {}).get("label", "n/a"))}, track="REG2",
                     environment=collect_environment(False), job_id=jid, worker_id=wid)
    try:
        inp = resolve_inputs(job, cfg)
        missing = [r for r in roles if r not in inp]
        if missing:
            raise ValueError("INPUT-ROLE-MISSING: " + ",".join(missing))
        fn(doc, inp, job.get("params", {}), art)
    except PermissionError as e:
        return _rejected(jid, wid, str(e).split(":")[0], str(e), job)
    except (FileNotFoundError, ValueError) as e:
        code = str(e).split(":")[0]
        code = code if re.match(r"^[A-Z][A-Z0-9-]{2,48}$", code) else "JOB-ERROR"
        add_cell(doc, "job", "measurement", "inconclusive", [code], note=str(e)[:200])
    except Exception as e:   # a crashing job is an inconclusive result, never a pass or a product failure
        add_cell(doc, "job", "measurement", "inconclusive", ["JOB-CRASHED"], note=(type(e).__name__ + ": " + str(e))[:200])
    limit = job.get("limits", {}).get("timeout_s")
    if limit and time.time() - t0 > limit:
        add_cell(doc, "job-timeout", "measurement", "inconclusive", ["TIMEOUT-EXCEEDED"], note="finished after the limit; result kept")
    cap = job.get("limits", {}).get("max_output_mb", 64) * 1024 * 1024
    if sum(f.stat().st_size for f in art.rglob("*") if f.is_file()) > cap:
        for f in art.rglob("*"):
            if f.is_file():
                f.unlink()
        add_cell(doc, "job-output", "measurement", "inconclusive", ["OUTPUT-TOO-LARGE"])
    return finalize(doc)


def run_once(queue, cfg: dict) -> list[str]:
    """Process every job in inbox (oldest first). Returns the processed job ids."""
    lower_priority()
    q = init_queue(queue)
    done = []
    for jp in sorted((q / "inbox").glob("*.job.json"), key=lambda p: p.stat().st_mtime):
        claimed = q / "claimed" / jp.name
        try:
            os.replace(jp, claimed)       # atomic claim
        except OSError:
            continue
        try:
            job = read_json(claimed)
        except Exception:
            res = _rejected(jp.name.replace(".job.json", ""), cfg.get("worker_id", "local"), "REJECTED-SCHEMA", "unreadable job", None)
            job = {"job_id": res["run_id"]}
        else:
            res = run_job(job, cfg, q)
        write_json(q / "outbox" / f"{job.get('job_id', jp.stem)}.result.json", res)
        os.replace(claimed, q / "done" / jp.name)
        done.append(job.get("job_id", jp.stem))
    return done
