# SPDX-FileCopyrightText: 2026 Handelsonderneming S.D. Broekhoven, trading as ITEagle Europe
# SPDX-License-Identifier: GPL-3.0-only
"""Deterministic camera/checkpoint sequences: validate, compile to the LIGHT6 test-hook script, check replays.

The hook (engine branch m01/testhook, build flag SSTRE_TEST_HOOKS, dev/test builds only, local file, no network)
reads a JSON-lines script relative to the game root and writes a JSON-lines log with marks (pos, rot, view_h,
wall_ms). This module only produces/reads those files; it adds no input path to the game.
"""
from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Optional

from .common import read_json, validate, has_error


def load_sequence(path) -> dict:
    s = read_json(path)
    problems = validate(s, "sequence.schema.json")
    if has_error(problems):
        raise ValueError("invalid sequence: " + "; ".join(problems[:5]))
    check_semantics(s)
    return s


def check_semantics(s: dict) -> None:
    marks = [st["id"] for st in s["steps"] if st["op"] == "mark"]
    if len(marks) != len(set(marks)):
        raise ValueError("duplicate mark id")
    for c in s.get("captures", []):
        if c["at_mark"] not in marks:
            raise ValueError(f"capture {c['id']}: unknown mark {c['at_mark']}")
    ids = [c["id"] for c in s.get("captures", [])]
    if len(ids) != len(set(ids)):
        raise ValueError("duplicate capture id")
    if s["mode"] != "static-camera" and not any(st["op"] in ("turn", "move") for st in s["steps"]) and s["mode"] == "moving-camera":
        raise ValueError("moving-camera sequence without turn/move")
    if s["mode"] == "static-camera" and any(st["op"] in ("turn", "move") and any(st.get(k) for k in ("yaw", "pitch", "fwd", "strafe", "up")) for st in s["steps"]):
        raise ValueError("static-camera sequence must not turn or move")
    for c in s.get("captures", []):
        if c.get("freeze"):
            i = next(k for k, st in enumerate(s["steps"]) if st["op"] == "mark" and st["id"] == c["at_mark"])
            if i + 1 >= len(s["steps"]) or s["steps"][i + 1]["op"] != "pause":
                raise ValueError(f"capture {c['id']}: freeze needs a pause step right after mark {c['at_mark']}")
    first_cap = min((_mark_time(s, c["at_mark"]) for c in s.get("captures", [])), default=None)
    if first_cap is not None and first_cap + 1e-9 < s.get("warmup_s", 0):
        raise ValueError("a capture is scheduled inside the warm-up window")


def _mark_time(s: dict, mark_id: str) -> float:
    t = 0.0
    for st in s["steps"]:
        if st["op"] == "wait":
            t += st["sec"]
        elif st["op"] == "mark" and st["id"] == mark_id:
            return t
    raise KeyError(mark_id)


def compile_sequence(s: dict) -> dict:
    """-> {'script': [json lines], 'schedule': [{id, mark, script_t, count, interval_ms, freeze}], 'duration_s': float}.
    Script time is game time since the hook start (stops while paused), matching the hook's time base."""
    check_semantics(s)
    lines, t = [], 0.0
    for st in s["steps"]:
        o = {k: v for k, v in st.items()}
        lines.append(json.dumps(o, separators=(",", ":")))
        if st["op"] == "wait":
            t += st["sec"]
    lines.append(json.dumps({"op": "stop"}, separators=(",", ":")))
    sched = [{"id": c["id"], "mark": c["at_mark"], "script_t": _mark_time(s, c["at_mark"]), "count": c.get("count", 1),
              "interval_ms": c.get("interval_ms", 0), "freeze": bool(c.get("freeze"))} for c in s.get("captures", [])]
    return {"script": lines, "schedule": sched, "duration_s": t, "sequence_id": s["id"], "sequence_version": s["version"]}


def write_script(s: dict, out_dir) -> dict:
    """Write <id>.jsonl (hook script) and <id>.schedule.json under out_dir (local). Returns the compile result."""
    c = compile_sequence(s)
    d = Path(out_dir)
    d.mkdir(parents=True, exist_ok=True)
    (d / f"{s['id']}.jsonl").write_text("\n".join(c["script"]) + "\n", encoding="utf-8")
    (d / f"{s['id']}.schedule.json").write_text(json.dumps({k: c[k] for k in ("schedule", "duration_s", "sequence_id", "sequence_version")}, indent=2) + "\n", encoding="utf-8")
    return c


def read_marks(log_path) -> dict:
    """mark id -> {'pos': [x,y,z], 'heading': view_h or rot[0]} from a hook result log."""
    out = {}
    for ln in Path(log_path).read_text(encoding="utf-8-sig").splitlines():
        try:
            o = json.loads(ln)
        except ValueError:
            continue
        if o.get("ev") == "mark":
            out[o["id"]] = {"pos": o.get("pos"), "heading": o.get("view_h", (o.get("rot") or [None])[0])}
    return out


def _ang(a: float, b: float) -> float:
    d = abs(a - b) % 360.0
    return min(d, 360.0 - d)


def check_determinism(log_a, log_b, pos_tol: float = 0.001, heading_tol_deg: float = 0.001) -> dict:
    """Two replays of the same script must give equal marks. A divergence makes every image comparison taken from
    the pair INCONCLUSIVE (REPLAY-DIVERGENCE), not a product failure."""
    a, b = read_marks(log_a), read_marks(log_b)
    if set(a) != set(b) or not a:
        return {"status": "inconclusive", "reasons": ["MARKS-MISSING"], "marks_a": len(a), "marks_b": len(b)}
    mp = mh = 0.0
    for k in a:
        pa, pb = a[k]["pos"], b[k]["pos"]
        if pa and pb:
            mp = max(mp, math.dist(pa, pb))
        if a[k]["heading"] is not None and b[k]["heading"] is not None:
            mh = max(mh, _ang(a[k]["heading"], b[k]["heading"]))
    ok = mp <= pos_tol and mh <= heading_tol_deg
    return {"status": "pass" if ok else "inconclusive", "reasons": [] if ok else ["REPLAY-DIVERGENCE"],
            "max_pos_err": mp, "max_heading_err_deg": mh, "marks": len(a)}
