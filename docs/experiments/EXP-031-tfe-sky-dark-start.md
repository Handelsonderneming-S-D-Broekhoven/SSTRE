# EXP-031: TFE 01 storm too dark in RT and RT-only sky trailing

| | |
|---|---|
| Track | SKY |
| Stage | dev (owner retest of 0.1.0-preview4, Preview4.1 blockers) |
| Defects | RDF-023 (storm too dark in RT), RDF-024 (RT-only sky trailing); pumping/flicker = RDF-025 (LIGHT5) |
| Builds | preview4 (`m01/preview4` 78e93eb2, RTGL1 ae157d8), preview3 (68e9385d), preview2 (7eeed884); fix branch `m01/sky` |
| Fix commits | `0f79aa8d` (sky order cvar + diagnostics), `03baf5e5` (storm model selection), `757f9940` (sky order default 1) |
| Status | Both fixes verified in TFE 01 (2026-11-30); regression and FPS check in section 5 |

## 1. Reproduction [EXP]
- TFE `01_Hatshepsut`, first load. The level starts with an intro, then the arrival cutscene in which the storm builds up (world blending 8 alpha 0 -> 255, blending 9 shade 255 -> 64), then gameplay in the full storm. The storm is level design (StormController starts it, a gameplay timer stops it).
- Harness: 1600x900 window, RTX 4070, native resolution, no upscaler (the preview4 launcher default). Persistent cvars are restored from the preview4 game folder before every run. Masked linear luminance (HUD and side margins masked).

## 2. RDF-023 root cause: the storm is darkened twice [SRC + EXP]
- The world tuning for `01_Hatshepsut` (migrated from Serious-Engine-RT) enables `sun_depends_on_clouds` and `skybox_depends_on_clouds`: the RT sun is scaled by (1 - storm-cloud opacity) and the sky light by up to 0.05, with the opacity read from the storm-cloud sky layer (`CustomInfo::OnSkyBrushAdd`). No other TFE or TSE world uses it.
- Preview3 added a generic storm hook (FXT2, `CustomInfo::GetStormShadeScale`): the luminance of world blending 9 (about 0.048 at full storm) scales the RT sun (`RTLights.cpp`) and the sky multiplier (`SSRT.cpp`). Both model the same SE storm and were multiplied: the diagnostic line shows the sky multiplier falling from 0.5 to 0.001 and the sun at 0.
- The exposure clamp of `srt_iExposureMode 2` (exposure x1..x4) cannot compensate a drop of that size.
- Preview3 has the same storm and sky code as preview4 [SRC]. Preview2 has only the cloud model.
- Fix `03baf5e5`: `srt_iAnimatedBlendMode` selects one model: 0 = cloud model only (preview2), **1 = shade scale only (default)**, 2 = both (preview3/4 behaviour, diagnostic). The persisted preview4 value is 1, so existing configs get the fix without a cvar change.

### Verification (run s2, full storm, world frozen at game time 180 s) [EXP]

| config | masked luma | top band (sky) | dark pixels | RT/Vulkan | sky multiplier |
|---|---|---|---|---|---|
| Vulkan raster | 0.0280 | 0.0083 | 22 % | 1 | - |
| RT preview4 | 0.0025 | 0.0023 | 97 % | 0.09 | 0.001 |
| RT fix, mode 2 (stacked, = preview4) | 0.0025 | 0.0023 | 97 % | 0.09 | 0.001 |
| RT fix, mode 0 (cloud model only) | 0.0038 | 0.0031 | 90 % | 0.14 | 0.025, sun 0 |
| **RT fix, mode 1 (default)** | **0.0136** | **0.0108** | **42 %** | **0.49** | 0.024 |

- Mode 1 is 5.4x brighter than preview4, and the sky is visible again in the storm. The unfrozen repeat (run s3b, lightning active) gives 0.0134-0.0137 against Vulkan 0.0273-0.0280.
- Mode 2 on the fix build reproduces preview4 exactly, which confirms that the stacking is the cause. Mode 0 alone stays too dark because the cloud model sets the sun to 0.
- The remaining gap to Vulkan (0.49) is in the scene, not the sky (the RT top band is slightly brighter than Vulkan). Any further lift belongs to the exposure work (LIGHT5, RDF-025).

