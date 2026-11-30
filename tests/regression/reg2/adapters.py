# SPDX-FileCopyrightText: 2026 Handelsonderneming S.D. Broekhoven, trading as ITEagle Europe
# SPDX-License-Identifier: GPL-3.0-only
"""Adapters (read-only) from the existing harnesses to the REG2 run-result schema. They never modify the
source results and never rewrite a harness.

  * reg_results_to_run_result: REG suite results.json (tests/regression/reg-run.ps1) -> run-result
  * perf1_cells_to_run_result / perf1_cell_to_perfcell: POC-33 harness v2 cell summaries (analyzer output with
    'cells': [...], per-cell config.json for provenance) -> run-result / thresholds.PerfCell
"""
from __future__ import annotations

import re
from pathlib import Path
from typing import Optional

from .common import read_json
from .results import add_cell, collect_environment, finalize, new_result
from .thresholds import PerfCell

_INV = re.compile(r"\b(INV-[A-Z0-9-]+)")


def reg_results_to_run_result(results_json, run_id: str, label: str = "", probe_gpu: bool = False,
                              track: str = "REG") -> dict:
    rows = read_json(results_json)
    if isinstance(rows, dict):
        rows = [rows]
    label = label or (rows[0].get("label") if rows else "") or "unlabelled"
    hw = [r for r in rows if isinstance(r.get("facts"), dict) and r["facts"].get("lock_ok") is not None]
    binaries, seen = [], set()
    for r in hw:
        md5 = r["facts"].get("engine_md5")
        if md5 and md5 not in seen:
            seen.add(md5)
            binaries.append({"name": "Engine.dll", "sha256": md5})
    iso = {"gpu_lock": bool(hw) and all(r["facts"].get("lock_ok") for r in hw),
           "watchdog": bool(hw), "network_off": False}
    if hw:
        iso["warmup"] = {"runs_discarded": 0}
    doc = new_result(run_id, "reg-run", {"build_label": label, "binaries": binaries}, track=track,
                     environment=collect_environment(probe_gpu), isolation=iso,
                     config={"reset_cvars": bool(hw) and all(not r["facts"].get("persist_leak") for r in hw), "scene_mode": "static" if not hw else "checkpoint-live"})
    for r in rows:
        cid = r["test"] + (("/" + r["cell"]) if r.get("cell") else "")
        verdict, outcome, klass = r.get("verdict"), str(r.get("outcome", "")), r.get("class", "assertion")
        reasons = r.get("reasons") or []
        if isinstance(reasons, str):
            reasons = [reasons]
        codes = sorted({m for x in reasons for m in _INV.findall(x)})
        ev = [r["evidence"]] if r.get("evidence") else []
        note = "; ".join(reasons)[:300]
        if verdict == "invalid":
            c = add_cell(doc, cid, klass, "inconclusive", codes or ["INV-UNSPECIFIED"], test=r["test"], expected=r.get("expected"),
                         run_validity="invalid", evidence=ev, note=note or None)
        elif outcome.startswith("as-expected"):
            c = add_cell(doc, cid, klass, "pass", [], test=r["test"], expected=r.get("expected"), run_validity="valid",
                         evidence=ev, note=("raw verdict " + str(verdict) + "; " + note if verdict != "pass" else None))
        else:   # UNEXPECTED
            status = "fail" if klass == "assertion" else "flagged"
            c = add_cell(doc, cid, klass, status, ["UNEXPECTED-" + str(verdict).upper()], test=r["test"],
                         expected=r.get("expected"), run_validity="valid", evidence=ev, note=note or None)
        f = r.get("facts")
        if isinstance(f, dict):
            c["metrics"] = {k: f[k] for k in ("elapsed_s", "alive_after_load_s", "exit_code") if isinstance(f.get(k), (int, float))}
            if not c["metrics"]:
                del c["metrics"]
    return finalize(doc)


# ---- PERF1 / harness v2 ------------------------------------------------------------------------------------

def _split_gpu(s: str) -> dict:
    parts = [x.strip() for x in (s or "").split(",")]
    g = {}
    if parts and parts[0]:
        g["name"] = parts[0]
    if len(parts) > 1:
        g["driver"] = parts[1]
    if len(parts) > 2:
        m = re.match(r"([0-9.]+)", parts[2])
        if m:
            g["vram_mib"] = float(m.group(1))
    return g


