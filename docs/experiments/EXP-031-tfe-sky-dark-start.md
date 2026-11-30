# EXP-031: TFE 01 storm too dark in RT and RT-only sky trailing (WIP)

| | |
|---|---|
| Track | SKY |
| Stage | dev (owner retest of 0.1.0-preview4) |
| Defects | proposed RDF-023 (storm too dark in RT), RDF-024 (RT-only sky trailing); pumping/flicker = RDF-025 (LIGHT5) |
| Builds | preview4 (`m01/preview4` 78e93eb2, RTGL1 ae157d8), preview3 (68e9385d), preview2 (7eeed884); fix branch `m01/sky` |
| Status | **WIP, paused 2026-11-30 01:30 CET (owner pause).** Root cause of RDF-023 confirmed; fix built but not yet verified in a capture. RDF-024 fix candidate built, A/B in progress |

## 1. Reproduction [EXP]
- TFE `01_Hatshepsut`, first load, standing still. The level starts with an intro (~95 s game time), then the arrival cutscene in which the storm builds up (world blending 8 alpha 0 -> 255, blending 9 shade 255 -> 64, game time ~125-140 s), then NETRICSA (~174 s). The storm is level design (StormController starts it, a gameplay timer stops it).
- Masked linear luminance (HUD masked) at 1600x900, same moment, RT vs Vulkan raster:

| moment | Vulkan | RT preview4 | RT/Vulkan |
|---|---|---|---|
| arrival cutscene, storm building | 0.023 | 0.0057 | 0.25 |
| arrival cutscene, full storm | 0.012-0.018 | 0.0020-0.0027 | 0.11-0.23 |
| gameplay after NETRICSA, full storm | 0.028 | 0.0023 | 0.08 |

- In RT the sky is black during the storm, in Vulkan it shows grey storm clouds; the weapon is hardly visible in RT.

## 2. RDF-023 root cause: the storm is darkened twice [SRC + EXP]
- The world tuning for `01_Hatshepsut` (migrated from Serious-Engine-RT) enables `sun_depends_on_clouds` and `skybox_depends_on_clouds`: the RT sun is scaled by (1 - storm-cloud opacity) and the sky light by up to 0.05, with the opacity read from the storm-cloud sky layer (`CustomInfo::OnSkyBrushAdd`, a texture-name check). No other TFE or TSE world uses it.
- Preview3 added a generic storm hook (FXT2, `CustomInfo::GetStormShadeScale`): the luminance of world blending 9 (about 0.048 at full storm) scales the RT sun (`RTLights.cpp`) and the sky multiplier (`SSRT.cpp`). Both model the same SE storm and were multiplied: the diagnostic line shows the sky multiplier falling from 0.5 to 0.001 and the sun at 0.
- The exposure clamp of `srt_iExposureMode 2` (exposure x1..x4) cannot compensate a drop of that size. The storm checkpoint in EXP-020c (marker 1, frozen at 3 s) was taken before the storm starts, so it did not cover this case.
- Preview3 has the same storm and sky code as preview4 [SRC]. Preview2 has only the cloud model.
- Fix `03baf5e5`: `srt_iAnimatedBlendMode` 0 = cloud model only (preview2), 1 = shade scale only (new default), 2 = both (preview3/4 behaviour, diagnostic). **Verification pending.**

## 3. RDF-024 (RT-only sky trailing) [SRC + EXP, fix pending verification]
- The RT layer rasterizes all background brushes every frame. Every layer writes depth, and the batch order follows a texture/blend sort. The diagnostic shows the translucent storm-cloud dome uploaded before all opaque sky parts in every frame (18-50 opaque layers after it).
- The RTGL1 sky pass clears depth but not colour (attachment load op LOAD), and primary rays re-use the sky albedo. Pixels whose opaque sky is hidden by the depth-writing translucent dome keep stale albedo from earlier frames: black sky at first, smears when the camera turns. Sky motion vectors (infinite-point motion) are correct for a static sky and are not the cause.
- SE draws the background opaque polygons first, then the background models, then the translucent background polygons sorted back to front without depth write (`CRenderer::DrawToScreen`).
- Fix candidate `0f79aa8d`: `srt_iSkyLayerOrder` 1 = the SE order (translucent background parts deferred, far to near, blended layers without depth write; background particles last). Default still 0 until verified. RTGL1 follow-up proposal: clear the sky albedo before the sky pass.

## 4. Pending
- s2 storm A/B (Vulkan, preview4, fix, fix + sky order, cloud model only, preview2), s3 trailing A/B (order 0/1, motion-vector view), s4 regression (TFE 02, TSE 1_0, TSE 1_1), FPS check on the TFE 01 demo (5 runs, against EXP-029).
