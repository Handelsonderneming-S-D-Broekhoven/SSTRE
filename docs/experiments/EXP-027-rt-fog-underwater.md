# EXP-027: RT underwater medium and SE1 fog (RDF-010, RDF-006)

Status: engine fix implemented and built; visual validation pending (see Coverage). Track FOG, M0.1.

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
