# SPDX-FileCopyrightText: 2026 Handelsonderneming S.D. Broekhoven, trading as ITEagle Europe
# SPDX-License-Identifier: GPL-3.0-only
"""Run-result documents (schema run-result.schema.json): provenance collection, summary, status semantics.

Status semantics (testing policy section 8):
  pass          the condition held / the metric is inside its threshold / the expectation was met
  fail          an ASSERTION did not hold as expected (the only status that may block)
  flagged       a heuristic/measurement is beyond its evidence-based threshold: needs human review, never blocks
  inconclusive  the run did not test what it claims (invalid run, contention, unstable cell, missing baseline or
                noise floor, identity mismatch): not a pass, not a fail, never reused as evidence
  skipped / reused  not executed (documented exception) / satisfied by an earlier run (ledger id in reused_from)
"""
from __future__ import annotations

import platform
import shutil
import subprocess
import sys
from typing import Optional

from . import SCHEMA_VERSION, __version__
from .common import utc_now

EXIT_ORDER = ["ok", "inconclusive", "flagged", "fail"]
EXIT_CODE = {"ok": 0, "fail": 1, "flagged": 3, "inconclusive": 4}   # 2 = usage/environment error


def collect_environment(probe_gpu: bool = True, extra_toolchain: Optional[dict] = None) -> dict:
    env = {"os": f"{platform.system()} {platform.release()} build {platform.version()}",
           "cpu": platform.processor() or platform.machine(),
           "toolchain": {"python": platform.python_version()}}
    if extra_toolchain:
        env["toolchain"].update({k: str(v) for k, v in extra_toolchain.items()})
    if probe_gpu and shutil.which("nvidia-smi"):
        try:
            out = subprocess.run(["nvidia-smi", "--query-gpu=name,driver_version,memory.total", "--format=csv,noheader,nounits"],
                                 capture_output=True, text=True, timeout=15).stdout.strip().splitlines()
            if out:
                name, drv, mem = [x.strip() for x in out[0].split(",")[:3]]
                env["gpu"] = {"name": name, "driver": drv, "vram_mib": float(mem)}
        except Exception:
            pass
    return env


def new_result(run_id: str, producer: str, subject: dict, track: str = "REG2", environment: Optional[dict] = None,
               config: Optional[dict] = None, isolation: Optional[dict] = None, version: str = __version__, **producer_extra) -> dict:
    prod = {"name": producer, "version": version, "track": track}
    prod.update(producer_extra)
    doc = {"schema_version": SCHEMA_VERSION, "kind": "sstre-run-result", "run_id": run_id, "producer": prod,
           "started_utc": utc_now(), "subject": subject,
           "environment": environment if environment is not None else {},
           "isolation": isolation or {"gpu_lock": False, "watchdog": False},
           "cells": [], "summary": {"counts": {}, "exit": "ok"}}
    if config:
        doc["config"] = config
    return doc


def add_cell(doc: dict, cell_id: str, klass: str, status: str, reasons=(), **kw) -> dict:
    c = {"id": cell_id, "class": klass, "status": status}
    if reasons:
        c["reasons"] = list(reasons)
    c.update({k: v for k, v in kw.items() if v is not None})
    # policy guard: only assertions may fail
    if status == "fail" and klass != "assertion":
        raise ValueError(f"cell {cell_id}: class '{klass}' can be flagged, not failed")
    doc["cells"].append(c)
    return c


def finalize(doc: dict) -> dict:
    counts: dict = {}
    worst = "ok"
    for c in doc["cells"]:
        counts[c["status"]] = counts.get(c["status"], 0) + 1
        s = {"fail": "fail", "flagged": "flagged", "inconclusive": "inconclusive"}.get(c["status"], "ok")
        if EXIT_ORDER.index(s) > EXIT_ORDER.index(worst):
            worst = s
    doc["summary"] = {"counts": counts, "exit": worst}
    doc["finished_utc"] = utc_now()
    return doc


def exit_code(doc: dict) -> int:
    return EXIT_CODE[doc["summary"]["exit"]]


def cell_from_comparison(cell_id: str, test: str, comparison: dict, klass: str = "measurement") -> dict:
    """Wrap a thresholds.compare_perf / eval_image_metrics result into a schema cell."""
    c = {"id": cell_id, "class": klass, "status": comparison["status"]}
    if test:
        c["test"] = test
    for k in ("reasons", "confidence", "needs_confirmation", "metrics", "threshold", "note"):
        if comparison.get(k) not in (None, [], {}):
            c[k] = comparison[k]
    return c
