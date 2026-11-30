# EXP-033: RT brightness pumping (RDF-025, M0.1 LIGHT5, POC-131)

Status: research result 2026-11-30 (static camera only; motion cases open, see Limits).

## Question
In 0.1.0-preview4, RT brightness flickers or pumps "everywhere", also indoors (RDF-025). Which part of the
RT pipeline makes the image brightness change over time when the scene is static, and is there a universal,
minimal fix?

## Static analysis [SRC]
RTGL1 `ae157d8` (SSTRE fork), engine `m01/preview4` 78e93eb2.
- Metering: `CmLuminanceHistogram.comp` bins log2 luminance of the denoised pre-exposure HDR image
  (`framebufPreFinal` after the last SVGF a-trous pass, before composition), 256 bins over
  [minLogLuminance, maxLogLuminance], pixels below 0.005 excluded. No centre weighting, no percentile trim.
  Emission and the raster HUD are added later and are not metered; there is no feedback of the exposed image.
- `CmLuminanceAvg.comp`: mean of the bin indices -> target luminance; adaptation
  `avg += (target - avg) * (1 - exp(-dt * 1.1))` (time constant ~0.9 s, symmetric up/down); exposure =
  1 / avg (`ShaderCommonGLSLFunc.h:161-164`). `dt` comes from the engine's lerped game tick
  (`SSRT.cpp:757`, `VulkanDevice.cpp:428`).
- Engine mode 2 (default since Preview3, EXP-020c): min/max log luminance = -1 -+ 1, so the exposure is
  limited to x1..x4 (`SSRT.cpp:687-696`).
- **Defect:** both shaders synchronize their shared-memory bins with `groupMemoryBarrier()` only
  (`CmLuminanceHistogram.comp:67,80`, `CmLuminanceAvg.comp:46,59`). That orders memory but does not make the
  invocations of a work group wait for each other (the shipped SPIR-V contains no `OpControlBarrier`). So
  bins can be added to before they are zeroed or flushed before every invocation has added its pixel, and
  the parallel reduction can read partial sums that are not written yet. The per-frame target is then
  nondeterministic.
- Other candidates: animated legacy lights (`GetLightColor` includes the light animation, converted by
  `srt_iLegacyLights=3`), muzzle flash and projectile lights, denoiser temporal instability. These change the
  real scene radiance; the adaptation then follows them with ~1 s lag.

## Method [EXP]
- Runtime: 0.1.0-preview4 RT (engine `m01/preview4` 78e93eb2), 1600x900 windowed, bloom off, VSync off,
  RTX 4070. Exposure variants swap only the two luminance shaders: `p4` = shipped SPIR-V, `fix` = RTGL1
  `m01/light5-rtgl1` 68257b5, `p4i`/`fixi` = the same with instant adaptation (time constant ~1 ms), which shows
  the raw per-frame metering target.
- A local-only debug build of `CmComposition.comp` writes the adapted average luminance and four reference
  patches into a screen column, read back with the image. The references go through the same exposure and tone
  curve, so decoding is independent of the curve. Resolution is about 0.03 EV (one 8-bit step).
- 25 s capture at ~10 Hz per run (~265 frames): exposure from the probe; log2 mean luminance of the whole frame
  (HUD and probe column masked) and of a weapon-free upper-left region.
- Scenes: TFE 03 Tomb of Ramses interior, TFE 06 Oasis exterior, TSE 2_1 Ziggurrat interior (torches).
  Cases: preview4/fix x normal/instant adaptation, fixed exposure (mode 1), legacy lights off, weapon hidden
  (`hud_bShowWeapon=0`).
- Persisted cvars are restored from the pristine build before each run. A run is valid only if the persisted
  exposure mode after the run matches the case and a mode-2 run does not read the mode-1 value (EV 1.00).
  An earlier batch failed this check and was discarded.

## Results [EXP]
| Scene | Exposure mode 2 | Exposure sd / p2p (all variants) | Whole-frame luma p2p | Weapon hidden | Mode 1 luma p2p |
|---|---|---|---|---|---|
| TFE 03 interior | at +2 EV clamp | 0.000 / 0.000 EV | 0.17 EV | (upper-left 0.006 EV) | 0.17 EV |
| TFE 06 exterior | EV 1.89 (not clamped) | 0.000 / 0.000 EV | 0.004 EV | EV 1.89, 0.012 EV | 0.004 EV |
| TSE 2_1 interior | at +2 EV clamp | 0.000 / 0.000 EV | 0.29 EV | 0.004 EV | 0.29 EV |

- With the camera still, the exposure does not move at all, within probe resolution, in any scene or shader
  variant. That includes instant adaptation, which shows the raw per-frame metering target.
  The shared-memory race is real (undefined behaviour per the Vulkan/GLSL memory model) but has no measurable
  effect on this GPU at these scenes.
- The whole-frame brightness variation in the interiors comes from the first-person weapon idle animation.
  It is identical with fixed exposure and disappears when the weapon is hidden. Hiding the weapon also leaves the
  exposure of the unclamped exterior unchanged, so the viewmodel does not drive the metering measurably.
- In mode 2 the metering range is only 2 EV wide ([-2, 0] log2), and most pixels fall into the end bins. The
  target is therefore coarse and insensitive. In both interiors the exposure sits at the +2 EV limit, so it
  cannot pump there at all.
- Legacy lights off (`srt_iLegacyLights=0`): the interiors become nearly black (not a default configuration).

## Fix
- RTGL1 `m01/light5-rtgl1` 68257b5: `memoryBarrierShared()` + `barrier()` at the four synchronization points of
  `CmLuminanceHistogram.comp` and `CmLuminanceAvg.comp`. It is a correctness fix with defined behaviour on every
  GPU and no visible change on the test GPU. It is not shown to fix RDF-025.
- FPS A/B [EXP] (TFE 04 checkpoint room, RT 1080p, same cell as EXP-029, 5 runs each, PresentMon): preview4\n  shaders 56.9 FPS (CV 1.9 %, p99 19.15 ms), fix 57.4 FPS (CV 1.8 %, p99 18.90 ms): neutral, within run-to-run\n  noise (EXP-029 reference 57.7 FPS).
- Not recommended (no evidence): viewmodel exclusion from metering (would need a new per-pixel first-person mask),
  new adaptation cvars.

## Limits / open
- Turning, walking and firing were not measured. Control cvars set from `cmd_cmdOnTick` never reach the player:
  `CGame::GameHandleTimer` copies each local player's saved control state over `pctlCurrent` before
  `CreateAction` and copies it back afterwards, so script writes made during the game tick are overwritten.
  Testing motion needs real key input or a test hook.
  If RDF-025 shows only in motion, the expected cause is ordinary metering adaptation (~0.9 s time constant)
  to content and light changes (muzzle flash, projectile lights), within the 2 EV limit of mode 2.
- One GPU vendor (NVIDIA). The race could behave differently on GPUs with other subgroup sizes or scheduling.
## Coordination
SKY (RDF-023/024, branch `m01/sky`) records no exposure-code change (SKY status "EXPOSURE TOUCHPOINTS",
2026-11-30).
