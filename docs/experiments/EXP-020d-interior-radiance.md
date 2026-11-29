# EXP-020d: why RT interior radiance differs per level (M0.1 LIGHT4, RD-016)

Track LIGHT (LIGHT4), 2026-11-29. Engine branch `m01/light4` from `m01/integration` @ 68e9385d.
Evidence labels: [SRC] source, [EXP] measured, [DOC] documented, [ASM] assumption.

## Question

With the clamped exposure (EXP-020c, mode 2), TFE `03`, TSE `1_2` and TSE `2_1` stay 2.7-4.8x
brighter than Vulkan raster while TSE `3_1` is near or below raster: more than 3 EV of
disagreement between levels, so no single exposure fixes it. Which RT light contribution
causes the per-level difference, and is there a universal correction? Also: is RDF-022
(TSE `2_1` marker 1 black in RT) the same cause?

## Method [EXP]

- R1 harness (`-FixBin`, INT overlay, enhanced textures), frozen checkpoints at game time 3,
  capture at 35 s, 1600x900. Fixed exposure for every RT run (`srt_iExposureMode 1`,
  `srt_fExposureFixed -1`), so luma ratios compare radiance, not eye adaptation.
- Every varied persistent cvar is reset in each run's script (the runtime keeps a
  `PersistentSymbols.ini` between runs).
- Metric: linear Rec.709 luma ratio RT / Vulkan raster over the frame **with the HUD rows and
  the centre text band masked**. The masked metric matters for TFE: the RT build shows the
  flashlight hint text ("Press a Flashlight button ...") on TFE levels and raster does not.
  On the very dark TFE `03` frame that text alone is about as bright as the whole raster
  frame; EXP-020c's 4.78x for `03` is partly that text (unmasked here 3.08x, masked 2.37x
  at the same exposure).
- Per-contribution A/B, one switch at a time:

| Tag | Switch | Removes |
|---|---|---|
| base | none | (reference, branch head defaults except exposure) |
| noleg | `srt_iLightDebug 2` | all legacy-converted lights (EXP-020 conversion) |
| nogi | `srt_iMaxBounceShadows{SphereLights,DirectionalLights,Spotlights} 1` | light-source contribution in indirect bounces (RTGL1 evaluates a light at bounce `i` only if `i < maxBounceShadows`, [SRC] `RaygenCommon.h:376,505,848`) |
| direct | nogi + `srt_fFixSkyIntensityGlobal 0` | additionally the sky in bounces (the multiplier only scales the indirect sky, [SRC] `getSky`) |
| nofill | `srt_fLegacyAmbientLightIntensity 0` | legacy fill ("ambient") lights |
| ff1 / ff3 / ff7 | `srt_iLightFalloffFix 1 / 3 / 7` (new) | see the change below |
| ff3p1 | ff3 + `srt_fLightSphColorPow 1` | tests a gamma-curve change of light colours |
| ff7k2 | ff7 + static light intensity x2 (legacy point, legacy fill, original, potential) | calibration candidate |
| vklo | Vulkan raster, `wld_bRenderTextures 0` | raster light-only view (SE1 shadow-map light level) |
| vkb / vknda / vknoa | Vulkan raster with `m01/light4` binaries, `shd_iDebugAmbient 0 / 2 / 3` (new, debug) | SE1 directional ambient / plus sector ambient |

Scenes: the five interior checkpoints of EXP-020c (`03` m8, `1_2` m1, `2_1` m3, `3_1` m20,
`04` m6), RDF-022 (`2_1` m1) and the outdoor control `06` m2.

## Results [EXP]

### Contribution split (ratio RT / raster, masked)

