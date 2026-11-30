# SPDX-FileCopyrightText: 2026 Handelsonderneming S.D. Broekhoven, trading as ITEagle Europe
# SPDX-License-Identifier: GPL-3.0-only
"""Local image and temporal comparison (numpy + Pillow). Captures are read from local folders and never copied,
uploaded or published (GATE-05); results are numbers only.

Image metrics (two same-size captures; luma = Rec.709 of linear light unless noted):
  global_luma_ev        |log2(mean luma B / mean luma A)|     exposure / brightness drift
  region_luma_ev_max    largest |per-region EV change| on a 4x4 grid
  one_minus_ssim        1 - mean SSIM of gamma-space luma (7x7 uniform window)
  ssim_region_min_loss  1 - worst regional mean SSIM (4x4 grid)
  pct_pixels_changed    percent of pixels whose sRGB luma differs by more than 8/255
Temporal metrics (a sequence of captures of a static camera, same build):
  step_p50/p95/p99/max_ev, flicker_events_per_100f, temporal_diff_p95, dup_fraction
  flicker events reuse LIGHT6's analyze6 definition (a unique frame whose log2 luma deviates from the rolling
  median of its +-3 unique neighbours by more than THR and is back within THR/2 one or two frames later).
Ghosting / temporal lag (candidate vs reference sequence with identical deterministic camera path):
  ghost_lag_fraction    share of frames that match the PREVIOUS reference frame better than the current one.
All metrics are heuristics (testing policy 7.2): they flag for review, never gate (thresholds.eval_image_metrics).
"""
from __future__ import annotations

import hashlib
import math
from pathlib import Path
from typing import Iterable, Optional, Sequence

try:
    import numpy as np
    from PIL import Image
    AVAILABLE = True
except ImportError:      # pragma: no cover - optional dependency
    np = None
    AVAILABLE = False

LUMA = (0.2126, 0.7152, 0.0722)
EPS = 1e-6


def require() -> None:
    if not AVAILABLE:
        raise RuntimeError("reg2.imgcmp needs numpy and Pillow (pip install numpy pillow)")


def load_rgb(path):
    require()
    with Image.open(path) as im:
        return np.asarray(im.convert("RGB"), dtype=np.uint8)


def srgb_to_linear(u8):
    c = u8.astype(np.float64) / 255.0
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def luma_linear(rgb):
    lin = srgb_to_linear(rgb)
    return lin[..., 0] * LUMA[0] + lin[..., 1] * LUMA[1] + lin[..., 2] * LUMA[2]


def luma_srgb(rgb):
    f = rgb.astype(np.float64)
    return f[..., 0] * LUMA[0] + f[..., 1] * LUMA[1] + f[..., 2] * LUMA[2]     # 0..255, gamma space