## 3. RDF-024 root cause: a translucent sky layer hides the opaque sky [SRC + EXP]
- The RT layer rasterizes all background brushes every frame. Every layer writes depth, and the batch order follows a texture/blend sort. The diagnostic shows the translucent storm-cloud dome uploaded before the opaque sky parts in every frame (21 opaque layers after it in TFE 01).
- The RTGL1 sky pass clears depth but not colour (attachment load op LOAD), and primary rays re-use the sky albedo. Where the depth-writing translucent dome hides the opaque sky, the dome blends over albedo left from earlier frames. While the camera turns, the sky band shows ghost copies of the background and smeared clouds.
- SE draws the background opaque polygons first, then the background models, then the translucent background polygons sorted back to front without depth write (`CRenderer::DrawToScreen`).
- Fix: `srt_iSkyLayerOrder` 1 = the SE order (translucent background parts deferred, far to near, blended layers without depth write; background particles last), `0f79aa8d`. **Default 1 since `757f9940`**; 0 keeps the Serious-Engine-RT order for comparison.

### Verification (runs s3c, s3d: turn right in the full storm) [EXP]
- Input: keyboard turn (Turn Right bound in the private runtime copy), shots during the turn. Earlier attempts (s3, s3b) did not turn: the Turn Right button has no default key, and a console-set `ctl_bTurnRight` is overwritten by the per-player control copy in `CGame`.
- 60 deg/s (s3c): no visible trailing in either order.
- 180 deg/s (s3d): preview4 and order 0 show ghost copies of the background columns and cliffs in the sky band, and streaked clouds, in every turn frame. Order 1 shows none in any turn frame. The static views of order 0 and 1 match (s2: identical luminance).

## 4. Open follow-ups (not Preview4.1 blockers)
- RT sky parity: the directly visible RT sky is the raw rasterized layer albedo. SE darkens background polygons that use the blending-9 shade layer (2x modulate), so in the storm the RT sky and the distant cliffs are brighter than in raster (turn frames facing the open sky: mean grey 66 RT vs 46 Vulkan). Candidate: apply the shade-layer modulation to the RT sky layer colour in the engine sky upload. Proposed as a new RDF.
- RTGL1 robustness (lead-coordinated, may go upstream): clear the sky albedo before the sky pass, so pixels that no sky layer covers cannot keep stale content.

## 5. Regression and performance
- Regression (run s4, explicit order 0 against the built-in default, 757f9940) [EXP]: TFE `02_SandCanyon` (marker 2) and TSE `1_1_Palenque` have no translucent sky layer, so both orders render the same (masked luminance within 0.002). TSE `1_0_InTheLastEpisode` has one translucent sky layer (32 opaque layers after it in order 0, 0 with the default): the sky renders correctly with the default; the two runs reach the intro cinematic at different times, so the frames are not pixel comparable. The debug line confirms the built-in default (order 1) when no cvar is set. The storm model (mode 1) leaves the sky multiplier at 0.5 outside storms (TFE 02, TSE 1_0, TSE 1_1).
- FPS (TFE d1 demo, RT 2560x1440 native, vsync off, 5 runs + warm-up, EXP-029 settings, quiet ticket) [EXP]:

| cell | valid | FPS | CV |
|---|---|---|---|
| preview4 runtime, repeat 1 | 5/5 | 58.2 | 2.2 % |
| `m01/sky` 757f9940 | 5/5 | 58.0 | 0.7 % |
| preview4 runtime, repeat 2 | 5/5 | 57.4 | 1.6 % |
| `m01/sky` 757f9940 (first batch) | 5/5 | 58.2 | 1.3 % |

- The difference (+0.2 % against the preview4 mean of 57.8) is inside the run-to-run CV: no measurable cost. EXP-029 measured preview3 at 56.7 FPS in the same cell. The first preview4 batch was invalid (foreign CPU load 31-38 % of the machine) and was repeated.

## 6. Coverage
- Executed: s2 (6 configs), s3b (3; turn failed, storm luminance repeat), s3c (3), s3d (3), s4 (6), perf (4 cells x 5 runs). Invalidated: one s3d attempt (plan path error before any launch) and the first preview4 perf batch (foreign load). Earlier, paused session: s1, s1c, s3 (inconclusive).
- Skipped: preview2 storm capture (p3 = p4 by source; not needed for the fix verdict).