| Scene | base | noleg | nogi | direct | nofill | ff1 | ff3 | ff7 | ff3p1 | ff7k2 |
|---|---|---|---|---|---|---|---|---|---|---|
| TFE 03 tomb stair corridor | 2.37 | 0.07 | 2.20 | 2.20 | 2.36 | 1.31 | 1.32 | 1.30 | 3.28 | 2.45 |
| TSE 1_2 spawn cave | 1.91 | 0.01 | 1.81 | 1.81 | 0.44 | 0.48 | 0.49 | 0.48 | 0.62 | 0.92 |
| TSE 2_1 torch corridor | 1.42 | 0.06 | 1.21 | 1.21 | 1.20 | 0.58 | 0.58 | 0.58 | 1.19 | 1.04 |
| TSE 3_1 cave | 0.67 | 0.01 | 0.63 | 0.63 | 0.17 | 0.27 | 0.27 | 0.27 | 0.46 | 0.50 |
| TFE 04 room | 0.54 | 0.24 | 0.49 | 0.49 | 0.53 | (0.81, invalid) | 0.25 | 0.26 | 0.42 | 0.40 |
| TSE 2_1 m1 (RDF-022) | 1.02 | 0.02 | - | - | - | - | 0.69 | 0.69 | - | 1.31 |
| TFE 06 outdoor | 0.88 | - | - | - | - | - | 0.88 | 0.88 | - | 0.88 |
| mean abs ln ratio (all rows) | 0.43 | | | | | | 0.68 | 0.68 | 0.70 | 0.43 |

The `04` ff1 capture is invalid: a different HUD state (weapon selector open, no light-count
log line at frame 300); ff3 on the same scene behaves as expected. Repeatability: base
reproduces EXP-020c's fixed -1 values within 2 % (1_2 1.96 vs 1.96, 04 0.66 vs 0.65, unmasked).

### Light inventory at the checkpoints (`srt_bLightInventory`) [EXP]

| Scene | Lights uploaded (frame 300) | Dropped static lights in the world: mean hot spot / fall-off | Fall-off multiplier (world tuning) | Polygons with directional ambient |
|---|---|---|---|---|
| 03 | 588 legacy point, 6 potential | 0.11 | 1.5 (untuned default) | 17 / 4743, no directional light |
| 1_2 | 20 original, 528 legacy point, 287 legacy fill | 0.02 / 0.05 (fill) | 1.5 | 4536 / 11430 |
| 2_1 m3 | 5 original, 79 legacy point, 25 legacy fill | 0.04 | 1.5 | 3613 / 9899 |
| 3_1 | 13 original, 57 legacy point, 139 legacy fill | 0.20 / 0.19 | 1.5 | 4837 / 8962 |
| 04 | 12 original, 101 legacy point, 1 potential | 0.13 | 2.0 (tuned) | 1422 / 7316 |

No scene hit the 1024 light budget. Sector ambient: 1-10 sectors per world.

### Per-pixel: RT / raster by SE1 light level [EXP]

Ratio binned by the raster light-only value (gamma) of the same pixel:

| Scene | config | L < 0.1 | 0.1-0.2 | 0.2-0.35 | 0.35-0.5 | 0.5-0.75 |
|---|---|---|---|---|---|---|
| 1_2 | base | 5.89 | 3.66 | 2.21 | 1.37 | - |
| 1_2 | ff3 | 0.50 | 0.45 | 0.50 | 0.49 | - |
| 2_1 m3 | base | 3.26 | 2.04 | 1.15 | 0.72 | - |
| 2_1 m3 | ff3 | 0.91 | 0.64 | 0.45 | 0.50 | - |
| 3_1 | base | 3.07 | 1.33 | 0.91 | 0.74 | 0.53 |
| 3_1 | ff3 | 0.49 | 0.34 | 0.33 | 0.26 | 0.22 |
| 03 | base | 9.35 | 6.80 | 4.00 | 2.73 | 2.73 |
| 03 | ff3 | 8.15 | 6.06 | 3.03 | 1.68 | 1.64 |

With the upstream fall-off, every scene is 3-9x too bright where SE1 is dark and too dark
where SE1 is bright: RT spreads each light far beyond SE1's range. With the fall-off fix the
TSE curves are flat (1_2: 0.45-0.50 at every level), that is, RT then reproduces SE1's light
*distribution* and differs only by a per-scene constant.

### Raster ambient A/B (hold 4) [EXP]

Vulkan raster with `shd_iDebugAmbient` 0 / 2 (no directional ambient) / 3 (also no sector ambient), same checkpoints, masked luma relative to the unmodified raster (vkb is the control: 1.000 +- 0.001):

