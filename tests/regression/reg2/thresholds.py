# SPDX-FileCopyrightText: 2026 Handelsonderneming S.D. Broekhoven, trading as ITEagle Europe
# SPDX-License-Identifier: GPL-3.0-only
"""Evidence-based thresholds and verdicts for performance cells and image/temporal metrics.

Rules (ADR-0010 section 2, testing policy section 8):
  * a performance cell is valid when the CV of the run means is <= 3 %; invalid runs and warm-ups never enter
    the statistics;
  * the regression threshold of a cell is max(1 %, 3 x CV, 3 x 1.4826 x MAD / median) of the noisier side;
  * a result beyond the threshold is FLAGGED for review (never 'fail'); a result that cannot support a
    conclusion is INCONCLUSIVE with reason codes (never 'fail'); only assertions can fail (see results.py);
  * image/temporal thresholds come from the noise floor of the same build run twice (ADR-0010 section 4):
    threshold = max(absolute minimum, k x measured floor); without a floor the numbers are reported and the
    verdict is INCONCLUSIVE (NO-NOISE-FLOOR).
Pure functions, standard library only.
"""
from __future__ import annotations

import statistics
from dataclasses import dataclass, field
from typing import Optional

from .common import CONFIG_DIR, read_json

_cfg_cache: dict = {}


def config() -> dict:
    if not _cfg_cache:
        _cfg_cache.update(read_json(CONFIG_DIR / "thresholds.json"))
    return _cfg_cache


def cell_stats(values: list[float]) -> dict:
    v = [float(x) for x in values]
    n = len(v)
    if n == 0:
        return {"n": 0, "median": None, "mean": None, "stdev": None, "cv": None, "mad_rel": None}
    med = statistics.median(v)
    mean = statistics.fmean(v)
    sd = statistics.stdev(v) if n >= 2 else None
    cv = (sd / mean) if (sd is not None and mean) else None
    mad = statistics.median([abs(x - med) for x in v])
    mad_rel = (1.4826 * mad / med) if med else None
    return {"n": n, "median": med, "mean": mean, "stdev": sd, "cv": cv, "mad_rel": mad_rel,
            "min": min(v), "max": max(v)}


def regression_threshold(stats: dict, floor: Optional[float] = None, k: Optional[float] = None) -> Optional[float]:
    """Relative threshold (fraction of the median) for one side. None when n < 2 (variance unknown)."""
    c = config()["perf"]
    floor = c["floor_rel"] if floor is None else floor
    k = c["k_sigma"] if k is None else k
    if stats["n"] < 2 or stats["cv"] is None:
        return None
    return max(floor, k * stats["cv"], k * (stats["mad_rel"] or 0.0))


@dataclass
class PerfCell:
    """Runs of one cell (scene x config x mode) of one build. values: per-run metric (mean FPS, p99 ms, ...)
    of the valid, measured (non-warm-up) runs only. identity: fields that must match for a comparison to
    mean anything (api, mode, client, profile_sha256, gpu, driver, level, scene_mode, render_size, ...)."""
    values: list[float]
    invalid_runs: int = 0
    warmup_discarded: int = 0
    identity: dict = field(default_factory=dict)
    guard_violated_runs: int = 0


def compare_perf(base: PerfCell, cand: PerfCell, higher_is_better: bool = True, metric: str = "mean_fps",
                 allow_driver_diff: bool = False) -> dict:
    """Compare a candidate cell with a baseline cell of the same identity. Returns a cell-result dict:
    status in {pass, flagged, inconclusive}, reasons, confidence, needs_confirmation, metrics, threshold."""
    c = config()["perf"]
    reasons: list[str] = []
    notes: list[str] = []
    for key in sorted(set(base.identity) | set(cand.identity)):
        a, b = base.identity.get(key), cand.identity.get(key)
        if a is None or b is None or a == b:
            continue
        if key == "driver":
            if allow_driver_diff:
                notes.append("CROSS-DRIVER")
            else:
                reasons.append("DRIVER-DIFF")
        elif key == "toolchain":
            notes.append("TOOLCHAIN-DIFF")
        else:
            reasons.append("IDENT-MISMATCH-" + str(key).upper().replace("_", "-"))
    if base.warmup_discarded < 1:
        reasons.append("BASELINE-NO-WARMUP")
    if cand.warmup_discarded < 1:
        reasons.append("NO-WARMUP")
    sb, sc = cell_stats(base.values), cell_stats(cand.values)
    if sb["n"] < c["min_runs_provisional"] or sc["n"] < c["min_runs_provisional"]:
        reasons.append("INSUFFICIENT-RUNS")
    if sb["n"] >= 2 and sb["cv"] is not None and sb["cv"] > c["cv_valid"]:
        reasons.append("UNSTABLE-BASELINE")
    if sc["n"] >= 2 and sc["cv"] is not None and sc["cv"] > c["cv_valid"]:
        reasons.append("UNSTABLE-CANDIDATE")
    total_c = sc["n"] + cand.invalid_runs
    if total_c and cand.invalid_runs / total_c > c["max_invalid_share"] and "INSUFFICIENT-RUNS" not in reasons:
        reasons.append("HIGH-INVALID-SHARE")
    metrics = {"metric": metric, "base_n": sb["n"], "cand_n": sc["n"], "base_median": sb["median"],
               "cand_median": sc["median"], "base_cv": sb["cv"], "cand_cv": sc["cv"],
               "cand_invalid_runs": cand.invalid_runs, "cand_guard_violated_runs": cand.guard_violated_runs}
    if reasons:
        return _cell("inconclusive", reasons, metrics, notes=notes)
    tb, tc = regression_threshold(sb), regression_threshold(sc)
    thr = max(tb, tc)
    delta = (sc["median"] - sb["median"]) / sb["median"]
    worse = -delta if higher_is_better else delta        # > 0: candidate is worse
    metrics.update({"delta_rel": delta, "worse_rel": worse})
    firm = sc["n"] >= c["min_runs_firm"] and sb["n"] >= c["min_runs_firm"]
    th = {"threshold_rel": thr, "baseline_threshold_rel": tb, "candidate_threshold_rel": tc, "clear_factor": c["clear_factor"]}
    if worse >= thr:
        clear = worse >= c["clear_factor"] * thr
        conf = "provisional" if not firm else ("firm" if clear else "marginal")
        r = _cell("flagged", ["REGRESSION-BEYOND-THRESHOLD"], metrics, th, conf, notes=notes)
        # a firm and clear regression goes to review directly; anything else is re-measured once (whole cell,
        # new session; testing policy section 3: no needless reruns) before it is escalated
        r["needs_confirmation"] = not (firm and clear)
        return r
    r = _cell("pass", [], metrics, th, "firm" if firm else "provisional", notes=notes)
    if worse <= -thr:
        r["note"] = ("improved by %.1f %%" % (-worse * 100)) + (" (" + ",".join(notes) + ")" if notes else "")
    return r


