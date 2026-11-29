# EXP-020c: raster-faithful exposure policy for RT (M0.1 LIGHT3, Preview3 acceptance P3-2)

Status: negative for the default (no policy met the acceptance rule); opt-in cvar kept. Date 2026-11-29.

## Question
RT auto exposure makes intentionally dark areas 2-8x brighter than Vulkan raster and undoes the storm
darkening of `srt_iAnimatedBlendMode` (SE1 raster has no eye adaptation). Can a fixed or narrowly
clamped exposure be a raster-faithful default? Accept only if (a) no scene is worse than mode 0 by more
than 10 % and (b) dark scenes are within 1.5x of raster.

## Change [SRC]
Engine `m01/light3` a20c0764 (from `m01/integration` f68cca28), TFE and TSE identical. New cvars, applied
per frame in `SSRT.cpp` after the per-level tonemapping tuning keys (so `CustomInfo` level resets cannot
undo it); RTGL1 untouched.
- `srt_iExposureMode`: 0 auto (default, unchanged), 1 fixed `srt_fExposureFixed` (min = max log luminance),
  2 auto in `srt_fExposureFixed +- srt_fExposureClamp`.
- Cost: two float assignments per frame, no GPU work or shader change. FPS was not measured separately
  [ASM: zero cost by construction].

## Method [EXP]
R1 harness (`-FixBin`, INT overlay), frozen checkpoints at game time 3, capture at 35 s, 8 scenes, enhanced
textures. Reference = Vulkan enhanced raster. Metric per scene: luma ratio RT/raster of the window capture
(central 90 %, linear Rec.709), error = |ln ratio|. Mode 0 captures reused from the INT release-stage
runs (same code path) where they exist, new runs for the two added scenes. TSE 1_0 has no coop start marker
and was not usable by the harness.

## Results (ratio RT/raster, error in brackets)
| scene | mode 0 | fixed -2 | fixed -1.5 | fixed -1 | fixed 0 | fixed +1 | mode 2 (-1 +-1) |
|---|---|---|---|---|---|---|---|
| TFE 06 outdoor | 1.92 (.65) | 1.28 (.25) | .84 (.17) | .87 (.14) | .61 (.50) | .39 (.94) | .98 (.02) |
| TSE 1_3 outdoor | 1.49 (.40) | 1.13 (.12) | .89 (.11) | .90 (.11) | .75 (.28) | .60 (.51) | .98 (.02) |
| TFE 01 storm start | 1.95 (.67) | .93 (.07) | .67 (.40) | .54 (.61) | .31 (1.19) | .16 (1.84) | .88 (.12) |
| TFE 03 tomb corridor (dark) | 11.8 (2.47) | 4.85 (1.58) | 3.79 (1.33) | 3.08 (1.13) | 2.10 (.74) | 1.57 (.45) | 4.78 (1.56) |
| TSE 3_1 cave (dark) | 3.69 (1.31) | 1.16 (.15) | .87 (.14) | .62 (.48) | .33 (1.12) | .18 (1.70) | 1.19 (.17) |
| TSE 1_2 spawn cave (dark) | 8.10 (2.09) | 3.48 (1.25) | 2.80 (1.03) | 1.96 (.67) | 1.06 (.06) | .60 (.51) | 3.63 (1.29) |
| TSE 2_1 torch corridor (dark) | 7.64 (2.03) | 2.63 (.97) | 1.98 (.68) | 1.44 (.36) | .78 (.25) | .45 (.81) | 2.67 (.98) |
| TFE 04 room | 2.57 (.94) | 1.03 (.03) | .80 (.22) | .65 (.43) | .44 (.81) | .33 (1.11) | 1.01 (.01) |
| mean error | 1.320 | 0.551 | 0.511 | 0.490 | 0.619 | 0.982 | 0.524 |

Mode 0 numbers are larger than the 2.1-3.7x quoted at INT because this metric uses whole-window luma
including very dark pixels.

## Findings
1. Every fixed value and mode 2 is better than mode 0 on every scene in mean terms; the minimum mean
   error is a fixed value near -1 (0.49), and -2 or mode 2 are within 7 %. Rule (a) holds for fixed -2 to -1
   and mode 2 (no scene worse than mode 0).
2. The storm is restored: TFE 01 at fixed -2 is 0.93x, at mode 2 0.88x, versus 1.95x with auto exposure.
   The storm darkening is therefore not lost in RT; auto exposure compensated it away.
3. Rule (b) fails for every policy. The dark scenes need opposite constants: TFE 03 needs about +1 or more
   (1.57x at +1) while TSE 3_1 needs about -2 to -1.5 (0.33x at 0, 0.18x at +1). The spread is more than
   3 EV, so no single constant, and no clamp around one, serves both. Mode 2 cannot go darker than its
   upper bound, so TFE 03, TSE 1_2 and TSE 2_1 stay 2.7-4.8x.
4. Root cause: the residual is per-level RT radiance (interior light energy, dark interiors lit more than
   raster) rather than the eye adaptation. Exposure only moves all scenes together. Per-level exposure is
   excluded by the method rules.

## Decision
Default stays `srt_iExposureMode = 0`. The cvar is kept as an opt-in; `1` with `srt_fExposureFixed=-2`
or `2` with `-1 +-1` gives raster-faithful outdoor and storm scenes (0.88-0.98x) with no cost. If the lead
wants a default change that ignores rule (b), mode 2 at -1 +-1 is the best candidate (every scene at or
below mode 0 error, outdoor/storm/room within 0.12 of raster). Open: dark interiors (TFE 03, TSE 1_2,
TSE 2_1) need a lighting fix (energy of legacy lights or fill), tracked with RD-016.

## Evidence
Local only: harness runs `l3-<scene>-<tag>` under the R1 runs directory, scripts under
`G:\sstre-tmp\light3\scripts` (`session.ps1`, `table.py`, `luma.py`), ledger track LIGHT (stage dev).