| Scene | no directional ambient (2) | no dir. + no sector (3) | Directional-ambient share of raster luma |
|---|---|---|---|
| TFE 03 | 1.000 | 1.000 | 0 % |
| TSE 1_2 | 1.000 | 1.000 | < 0.1 % |
| TSE 2_1 m3 | 0.999 | 1.000 | < 0.1 % |
| TSE 3_1 | 1.000 | 1.000 | < 0.1 % |
| TFE 04 | 0.556 | 0.556 | 44 % |

Sector ambient contributes nothing at any checkpoint. In TFE `04` the raster is 44 % directional ambient; RT base 0.54x raster becomes 0.97x raster-without-ambient, that is, RT's direct light already matches SE1 and the whole `04` deficit is the missing ambient.

## Analysis

### Light model comparison [SRC]

- SE1 shadow maps: per light `N.L x ramp(d)` with `ramp = 1` inside the hot spot and linear
  to 0 at the fall-off distance `ls_rFallOff` (an absolute distance), in shadow-map bytes
  (`Light/LayerMixer.cpp`, `AddDiffusionPoint`: intensity `(1/d - 1/f) x D` with `D = d cos`).
  Layers add in bytes and saturate at 255; the texture is then modulated 2x in gamma space.
  In linear light that is about `(2 x sum(c x N.L x ramp))^2.2`.
- RT (Serious-Engine-RT conversion + RTGL1): per light `c^2.2 x N.L x ((z - d) / (z - r))^2`
  with `z = (hot spot + fall-off) x original_light_sph_falloff_multiplier` and `r` = 5 % of
  the hot spot ([SRC] `RTLights.cpp`, RTGL1 `RaygenCommon.h:606-608`). Lights add linearly.
- Energy of one light over a plane or a surrounding shell, RT relative to SE1's linearised
  ramp (`ramp^2.2`), for hot spot / fall-off ratios 0-0.9 (numerical integration):

  | z | energy RT / SE1 |
  |---|---|
  | (h + f) x 1.5 (upstream default, every untuned TFE world and every TSE world) | 1.6-4.2 |
  | (h + f) x 1 | 0.73-1.26 (about 1.0-1.2 for the measured ratios 0.02-0.2) |
  | f | 0.14-1.17 |

  So `z = h + f` already matches SE1's energy; the per-world multiplier 1.5 adds 2-4x and,
  worse, puts that energy where SE1 has none (far tails, neighbouring rooms).

### Ranked causes

| Rank | Cause | Effect at the checkpoints | Evidence |
|---|---|---|---|
| 1 | **Fall-off multiplier 1.5 on legacy (and original) static lights.** Upstream's per-world `original_light_sph_falloff_multiplier` is 1.5 wherever a world is not tuned; EXP-020's conversion inherited it. | 2.0-4.0x too much light in the TSE interiors (1_2 x3.9, 2_1 x2.4, 3_1 x2.5, 03 x1.8); 3-9x in the darkest pixels; it also makes the error depend on the scene's light layout. | ff3 vs base, per-pixel table, energy table [EXP+SRC] |
| 2 | **SE1 ambient terms with no RT counterpart** (directional-light ambient on flagged polygons, sector ambient). | **Refuted for TSE and 03, confirmed for TFE 04.** Flagged polygons do not mean visible ambient: TSE 1_2/2_1/3_1 carry < 0.1 % directional ambient and 0 sector ambient in the raster; 03 has none. Only 04 (44 %) is ambient-dominated, and there it explains the whole deficit (RT 0.97x of raster without ambient). | vkb/vknda/vknoa [EXP], inventory |
| 3 | **Fill lights shadowed and N.L-weighted in RT** (SE1: neither). Fill lights carry 75 % of the RT light in 1_2 and 3_1, 16 % in 2_1, none in 03/04. | lowers fill-lit scenes; part of the 3_1 deficit | nofill [EXP]; EXP-020 open item 1 [SRC] |
| 4 | Gamma-space accumulation and saturation in SE1 (layers add in bytes, then 2x and display gamma) vs linear sums in RT | scene-dependent constant of unknown size; cannot be reproduced per light | [SRC]; ff3p1 (changing the colour curve makes the spread worse) [EXP] |
| 5 | RT indirect bounces of light sources | +5-15 % (2_1 15 %) | nogi [EXP] |
| 6 | Sky in interiors | 0 % | direct vs nogi [EXP] |
| 7 | Albedo / textures | same textures in both renderers, same modulation; not a per-level factor | [SRC] (not measured separately) |