def perf1_cell_to_perfcell(cell: dict, metric: str = "mean_fps", config: Optional[dict] = None) -> PerfCell:
    """cell: one entry of the analyzer's 'cells' list ('runs' with per-run metrics, 'warmup', 'valid' flags)."""
    runs = cell.get("runs", [])
    vals = [r[metric] for r in runs if r.get("valid") and not r.get("warmup") and r.get(metric) is not None]
    inv = sum(1 for r in runs if not r.get("warmup") and not r.get("valid"))
    warm = sum(1 for r in runs if r.get("warmup"))
    ident = {"mode": cell.get("mode"), "profile_sha256": cell.get("profile_sha256")}
    cs = cell.get("client_sizes")
    if cs:
        ident["client"] = ",".join(sorted(cs))
    if config:
        g = _split_gpu(config.get("gpu", ""))
        ident["gpu"] = g.get("name")
        ident["driver"] = g.get("driver")
        ident["level"] = config.get("demo")
    return PerfCell(values=vals, invalid_runs=inv, warmup_discarded=warm, identity={k: v for k, v in ident.items() if v})


def perf1_cells_to_run_result(summary_json, run_id: str, label: str, configs_dir=None, probe_gpu: bool = False) -> dict:
    """summary_json: analyzer output ({'cells':[...]}). configs_dir: results folder holding <label>/config.json
    per cell (provenance: GPU, driver, OS, binaries). Cell status here is the cell's VALIDITY (valid/unstable/
    invalid); regressions are decided by thresholds.compare_perf against a baseline cell."""
    data = read_json(summary_json)
    cells = data["cells"] if isinstance(data, dict) else data
    cfg0 = {}
    if configs_dir and cells:
        p = Path(configs_dir) / cells[0]["label"] / "config.json"
        if p.is_file():
            cfg0 = read_json(p)
    env = collect_environment(probe_gpu)
    if cfg0:
        env["os"] = cfg0.get("os", env["os"])
        env["cpu"] = cfg0.get("cpu", env["cpu"])
        if cfg0.get("ram_gb"):
            env["ram_gb"] = cfg0["ram_gb"]
        if cfg0.get("gpu"):
            env["gpu"] = _split_gpu(cfg0["gpu"])
        if cfg0.get("presentmon_version"):
            env["toolchain"]["presentmon"] = str(cfg0["presentmon_version"])
    c0 = cells[0] if cells else {}
    if c0.get("profile"):
        env["profile"] = {"name": c0["profile"], **({"sha256": c0["profile_sha256"]} if c0.get("profile_sha256") else {})}
    cs = (c0.get("client_sizes") or [None])[0]
    if cs:
        env["display"] = {"client": cs}
    bins = [{"name": d["name"], "sha256": d["sha256"]} for d in cfg0.get("dlls", []) if d.get("name") in ("Engine.dll", "Game.dll", "RayTracedGL1.dll")]
    doc = new_result(run_id, "harness-v2", {"build_label": label, "binaries": bins}, track="PERF1", environment=env,
                     isolation={"gpu_lock": True, "quiet": True, "watchdog": True, "network_off": False,
                                "cpu_load_guard": {"result": "ok" if cells and all(not c.get("invalid") for c in cells) else "violated" if cells else "not-measured"},
                                "warmup": {"runs_discarded": cfg0.get("warmup_runs", 0)}},
                     config={"scene_mode": "demo"})
    for c in cells:
        reasons = []
        if c.get("n_invalid"):
            reasons.append("INVALID-RUNS-PRESENT")
        if c.get("unstable"):
            reasons.append("UNSTABLE-CELL")
        if c.get("n_valid", 0) < 1:
            reasons.append("NO-VALID-RUN")
        med = c.get("medians", {})
        met = {k: v for k, v in med.items() if isinstance(v, (int, float))}
        met.update({"n_valid": c.get("n_valid", 0), "n_invalid": c.get("n_invalid", 0), "cv_fps": c.get("cv_fps")})
        status = "inconclusive" if ("UNSTABLE-CELL" in reasons or "NO-VALID-RUN" in reasons) else "pass"
        add_cell(doc, c["label"], "measurement", status, reasons, metrics=met, run_validity="valid" if c.get("n_valid") else "invalid",
                 note="status = cell validity; regression verdict needs a baseline (reg2 compare-perf)" if status == "pass" else None)
    return finalize(doc)
