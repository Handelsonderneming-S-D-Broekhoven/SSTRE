# EXP-032b: Foliage fixes F2 (RT raster alpha test) and F3 (ringing clamp) for Preview4.1

| | |
|---|---|
| Track | FOL2 |
| Stage | dev (staged testing, owner issue #26) |
| Work package | POC-129 (RDF-028), amendment to [EXP-032](./EXP-032-foliage-alpha.md) |
| Owner decision | F2 and F3 approved for implementation and targeted inclusion in Preview4.1 (owner, SSTRE #58, relayed by the lead) |
| Status | **Final (dev).** Both changes implemented, validated independently and together |
| Date | 2026-11-30 |

Evidence labels as in the [README](./README.md). Captures, crops and per-texture tables are local only (GATE-05); this report names levels, classes and engine identifiers only. Nothing is pushed.

## 1. Changes

| ID | Repository, branch, commit | Change | Default |
|---|---|---|---|
| F2 | RTGL1 `m01/fol2-rtgl1` `362c4c6` (from `ae157d8`, the Preview4 RTGL1) | New upload flag `RG_GEOMETRY_UPLOAD_ALPHA_TEST_ALPHA_ONLY_BIT`: `RtAlphaTest.rahit` keeps a hit of flagged alpha-tested geometry if the first layer's alpha (texture alpha times layer colour alpha) is >= 0.5. Mapped to the former reserved instance flag bit 13, so the instance layout and global uniform are unchanged. Of the 47 SPIR-V files only `RtAlphaTest.rahit.spv` differs from Preview4 | without the flag: unchanged |
| F2 | SSTRE-Engine `m01/fol2` `eacf9906` (from `m01/preview4` `78e93eb2`) | `srt_iAlphaTestMode` (persistent). 0 = previous rule everywhere. 1 = the flag on the classes SE's rasterizer alpha-tests at 0.5: `BPOF_TRANSPARENT` brush polygons and `STT_TRANSPARENT` model surfaces that do not fade. 2 = as 1, plus ray-traced `BPOF_TRANSLUCENT` cut-out polygons (alpha-blended first layer, texture alpha channel, full layer alpha). Particles, per-texture forced alpha tests and fading models keep the old rule. Static brushes take a change at the next world load | 1 (`7115c7b7`, after this validation) |
| F3 | Remaster-Toolkit `m01/fol2-toolkit` `8ebf0f4` (from `main` `a603226`) | `cutout.ringing_clamp`: the SR colour is clamped to the footprint range of the SR input (the edge-dilated source); premultiplied on texels with alpha >= 0.5, straight elsewhere, so hidden colour keeps its dilated fill. Alpha is not changed. Wired as `workflows.build(..., ringing_clamp=True)` (`alpha-merge` parameter `ringingClamp` with the SR input as third input); `ringing_clamp_default()` is true for `vegetation-cutout`, `architecture` and `terrain` with an alpha channel. `cutout.halo_report` splits the A3 halo metric into colour and alpha parts | off unless the caller enables it |

F2 and the LIGHT5 RTGL1 barrier fix (`m01/light5-rtgl1` `68257b5`) touch different files and combine without conflict.

F3 slice rebuild (local): the 38 cut-out-class entries of the slice-v2 packs (11 vegetation, 27 architecture with alpha; the TFE and TSE packs share 2) were re-processed with `cutout.ringing_clamp` on the shipped SR output and repackaged with the AssetCompiler. 35 textures change (35 raster `.tex` + 35 RT `.ktx2`); 3 architecture entries are not applied by the TSE slice plan and stay Classic. All 407 KTX2 files validate; nothing else in the slice changes.

## 2. Validation setup

- Binaries: the `m01/fol2` engine and `m01/fol2-rtgl1` build; the same binary for every arm, F2 switched by `srt_iAlphaTestMode`. The baseline arm reproduces the Preview4 capture of EXP-032 (frame difference 0.003, the run-to-run level) [EXP].
- Scenes: the EXP-032 views, Second Encounter level 1_1 marker 1 (vegetation) and First Encounter level 01 marker 1 (temple, cut-out world textures only). Frozen world, two frames per run (40 s and 50 s), 1600x900.
- Arms: RT with SSTRE textures (base, F2, F3, F2+F3, mode 2), RT with Classic textures (base, F2), Vulkan raster with SSTRE textures (base, F3) and Classic textures (reference). 16 runs in one GPU ticket, cvars reset before every run, game watchdog, R1 harness.
- FPS: E3 benchmark tool (checkpoint mode, PresentMon), RT at 1920x1080, 5 runs per variant: level 1_1 marker 1 (base, F2, F3, F2+F3) and the EXP-029 cell First Encounter level 04 marker 6 (base, F2).

Coverage: executed 16 A/B runs + 30 FPS runs (+2 warm-up); reused the EXP-032 Preview4 captures as reference; skipped OpenGL (F2 is RT-only; F3 changes texture data only, the Vulkan arm covers raster).

## 3. Results

### 3.1 F2: raster alpha-test rule in RT [SRC] [EXP]

| Run (1_1 marker 1, RT) | Frame change vs base | Where |
|---|---|---|
| SSTRE textures, mode 1 | 0.0076 (run-to-run 0.003) | only the alpha-tested tree canopies; no change on terrain, grass models, weapon, sky |
| SSTRE textures, mode 2 | 0.0077 | as mode 1 (no traced translucent cut-outs in this view) |
| Classic textures, mode 1 | 0.0091 | tree canopies |

- The change engages only on the cut-out classes. Leaves lose the bright alpha 0.25-0.5 fringe, as computed in EXP-032 (coverage +0.4 to +3.5 points per texture under the old rule, now equal to raster by construction). In the foliage crop luma rises 0.003 and the dark fraction falls 0.6 points (more background shows through, as in raster).
- On level 01 the differences between runs are animated torch flames and their light, the same in the F2 and F3 runs: no F2-attributable change (no foliage).
- No RTGL1 or validation errors, all runs watchdog ok. Vulkan unchanged (RT-only code).
- Limits: the dominant RT foliage symptoms of EXP-032 (holes and sparkle from the base-mip test, dark leaf-card undersides) are **not** fixed by F2; they need F1 (footprint LOD) and F5 (thin-surface lighting). By eye the F2 frames are hard to tell apart from the base.

### 3.2 F3: ringing clamp [EXP]

A3 halo metric (premultiplied colour + alpha against the Classic source footprint), medians over the textures [range]:

| Class | Halo (A3, total) before -> after | Colour part | Alpha part (unchanged) | Colour on texels passing the alpha test | Mean colour change (visible texels) |
|---|---|---|---|---|---|
| Vegetation (11) | 13.4 % [7.2-23.1] -> 3.6 % [1.3-5.8] | 11.7 % -> 1.2 % [0.1-1.8] | 3.1 % [1.3-5.7] | 28.0 % -> 0.3 % [0-0.6] | 0.004 |
| Cut-out architecture (25) | 7.2 % [0.3-22.1] -> 1.0 % [0-6.3] | 6.3 % -> 0.3 % [0-2.4] | 0.7 % [0-3.9] | 32.2 % -> 0.0 % [0-0.2] | 0.008 |

- The colour halo is below 2 % on every texture except one architecture texture at 2.4 %; on the texels a cut-out actually shows it is at most 0.6 %. Alpha is bit-identical (asserted per texture).
- The **total** A3 halo stays above 2 % on 10 of 11 vegetation textures and 2 architecture textures. The remainder is alpha ringing from the conservative Lanczos alpha upscale in the shipped recipe, which the approval keeps unchanged.
- In game the change is small: Vulkan frame difference 0.0012 (1_1) and 0.0036 (01), RT 0.0024; the foliage of these views is distant and minified. At texture scale the clamp removes isolated bright and dark overshoot specks at leaf and letter edges. The flattened, painterly SR look of the leaves is a property of the SR output itself and remains.
- No regression found: no dark fringes (hidden colour keeps the dilated fill; near-black hidden texels do not increase), no errors.

### 3.3 Together

F2+F3 on 1_1 RT: frame change 0.0078 vs base, the sum of the two separate effects in different places (canopy silhouettes and leaf colour). No interaction, no errors.

### 3.4 Performance [EXP]

| Cell (RT, 1920x1080, 5 runs) | Base | F2 | F3 | F2+F3 | Reference |
|---|---|---|---|---|---|
| Second Encounter 1_1 marker 1 (foliage view), mean FPS (CV) | 50.9 (1.1 %) | 50.3 (2.1 %, 4/5 valid) | 52.6 (1.7 %) | 50.3 (2.1 %) | none (new cell) |
| p99 frame time | 22.02 ms | 22.36 ms | 21.24 ms | 22.07 ms | |
| First Encounter 04 marker 6 (EXP-029 cell), mean FPS (CV) | 57.4 (0.7 %) | 57.4 (1.8 %) | n/a (no slice textures in level 04) | n/a | EXP-029 Preview3 57.7; LIGHT5 Preview4 56.9 |
| p99 frame time | 19.14 ms | 19.23 ms | | | |

All differences are inside the tool's run-to-run regression threshold (3-9 %). F2 costs at most about 1 % on the foliage view (one branch in the any-hit shader); F3 has no runtime cost by construction (same texture sizes and formats; its +3 % is noise of a separate runtime copy, F2+F3 equals F2). One F2 run was invalid (focus lost) and is excluded. VRAM unchanged (1931-1937 MiB GPU peak).

## 4. Classification of the result

| Change | Result | Reason |
|---|---|---|
| F2 | **pass** | raster semantics on exactly the raster alpha-tested classes; engages only there; no regression, no errors; FPS neutral (-1.2 % on the foliage view, 0 % on the EXP-029 cell, both inside noise) |
| F3 | **pass with a limit** | colour ringing removed (colour halo < 2 %, visible-texel halo <= 0.6 %); alpha unchanged as approved, so the total A3 halo on vegetation stays at about 3-4 % (alpha ringing); visible gain small at the tested distances; no regression; no runtime cost by construction (same sizes and formats) |

## 5. Recommended defaults and integration notes

- `srt_iAlphaTestMode` default **1** for Preview4.1, committed as `7115c7b7` (needs the RTGL1 commit; with an older RTGL1 the flag bit is ignored and the behaviour is that of mode 0). Mode 2 stays opt-in (no translucent cut-out was in the tested views).
- F3: ship the 35 rebuilt textures of the slice (local rebuild from the slice-v2 packs). Future pack builds enable `ringing_clamp` through `ringing_clamp_default()`.
- Integration: pick engine `eacf9906` + `7115c7b7`, RTGL1 `362c4c6` on top of `ae157d8` (or together with LIGHT5 `68257b5`), rebuild all 47 SPIR-V, slice files from the FOL2 rebuild. The cvar is persistent: existing user configs keep their stored value.
- Not addressed (EXP-032 F1, F5): base-mip visibility (holes, sparkle) and leaf-card lighting, which dominate the RT foliage look.

## 6. Owner-level questions

1. F3 meets the colour target but not the total A3 halo target on vegetation, because alpha is to stay unchanged. Should a later step clamp alpha ringing too (a change of the shipped alpha, small: alpha MAE about 0.01)?
2. F2 and F3 are correct and low-risk, but neither visibly changes the main RT foliage symptoms. F1 (footprint-LOD alpha test) is the fix for those; schedule for Preview5?