def downscale(y, f: int):
    if f <= 1:
        return y
    h, w = (y.shape[0] // f) * f, (y.shape[1] // f) * f
    return y[:h, :w].reshape(h // f, f, w // f, f).mean(axis=(1, 3))


def _box(y, k: int):
    """Mean over k x k windows ('valid' region) via an integral image."""
    c = np.cumsum(np.cumsum(y, axis=0), axis=1)
    c = np.pad(c, ((1, 0), (1, 0)))
    s = c[k:, k:] - c[:-k, k:] - c[k:, :-k] + c[:-k, :-k]
    return s / (k * k)


def ssim_map(a, b, win: int = 7):
    """SSIM map of two gamma-space luma planes (0..255), uniform window."""
    C1, C2 = (0.01 * 255) ** 2, (0.03 * 255) ** 2
    mu_a, mu_b = _box(a, win), _box(b, win)
    saa = _box(a * a, win) - mu_a ** 2
    sbb = _box(b * b, win) - mu_b ** 2
    sab = _box(a * b, win) - mu_a * mu_b
    return ((2 * mu_a * mu_b + C1) * (2 * sab + C2)) / ((mu_a ** 2 + mu_b ** 2 + C1) * (saa + sbb + C2))


def _grid_reduce(m, rows: int, cols: int, fn=np.mean):
    h, w = m.shape
    out = np.empty((rows, cols))
    for r in range(rows):
        for c in range(cols):
            out[r, c] = fn(m[r * h // rows:(r + 1) * h // rows, c * w // cols:(c + 1) * w // cols])
    return out


def is_blank(rgb) -> bool:
    """A capture that is (almost) a single flat colour: failed capture, black/white screen."""
    return float(rgb.std()) < 0.5


def _apply_ignore(a, b, rects):
    """Replace ignored (normalized x0,y0,x1,y1) regions of b by a's pixels so they contribute zero difference."""
    if not rects:
        return b
    b = b.copy()
    h, w = a.shape[:2]
    for x0, y0, x1, y1 in rects:
        ys, ye, xs, xe = int(y0 * h), int(math.ceil(y1 * h)), int(x0 * w), int(math.ceil(x1 * w))
        b[ys:ye, xs:xe] = a[ys:ye, xs:xe]
    return b


def compare_images(a_rgb, b_rgb, grid=(4, 4), ignore_rects: Sequence = (), ssim_scale: int = 1) -> dict:
    """Metrics between reference A and candidate B. Raises ValueError on size mismatch (caller: inconclusive)."""
    require()
    if a_rgb.shape != b_rgb.shape:
        raise ValueError(f"SIZE-MISMATCH {a_rgb.shape} vs {b_rgb.shape}")
    b_rgb = _apply_ignore(a_rgb, b_rgb, ignore_rects)
    la, lb = luma_linear(a_rgb), luma_linear(b_rgb)
    ga, gb = np.maximum(_grid_reduce(la, *grid), EPS), np.maximum(_grid_reduce(lb, *grid), EPS)
    ev = np.log2(gb / ga)
    glob = math.log2(max(float(lb.mean()), EPS) / max(float(la.mean()), EPS))
    ya, yb = downscale(luma_srgb(a_rgb), ssim_scale), downscale(luma_srgb(b_rgb), ssim_scale)
    sm = ssim_map(ya, yb)
    reg = _grid_reduce(sm, *grid)
    d = np.abs(luma_srgb(a_rgb) - luma_srgb(b_rgb))
    mse = float(((a_rgb.astype(np.float64) - b_rgb.astype(np.float64)) ** 2).mean())
    return {
        "global_luma_ev": abs(glob), "global_luma_ev_signed": glob,
        "region_luma_ev_max": float(np.abs(ev).max()), "region_luma_ev_grid": [[round(float(x), 4) for x in row] for row in ev],
        "one_minus_ssim": float(1.0 - sm.mean()), "ssim_region_min_loss": float(1.0 - reg.min()),
        "pct_pixels_changed": float((d > 8.0).mean() * 100.0),
        "psnr_db": (99.0 if mse == 0 else float(10 * math.log10(255.0 ** 2 / mse))),
    }


# --- temporal ------------------------------------------------------------------------------------------------

def rolling_median(x, k: int = 3):
    """analyze6.rolling_median (LIGHT6): median of the +-k neighbours, excluding the point itself."""
    n = len(x)
    out = np.empty(n)
    for i in range(n):
        a, b = max(0, i - k), min(n, i + k + 1)
        nb = np.concatenate([x[a:i], x[i + 1:b]])
        out[i] = np.median(nb) if len(nb) else x[i]
    return out


def flicker_events(x, thr: float):
    """analyze6.events (LIGHT6): brief single-frame excursions. Returns (event indices, high-passed series)."""
    hp = x - rolling_median(x)
    ev = []
    for i in range(1, len(x) - 2):
        if abs(hp[i]) > thr and (abs(hp[i + 1]) < thr / 2 or abs(hp[i + 2]) < thr / 2) and abs(hp[i - 1]) < thr / 2:
            ev.append(i)
    return ev, hp


def frame_hash(rgb) -> str:
    """Subsample hash used to detect the same presented frame captured twice (analyze6 'dup')."""
    return hashlib.md5(np.ascontiguousarray(rgb[::8, ::8]).tobytes()).hexdigest()


def temporal_stats(frames: Sequence, flicker_thr_ev: float = 0.02, scale: int = 2) -> dict:
    """frames: RGB arrays in capture order, static camera. Duplicates (same hash as the previous capture) are dropped."""
    require()
    uniq, last, dups = [], None, 0
    for f in frames:
        h = frame_hash(f)
        if h == last:
            dups += 1
            continue
        last = h
        uniq.append(f)
    n = len(uniq)
    out = {"n_frames": len(frames), "n_unique": n, "dup_fraction": (dups / len(frames)) if frames else 0.0}
    if n < 12:
        out["too_short"] = True
        return out
    ys = [downscale(luma_linear(f), scale) for f in uniq]
    ev = np.array([math.log2(max(float(y.mean()), EPS)) for y in ys])
    steps = np.abs(np.diff(ev))
    td = np.array([float(np.abs(ys[i + 1] - ys[i]).mean()) for i in range(n - 1)])
    events, _ = flicker_events(ev, flicker_thr_ev)
    out.update({"step_p50_ev": float(np.percentile(steps, 50)), "step_p95_ev": float(np.percentile(steps, 95)),
                "step_p99_ev": float(np.percentile(steps, 99)), "step_max_ev": float(steps.max()),
                "temporal_diff_p95": float(np.percentile(td, 95)), "temporal_diff_p50": float(np.percentile(td, 50)),
                "flicker_events_per_100f": len(events) * 100.0 / n, "flicker_thr_ev": flicker_thr_ev})
    return out


def ghost_lag(cand: Sequence, ref: Sequence, margin: float = 0.005, scale: int = 4) -> dict:
    """Temporal lag between a candidate sequence and a reference sequence of the same deterministic camera path
    (same frame count, frame i = same script time). A frame is 'lagging' when the candidate matches the previous
    reference frame better (SSIM) than the current one by more than `margin`. Static content cannot lag (margin)."""
    require()
    n = min(len(cand), len(ref))
    if n < 3:
        return {"ghost_frames": n, "too_short": True}
    c = [downscale(luma_srgb(f), scale) for f in cand[:n]]
    r = [downscale(luma_srgb(f), scale) for f in ref[:n]]
    lag, cur_s, prev_s = 0, [], []
    for i in range(1, n):
        s_cur = float(ssim_map(c[i], r[i]).mean())
        s_prev = float(ssim_map(c[i], r[i - 1]).mean())
        cur_s.append(s_cur)
        prev_s.append(s_prev)
        if s_prev > s_cur + margin:
            lag += 1
    return {"ghost_frames": n - 1, "ghost_lag_fraction": lag / (n - 1), "ssim_cur_mean": float(np.mean(cur_s)),
            "ssim_prev_mean": float(np.mean(prev_s))}


# --- folders -------------------------------------------------------------------------------------------------

def list_frames(folder, pattern: str = "*.png") -> list[Path]:
    return sorted(Path(folder).glob(pattern))


def compare_folders(ref_dir, cand_dir, pattern: str = "*.png", ignore_rects: Sequence = (), ssim_scale: int = 2) -> dict:
    """Pair captures by sorted file name. Returns per-pair metrics and the worst-case aggregate (max per metric).
    A pair with a blank capture or a size mismatch is reported in 'invalid' (inconclusive), not as a difference."""
    require()
    ra, ca = list_frames(ref_dir, pattern), list_frames(cand_dir, pattern)
    if not ra or len(ra) != len(ca):
        return {"error": "FRAME-COUNT-MISMATCH", "ref_n": len(ra), "cand_n": len(ca)}
    pairs, invalid = [], []
    for p, q in zip(ra, ca):
        a, b = load_rgb(p), load_rgb(q)
        if is_blank(a) or is_blank(b):
            invalid.append({"name": p.name, "code": "CAPTURE-BLANK"})
            continue
        try:
            m = compare_images(a, b, ignore_rects=ignore_rects, ssim_scale=ssim_scale)
        except ValueError as e:
            invalid.append({"name": p.name, "code": str(e).split()[0]})
            continue
        m["name"] = p.name
        pairs.append(m)
    agg = {}
    for k in ("global_luma_ev", "region_luma_ev_max", "one_minus_ssim", "ssim_region_min_loss", "pct_pixels_changed"):
        if pairs:
            agg[k] = max(m[k] for m in pairs)
    return {"pairs": pairs, "invalid": invalid, "aggregate": agg}


def load_sequence(folder, pattern: str = "*.png") -> list:
    return [load_rgb(p) for p in list_frames(folder, pattern)]
