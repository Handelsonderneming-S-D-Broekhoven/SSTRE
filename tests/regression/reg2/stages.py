# SPDX-FileCopyrightText: 2026 Handelsonderneming S.D. Broekhoven, trading as ITEagle Europe
# SPDX-License-Identifier: GPL-3.0-only
"""Staged check planner: touched paths + event -> the cheapest set of checks that answers the question.

  S0 static (CI)  ->  S1 local smoke  ->  S2 targeted GPU validation by area  ->  S3 full matrix (lead only)

The planner only PROPOSES; it never starts a run. Every GPU check goes through the GPU lock FIFO and the job
supervisor as before. An optional ledger lookup lists earlier valid results for the same revision so the caller
can reuse them instead of rerunning (testing policy section 3).
"""
from __future__ import annotations

import fnmatch
import json
import re
from pathlib import Path
from typing import Iterable, Optional

from .common import CONFIG_DIR, read_json

_cfg: dict = {}


def config() -> dict:
    if not _cfg:
        _cfg.update(read_json(CONFIG_DIR / "stages.json"))
    return _cfg


def _glob_re(g: str) -> re.Pattern:
    """Glob with '**' (any depth, including none) and '*' (no slash), case-insensitive, matched against the
    whole posix path or any path suffix starting at a directory boundary."""
    out, i = "", 0
    while i < len(g):
        if g.startswith("**/", i):
            out += "(?:.*/)?"
            i += 3
        elif g.startswith("**", i):
            out += ".*"
            i += 2
        elif g[i] == "*":
            out += "[^/]*"
            i += 1
        elif g[i] == "?":
            out += "[^/]"
            i += 1
        else:
            out += re.escape(g[i])
            i += 1
    return re.compile(r"(?:^|.*/)" + out + r"$", re.I) if not g.startswith("**") else re.compile("^" + out + "$", re.I)


def match(path: str, globs: Iterable[str]) -> bool:
    p = path.replace("\\", "/").lstrip("./")
    return any(_glob_re(g).match(p) for g in globs)


def classify(paths: Iterable[str]) -> dict:
    """paths -> {'areas': {area: [paths]}, 'unknown_code': [paths], 'ignored': [paths]}"""
    c = config()
    areas: dict = {}
    unknown, ignored = [], []
    excl = [(n, a) for n, a in c["areas"].items() if a.get("exclusive")]
    rest = [(n, a) for n, a in c["areas"].items() if not a.get("exclusive")]
    for p in paths:
        hit = False
        for n, a in excl:
            if match(p, a["globs"]):
                areas.setdefault(n, []).append(p)
                hit = True
                break
        if hit:
            continue
        for n, a in rest:
            if match(p, a["globs"]):
                areas.setdefault(n, []).append(p)
                hit = True
        if not hit:
            (unknown if match(p, c["unknown_code"]["globs"]) else ignored).append(p)
    return {"areas": areas, "unknown_code": unknown, "ignored": ignored}


def ledger_lookup(ledger_path, revision: str, check: str) -> Optional[str]:
    """Latest ledger id of a pass/fail (never inconclusive/invalidated) entry whose revision contains `revision`
    and whose config or question mentions the check id. Reuse is the caller's decision (same config/assets/path)."""
    if not revision or not ledger_path or not Path(ledger_path).is_file():
        return None
    best = None
    with open(ledger_path, "r", encoding="utf-8-sig") as f:
        for ln in f:
            try:
                o = json.loads(ln)
            except ValueError:
                continue
            if o.get("result") not in ("pass", "fail"):
                continue
            if revision in str(o.get("revision", "")) and (check in str(o.get("config", "")) or check in str(o.get("question", ""))):
                best = o.get("id")
    return best


def plan(paths: list[str], event: str = "change", revision: str = "", ledger=None) -> dict:
    c = config()
    ev = c["events"][event]
    cl = classify(paths)
    runtime = any(c["areas"][a]["runtime"] for a in cl["areas"]) or bool(cl["unknown_code"])
    stages: list[dict] = []

    def entry(stage: str, check: str, why: str) -> dict:
        info = c["checks"].get(check, {"desc": check, "kind": "hardware"})
        e = {"stage": stage, "check": check, "kind": info.get("kind"), "desc": info.get("desc"), "why": why}
        for k in ("quiet", "owner", "minutes", "status"):
            if k in info:
                e[k] = info[k]
        if info.get("kind") == "hardware" and revision:
            e["reuse_candidate"] = ledger_lookup(ledger, revision, check)
        return e

    for chk in c["stages"]["S0"]["checks"]:
        stages.append(entry("S0", chk, "every change"))
    if "S1-if-runtime" in ev["stages"] or "S1" in ev["stages"]:
        if runtime or "S1" in ev["stages"]:
            why = "runtime code touched: " + ", ".join(sorted(a for a in cl["areas"] if c["areas"][a]["runtime"]) + (["unclassified code"] if cl["unknown_code"] else []))
            for chk in c["stages"]["S1"]["checks"]:
                stages.append(entry("S1", chk, why if runtime else "release"))
    if "S2" in ev["stages"] or "S2-all" in ev["stages"]:
        seen = set()
        for a in sorted(cl["areas"]):
            for chk in c["areas"][a]["S2"]:
                if chk not in seen:
                    seen.add(chk)
                    stages.append(entry("S2", chk, f"area '{a}'"))
        if "S2-all" in ev["stages"]:
            for a, ai in c["areas"].items():
                for chk in ai["S2"]:
                    if chk not in seen:
                        seen.add(chk)
                        stages.append(entry("S2", chk, "release: all areas"))
    if "S3" in ev["stages"]:
        for chk in c["stages"]["S3"]["checks"]:
            stages.append({"stage": "S3", "check": chk, "kind": "hardware", "why": "release candidate, lead-scheduled"})
    # S1 checks already covered by S2 loading-saves do not appear twice
    dedup, seen2 = [], set()
    for e in stages:
        if e["check"] in seen2:
            continue
        seen2.add(e["check"])
        dedup.append(e)
    gpu_min = sum(e.get("minutes", 0) for e in dedup if e["kind"] == "hardware" and not e.get("reuse_candidate"))
    return {"event": event, "revision": revision, "areas": {a: len(v) for a, v in cl["areas"].items()},
            "unclassified_code": cl["unknown_code"], "runtime_code_touched": runtime, "checks": dedup,
            "estimated_gpu_minutes": gpu_min,
            "notes": (["unclassified source files: ask the lead for an area assignment (S1 only until then)"] if cl["unknown_code"] else [])
                     + (["quiet mode is needed only for checks marked quiet; run those last, in one ticket"] if any(e.get("quiet") for e in dedup) else [])}