def _cell(status, reasons, metrics, th=None, conf=None, notes=()):
    r = {"status": status, "reasons": list(reasons) + [n for n in notes if status != "pass"],
         "metrics": metrics, "threshold": th or {}}
    if conf:
        r["confidence"] = conf
    if notes and status == "pass":
        r["note"] = ",".join(notes)
    return r


def expected_false_flags(cells: int, p: Optional[float] = None) -> float:
    """[ASM] Expected number of false 'flagged' cells in a family of independent cells at per-cell false-flag
    probability p (default from thresholds.json, to be re-estimated from run-to-run data)."""
    return cells * (config()["perf"]["assumed_false_flag_rate"] if p is None else p)


def floor_checks(low1_fps: Optional[float], mean_fps: Optional[float]) -> dict:
    """ADR-0010 P1 target criteria, reported next to (never instead of) the regression verdict."""
    c = config()["target"]
    return {"low1_floor_fps": c["low1_floor_fps"], "below_low1_floor": (low1_fps is not None and low1_fps < c["low1_floor_fps"]),
            "target_mean_fps": c["target_geomean_fps"]}


def geomean(values: list[float]) -> Optional[float]:
    import math
    v = [x for x in values if x and x > 0]
    return math.exp(sum(math.log(x) for x in v) / len(v)) if v else None


# --- image / temporal metrics --------------------------------------------------------------------------------

def noise_floor(samples: list[float]) -> Optional[float]:
    """Noise floor of one metric from same-build repeat comparisons (build X run vs build X run): the largest
    observed value (n < 5) or the 95th percentile (n >= 5). None without samples."""
    s = sorted(float(x) for x in samples)
    if not s:
        return None
    if len(s) < 5:
        return s[-1]
    idx = min(len(s) - 1, int(round(0.95 * (len(s) - 1))))
    return s[idx]


def eval_image_metrics(values: dict, floors: dict, require_floor: bool = True) -> dict:
    """values/floors: metric name -> number. A metric is 'worse' when larger (all REG2 image metrics are
    distances: |EV delta|, 1-SSIM, step sizes, lag fractions). Metrics without a configured rule are reported
    only. Per metric: v <= abs_min -> inside (a floor can only raise the threshold); with a floor,
    v > max(abs_min, k x floor) -> over; without a floor, abs_min < v <= gross_factor x abs_min cannot be told
    from noise -> NO-NOISE-FLOOR (inconclusive), v > gross_factor x abs_min -> over (provisional).
    Returns a cell-result dict (class heuristic: pass/flagged/inconclusive, never fail)."""
    cfg = config()["image"]
    rules, k, gross = cfg["metrics"], cfg["k_floor"], cfg["gross_factor"]
    over, unsure, thr_out, provisional = [], [], {}, False
    for name, v in values.items():
        rule = rules.get(name)
        if rule is None or v is None:
            continue
        fl = floors.get(name)
        lo = rule["abs_min"]
        if fl is not None:
            t = max(lo, k * fl)
            thr_out["thr_" + name] = t
            if v > t:
                over.append(name)
        else:
            thr_out["thr_" + name] = lo
            if v > gross * lo:
                over.append(name)
                provisional = True
            elif v > lo:
                unsure.append(name)
    if over:
        return {"status": "flagged", "reasons": ["IMAGE-BEYOND-THRESHOLD"], "metrics": dict(values), "threshold": thr_out,
                "confidence": "provisional" if provisional else "firm", "needs_confirmation": provisional,
                "note": "over: " + ",".join(over)}
    if unsure and require_floor:
        return {"status": "inconclusive", "reasons": ["NO-NOISE-FLOOR"], "metrics": dict(values), "threshold": thr_out,
                "note": "above the minimum but no same-build repeat to tell noise from change: " + ",".join(unsure)}
    return {"status": "pass", "reasons": [], "metrics": dict(values), "threshold": thr_out, "confidence": "firm" if not unsure else "provisional"}
