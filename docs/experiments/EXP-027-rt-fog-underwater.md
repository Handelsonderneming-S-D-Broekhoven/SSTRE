# EXP-027: RT underwater medium and SE1 fog (RDF-010, RDF-006)

Status: engine fix implemented and built; visual validation pending (see Coverage). Track FOG, M0.1. RDF-006 follow-up: Addendum C.

## Questions
1. Can the RT underwater look be restored independently of the haze default (RDF-010)?
2. Can SE1 fog and haze be mapped onto an existing RTGL1 parameter without shader work (RDF-006)?

## Findings
- [SRC] The RT layer derives the camera medium from one boolean: the camera is in a sector with fog or haze, and the per-world tuning `haze` flag allows it. In that case the medium is RTGL1 water (`typeOfMediaAroundCamera`). With the preview2 default `haze = 0` the medium is always vacuum, including under water.
- [SRC] SE1 raster has no separate underwater effect in the renderer: fog/haze of the sector is the tint. The game itself decides diving from the sector content type flags (breathable for lungs, flyable). Those flags are available in the RT culling pass that already walks the viewer's sectors.
- [SRC] RTGL1 (version in use) has no fog, volumetric or in-scattering parameter. The only medium effect is Beer-Lambert transmittance `exp(-d * extinction)` for water (`waterExtinction`), plus refraction index. It is absorption only: no fog colour, no brightening, and it also switches on water refraction. Mapping SE1 fog/haze onto it would reproduce exactly the darkening beyond ~20 m that preview2 removed (EXP-018 A1).

## Change (RDF-010, branch `m01/fog`, TFE and TSE identical)
New cvar `srt_iUnderwaterMediumMode`: 0 = previous behaviour (water medium only from the haze flag); 1 = water medium also when the viewer sector content type is neither breathable nor flyable; 2 = content type only. Default is 0 (see result). Haze stays off by default; the far-field brightness of EXP-018 A1 is unaffected because only sectors that are not breathable air are affected. No per-world, per-texture or per-level data.

## RDF-006 decision
Not implementable without RTGL1 shader work, so no `srt_iLegacyFogMode` was added. Design options for the lead:
- A. Post-resolve fog composite in RTGL1 (exponential fog from the primary-ray hit distance, fog colour from SE1 fog/haze parameters): small shader change (one pass or a term in the final composite), cost estimated at well under 0.3 ms at 1080p [ASM], no extra rays. Matches raster fog behaviour (distance blend towards a colour), not volumetric.
- B. Single-scatter in the primary medium with a new medium type (fog) in the shader: more correct with lights, but needs a ray-march or analytic term per ray and denoiser interaction; higher cost and risk.
- C. Extinction only via `waterExtinction`: no shader change, but darkens, loses colour, forces refraction; rejected.
Recommendation: A, behind a cvar, default off, with a far-field brightness regression check.

## Coverage
- Built (Windows Release x64): TFE, TSE, exit 0.
- Executed: `tse-sky-1_1m0`, vk-enh and rt-enh reused from the R1 ledger, rt-enh with mode 1 run now. Result: the water medium engages (viewer sector detected), but the frame is near black (mean luma 3.4 vs 54.8 RT before and 31.7 Vulkan) because RTGL1 water extinction at the tuned density multiplier (5) absorbs everything; the tint is not the raster's. Default therefore kept at 0. A usable underwater look needs a lower density for the underwater case (follow-up) or the fog composite of option A.
- Not run: `tfe-water-09m5` (TFE), by cost; TFE code is identical.
- Not run: other levels, original textures, OpenGL/Vulkan (the change is RT-only).

## Performance
Cost of the change: one content-type lookup per viewer sector per frame (negligible, CPU). Medium selection is unchanged at the RTGL1 level.

## Follow-up: underwater extinction tuning (EXP-027b)
Data-only tuning: `water_density_multiplier` (tuning table key, default 5), `srt_iUnderwaterMediumMode = 1`, enhanced textures, R1 harness, GPU lock owner FOG.

| TSE `1_1` start, RT enh, mean luma | 5 (current) | 1.2 | 0.4 | 0.2 | RT before (mode 0) | Vulkan ref |
|---|---|---|---|---|---|---|
| luma | 3.4 | 16.3 | 27.6 | **31.4** | 54.8 | 31.7 |

A density multiplier of 0.2 puts TSE `1_1` under water at the Vulkan reference brightness (the earlier RT frame was brighter than raster because it showed sky through vacuum).

TFE `09` (marker 5, under water): RT luma 6.3 with and without the medium change (mode 1, density 0.2), Vulkan 29.9. The frame is black for an unrelated reason (dark sewer lighting, RDF-001); the medium setting does not change it, so it cannot confirm the tuning.

Decision: the TFE scene is not closer to Vulkan, so the default of `srt_iUnderwaterMediumMode` stays 0. Best value found: mode 1 with `water_density_multiplier = 0.2` for TSE. Re-check TFE `09` after the lighting fixes (RDF-001) and then flip the default in one commit with the density entry in the TSE `[defaults]` tuning.
Not run: other underwater levels; FPS (the medium type is unchanged at RTGL1 level).