Potential (fire-model) lights are not a factor at these checkpoints: ff7 (adds bit 2) equals ff3.

### RDF-022 (TSE `2_1` marker 1 black in RT)

Same cause as RDF-001 and already fixed by EXP-020's conversion: the frame is lit 96 % by
legacy-converted lights (noleg 0.02x). With the integration head (`srt_iLegacyLights 3`) the
frame is 1.02x raster (base), 0.69x with the fall-off fix and 1.31x with ff7k2. The black
frame in the register was measured on preview2 and on the FOGA build, both without the
conversion. Proposed register status: fixed by `srt_iLegacyLights` (m01/light, in
`m01/integration`).

## Proposed universal correction

1. **Fall-off fix (`srt_iLightFalloffFix 3`, or 7 with potential lights): recommended as the new default.** It removes the dominant cause (rank 1), is free at run time, needs no RTGL1 change and no per-level data, and makes RT reproduce SE1's light distribution (flat per-pixel ratio 0.45-0.50 in 1_2). Alone it lowers the level (mean abs ln 0.68 versus 0.43 for base) because the old 1.5x excess was accidentally compensating other missing light.
2. **Calibration: static lights x2 on top (ff7k2): recommended companion.** Mean abs ln 0.43 (equal to base but with the right distribution), TSE 1_2 0.92, 2_1 1.04, RDF-022 scene 1.31; residuals 03 2.45x and 3_1/04 0.40-0.50x are per-scene constants. Exposure mode 2 (EXP-020c) stays on top for the rest.
3. **RD-016 B (directional/ambient term in RTGL1): do not do it for the TSE levels.** Measured ambient share is < 0.1 % there. It would only fix TFE-style rooms with directional ambient (04: 44 %), so it is a TFE-only follow-up, not a universal correction; defer until the owner wants TFE `04`-type rooms brighter.
4. Remaining residual: 3_1 (fill lights shadowed/N.L-weighted in RT, rank 3) and 03 (untuned worlds, no calibration data); per-level tuning stays out.

**Default recommendation:** ship 1 + 2 together (falloff fix 3, static x2) behind the existing cvars, keep exposure mode 2 as the separate default decision, and do not implement RD-016 B now. Proposed register status for RDF-022: fixed by `srt_iLegacyLights`.

## Change (`m01/light4`, not pushed; TFE and TSE identical)

| Commit | Content |
|---|---|
| `97949bb7` | `srt_iLightFalloffFix` (default 0, persistent): bit 0 legacy-converted lights, bit 1 Serious-Engine-RT original static lights use fall-off `(hot spot + fall-off) x srt_fLightFalloffFixMultiplier` (default 1) instead of the per-world multiplier; the inventory prints the mean hot-spot ratio and both multipliers |
| `08e0392b` | bit 2: potential lights that re-emit a dropped static light keep that light's range (no 5 m minimum) |
| `fd50ebd2` | `shd_iDebugAmbient` (raster debug, default 0, non-persistent): drop sector (bit 0) / directional (bit 1) ambient when shadow maps are mixed |

Defaults unchanged. Cost: none at run time (one multiplier per light, CPU); outdoor `06`
unchanged (0.88x in every config). No RTGL1 change. No per-level data.

## Coverage

| Item | Status |
|---|---|
| 7 checkpoints x RT A/B (base, noleg, nogi, direct, nofill, ff1, ff3, ff3p1, ff7, ff7k2) | executed (holds 1-3, research stage, ledger track LIGHT, question "LIGHT4 ...") |
| Raster light-only (5 checkpoints), raster ambient A/B (5 x 3) | executed (holds 2, 4; hold 4 run 2026-11-29 17:2x) |
| Vulkan raster references | reused (R1 / INT / LIGHT3 captures, same runtime) |
| `04` ff1 | invalidated (HUD state differs, no light-count line) |
| OpenGL raster | skipped: the RT change is in `Engine/Raytracing`; the raster debug cvar is off by default |
| Auto exposure / mode 2 with the fix, demo FPS | deferred (default-change decision first) |

Evidence (local only): runs `l4-<scene>-<tag>` under the R1 runs directory; scripts, scene
list and logs under `G:\sstre-tmp\light4`.