## Addendum C (track FOGA): RT distance fog, design option A (RDF-006)

Status: implemented behind a cvar, default off; parity with SE1 raster not reached. Not pushed.

### Change
- RTGL1 branch `m01/foga-rtgl1` (from FXP `243b8ee`): `ae157d8` adds `RgDrawFrameInfo::pFogParams` (`RgDrawFrameFogParams`, null = no fog, previous behaviour) with up to two `RgFogLayer`s: linear colour reached at full fog, max opacity, linear/exp/exp2 of `density * distance`, distance start/end (clamped), view depth or radial distance, optional height layer (bottom/top along an up vector, constant/linear/exponential graduation averaged between camera and surface height, as the SE1 fog LUT). Applied in `CmComposition` on the exposed linear colour before tonemapping; the fog colour goes through the inverse tonemap operator, so a fully fogged pixel shows the given colour independent of exposure (no extinction-style darkening). Screen emission is attenuated, sky is not fogged. Rasterized geometry drawn into the final image with the default view-projection is fogged per fragment by the same function (new `RsRasterizerFog.frag`, shared `Fog.h`): opaque/alpha blend mixes towards the fog colour, additive fades out, multiplicative fades to white; swapchain (HUD), sky and lens flares are unchanged. No pipeline reorder; the rasterizer layout gets the global uniform as set 1. `df67d6b` fixes the copyright notice of FXP's `CmRasterGamma.comp`.
- Engine branch `m01/foga` (from `m01/fxp`): `b242cec8` `srt_iLegacyFogMode` (0 = off, default; 1 = fog and haze) passes the fog and haze of the first zoning sector that contains the camera (as `CRenderer::SetupFogAndHaze`) in raster order: fog (colour/alpha, attenuation, density, far, layer H1..H2 along the fog direction, graduation) then haze (colour/alpha, attenuation, density, near/far). `d46b5343` diagnostics: `srt_bLegacyFogLog`, `srt_fLegacyFogDebugScale` (default off). TFE and TSE identical, both build.

### Results ([EXP], research stage, vk-enh / rt-enh reused where available)
| Checkpoint | Camera sector (log) | Result |
|---|---|---|
| TSE 1_1 m0 (under water) | no fog/haze after spawn | mode 0 = rt-enh (luma 55.1 vs 54.8): null path unchanged. Mode 1 no change. The raster underwater tint is not SE1 haze |
| TSE 1_1 m1 (outdoor) | haze, exp2, near 150, far 500 | no visible haze in raster or RT (view shorter than near); no darkening |
| TSE 1_1 m5 (temple hall) | fog layer, exp, constant, camera 0.65 above the layer top | RT mode 1 shows dense ground fog; Classic-VK and vk-enh show none (vk-enh vs `gfx_bRenderFog=0`: mean difference 2.7 levels). **Worse than without** |
| TSE 3_3 m5, TFE 10 m6 | no fog/haze | no change; the raster haze there belongs to other sectors |
| TSE demo 1 (1_2) | haze layer active all demo | no visible change, no darkening |

Root cause of the mismatch [SRC]: SE1 raster fogs only polygons of fogged sectors (`SPOF_RENDERFOG`), limited to the LUT height range (`InFog`), and hazes polygons of hazed sectors when the camera is in haze or the haze is `HPF_VISIBLEFROMOUTSIDE`. A single camera-sector parameter set applied to every pixel cannot reproduce that: it fogs geometry raster leaves clear (1_1 m5) and misses fog/haze seen from outside (TFE 10 m6). Default therefore stays 0. The "darkness beyond 20 m" of preview2 does not return in any run.

Cost: TSE demo 1 RT profile, one run per side, 1600x900: 96.3 FPS (mode 0) vs 94.2 FPS (mode 1, one layer), about +0.2 ms. Scaled by pixel count to 1440p about 0.4-0.6 ms [ASM], above the 0.3 ms target; not repeated. Cheap follow-up: the inverse tonemap of the fog colour is per frame constant and can move to the CPU.

### Options for the lead
1. Per-sector fog in RTGL1: a table sector index -> fog layer set, selected per pixel with the existing `SectorIndex` framebuffer (primary hit) and per fragment for rasterized geometry; the engine passes each visible sector's fog/haze (with the SE1 visibility rules). Same pass, no reorder; estimate about 1-1.5 pd plus validation.
2. Keep option A as is (generic RTGL1 fog, engine default off) and use it only with hand-checked declarative per-world data. Not recommended (per-level data).

### Coverage
Executed: TSE 1_1 m0/m1/m5, 3_3 m5, 2_1 m1, TFE 10 m6 (fix modes 0/1, cvk once at 1_1 m5, vk-enh nofog once); TSE demo 1 profile A/B. Reused: vk-enh/rt-enh at 1_1 m0, 3_3 m5. Invalidated: 1_1 m2 (menu open by `-Esc`). Inconclusive: 2_1 m1 (RT renders black in rt-enh as well, pre-existing; to R1). Not run: OpenGL/Vulkan (RT-only change), original textures, TFE water/fog levels beyond 10 m6.
