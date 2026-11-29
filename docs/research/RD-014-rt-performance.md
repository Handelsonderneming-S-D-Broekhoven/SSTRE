# RD-014: Ray-tracing and engine performance optimization

| Field | Value |
|---|---|
| Dossier | RD-014 |
| Author | Track DOC-R (roadmap/planning), 2026-11-28 |
| Date | 2026-11-28 |
| Status | **Draft.** Desk research and source reading only. No new measurement was made for this dossier. Numbers come from EXP-011 (E3 track, POC-28) and are labelled [EXP]. |
| Feeds | [ADR-0010](../adr/0010-performance-target-and-measurement-policy.md) (proposed; listed in the [backlog](../backlog.md#proposed-adrs-for-the-leadowner)); backlog POC-33..46; harness v2 specification in [annex A](RD-014-annex-a-benchmark-harness-v2.md); static source review in §13 |
| Related | [RD-005 rendering](./RD-005-rendering.md), [RD-008 testing/release](./RD-008-testing-release.md) §8.4, [RD-007 licensing](./RD-007-licensing.md) §5.3, [EXP-018 RT on TSE](../experiments/EXP-018-rt-tse.md), [roadmap](../roadmap.md) |

## 1. Question and scope

The owner directive of 2026-11-28 makes performance the first stage after the demonstration build (0.1.0-preview2). The target is **about 100 FPS on an NVIDIA RTX 4070, ray tracing on, high settings, upscaled texture pack loaded, 2560×1440 output**. Frame generation never counts toward it.

This dossier answers:

1. What has to be measured, with which tools, so that the four-way comparison (original Serious-Engine-RT, SSTRE RT with original assets, SSTRE RT with the upscaled pack, optimized SSTRE RT with the upscaled pack) is reproducible?
2. Where is the frame time likely to go, and which hypotheses should profiling test first?
3. What rules keep optimization honest: no silent quality loss, and a stop rule against diminishing returns?

Out of scope: PBR, hex-tiling and geometry cost (RD-011, RD-013; they reuse this protocol), and console performance.

## 2. Evidence

| ID | Source | Revision / date |
|---|---|---|
| P1 | EXP-011 draft (E3 track, local branch `sprint2/exp-011`, not yet merged) and the E3 status file: harness, validity rules, two valid baselines | 2026-11-27/28 |
| P2 | [EXP-018](../experiments/EXP-018-rt-tse.md) R4: validation-layer findings on TSE (45 errors / 6 VUIDs) and TFE (35 / 5) | 2026-11-28 |
| P3 | RTGL1 `v1.1.0` (`b1eb3d8`) and the SSTRE clean-room branch `sprint2/rtgl1-sstre` (local RTGL1 clone, contains `v1.1.0` plus the KTX2-reader commits) | as listed |
| P4 | Serious-Engine-RT `0e7f223`, `Sources/Engine/Raytracing/` | as listed |
| P5 | PresentMon README, metric definitions incl. `FrameType` ("rendered by the application or interpolated by a driver/SDK"): https://github.com/GameTechDev/PresentMon (fetched 2026-11-28, via search mirror) | 2.x |
| P6 | NVIDIA Linux driver README, "NVIDIA Smooth Motion": an implicit Vulkan layer `VK_LAYER_NV_present` that injects frames, RTX 40 series and newer: https://download.nvidia.com/XFree86/Linux-x86_64/595.58.03/README/nvpresent.html (search snippet; the Windows driver ships the feature as well, per press: https://www.tomshardware.com/pc-components/gpu-drivers/nvidias-new-driver-update-finally-brings-smooth-motion-to-rtx-40-series-gpus-works-like-amds-fluid-motion-frames-and-claims-to-double-your-fps-with-a-single-click-in-any-game) | 2025–2026 |
| P7 | RenderDoc ray-tracing support page, https://renderdoc.org/docs/behind_scenes/raytracing.html, and v1.36/v1.43 release notes (mirrors; NVIDIA RT-pipeline capture depends on driver support) | not verified against the official changelog |
| P8 | Hardware of the reference PC, confirmed by the lead with `nvidia-smi`/CIM on 2026-11-28 and recorded in EXP-011: NVIDIA GeForce RTX 4070 12 GB (driver 616.64), Intel Core i5-11600K (6 cores / 12 threads), 32 GB RAM, Windows 11 Pro 22631, display 3440×1440 at 144 Hz with 125 % scaling | 2026-11-28 |

## 3. Observed facts

### 3.1 What exists already

- [EXP] P1: the POC-28 harness (SSTRE-Engine `tools/benchmark/`, local branch `feature/poc-28-benchmarks`) plays a demo through a `+demo` option, captures PresentMon 2.6.0, `nvidia-smi` (VRAM, GPU utilization, clocks, power), per-process WDDM dedicated memory, machine and per-process CPU, foreground window and last input. It invalidates runs on focus loss, user input, foreign GPU clients or > 10 % foreign CPU load. Batches run under `gpu-lock.ps1 run -Quiet`. Analysis gives p50/p95/p99 frame time, mean FPS, CV and a regression threshold.
- [EXP] P1, **1920×1080 windowed**, demo `auto-demo0002` ("Dunes", TFE), original assets:

| Config | Valid runs | Mean FPS (CV) | p50 / p95 / p99 ms | VRAM peak MiB (GPU / process) |
|---|---|---|---|---|
| Serious-Engine-RT, RT | 4/5 | 113.0 (1.5 %) | 8.56 / 12.38 / 14.79 | 2049 / 1357 |
| Serious-Engine-RT, Vulkan raster | 5/5 | 1233.5 (2.0 %) | 0.66 / 1.49 / 2.07 | 980 / 274 |

- These are **not** 2560×1440 numbers. The new reference needs every baseline to be measured again (lead, 2026-11-28).
- [EXP] P1: the transplant (SSTRE RT on Classic-VK) and the Classic-VK raster configurations were built but not measured in the final protocol.
- [EXP] P2: with `srt_bDebugValidation=1`, TSE logs 45 errors over 6 VUIDs and TFE 35 errors over 5 VUIDs. The layer's per-message limit (10) caps four of the counts, so the real number of occurrences is higher. A TSE-only error is overlapping regions in one `vkCmdCopyBuffer` (`VUID-vkCmdCopyBuffer-pRegions-12482`). The others concern sampler `mipmapMode` in trace/dispatch, an AS build input (`pInfos-10126`), a non-acquired swapchain image and a signal semaphore in `vkQueueSubmit`.
- [EXP] E5 status: TSE `1_2_Palenque` in RT floods `RG_CANT_UPDATE_TRANSFORM` (movable brush parts whose unique ID RTGL1 does not know), then exits or hangs. Whether the defect is in SSTRE or RTGL1 is open.

### 3.2 Renderer facts that shape the hypotheses

- [SRC] P3: RTGL1 v1.1.0 is a path tracer with an A-SVGF denoiser (RD-005 §3.2). Upscalers are FSR 1.0 (spatial) and optional DLSS (temporal, `RG_RENDER_UPSCALE_TECHNIQUE_NVIDIA_DLSS` in `Include/RTGL1/RTGL1.h:1101` of `sprint2/rtgl1-sstre`). **The build has no temporal upscaler other than DLSS.** DLSS-enabled builds must not be distributed (RD-007 §5.3, Q3).
- [SRC] P3: acceleration-structure builds set `ALLOW_UPDATE` only for updateable BLAS (`Source/ASBuilder.cpp:90-105`). Static geometry is submitted once per scene (`rgStartNewScene` … `rgSubmitStaticGeometries`); movable brushes are `RG_GEOMETRY_TYPE_STATIC_MOVABLE` with per-frame transform updates (E5 status, `SceneBrushes.cpp:57-271`).
- [SRC] P4: models and particles are uploaded as dynamic geometry every frame (`Scene.cpp:272` passes model normals per upload). SKA models and terrain are not ray traced in the RT fork (RD-005 §3.3).
- [SRC] P3: texture sampling in hit shaders uses ray-cone derivatives and `textureGrad` (`Source/Shaders/RayCone.h:85-122`). The cost of sampling scales with texture size and format: uncompressed RGBA8 4096² textures cost 64 MiB each before mips.
- [SRC] RTGL1 `hl1` (`2457acc`) adds a light grid and ReSTIR/ReSTIR GI (RD-005 §3.2). Those are the upstream answers to light-sampling cost, but `hl1` is API-incompatible with v1.1.0.
- [DOC] P6: on RTX 40 GPUs the driver can inject generated frames into a Vulkan application through an implicit layer, without the application knowing. A harness that does not check for it can report frame-generated FPS by accident.
- [DOC] P5: PresentMon reports per frame whether it was application-rendered or interpolated (`FrameType`), and reports GPU-busy time, which separates GPU-bound from CPU/present-bound frames.

## 4. Assumptions and unknowns

- A1 [ASM]: path-tracing cost scales roughly with pixel count. 2560×1440 has 1.78× the pixels of 1920×1080, so the RT fork's 113 FPS at 1080p suggests **about 60–75 FPS native at 1440p** on "Dunes". Verify with POC-35. If it holds, 100 FPS native needs about 1.4–1.6× speed-up, or a temporal upscaler.
- A2 [ASM]: the upscaled pack raises VRAM and texture bandwidth (more and larger textures), not ray count. Its cost should show up as cache misses and VRAM pressure, not as AS cost. On a 12 GB card, uncompressed overrides could exceed the budget. Verify with per-config VRAM and with BCn vs RGBA8 runs.
- A3 [ASM]: at ~100 FPS (10 ms) the CPU side matters on a 6-core i5-11600K. SE1's game loop is single-threaded, and per-frame dynamic uploads (models, particles, HUD) run on that thread. Verify by GPU-busy vs frame time and per-thread CPU sampling.
- A4 [ASM]: combat scenes (many models, particles, dynamic lights) cost more than the "Dunes" demo. The current baseline under-represents them.
- U1: what "high graphical settings" means for each config. RTGL1 options (bounces, denoiser, resolution mode) and SE1 options differ between the RT fork and SSTRE. A named profile must fix them (POC-33).
- U2: whether the 100 FPS target may be met with a temporal upscaler, or must be native. The directive requires reporting them separately; it does not say which one satisfies the target. **Owner question.**
- U3: whether Nsight Graphics GPU Trace works on this RTGL1 build (likely; vendor tool) and whether RenderDoc can capture its RT pipelines on driver 616.64 (P7, unverified).

## 5. Measurement design (input to POC-33..35)

| Item | Decision |
|---|---|
| Output | 2560×1440, exclusive fullscreen or borderless at 2560×1440. A decorated 2560×1440 window does not fit the 1440-pixel-high display (P8); record the mode. |
| Render modes, reported separately | **N** native; **S** spatial upscaling (FSR 1.0); **T** temporal upscaling (DLSS local-only, or a future FSR 2+/source-built); **FG** any frame generation. N and T are separate result tables; FG is never in the target table. |
| FG guard | Before each run, record the driver frame-generation setting and the loaded implicit Vulkan layers; mark a run invalid if `VK_LAYER_NV_present` (or an equivalent) is active in N/S/T runs, or if PresentMon reports any non-application `FrameType`. |
| Metrics | Mean FPS; **1 % low** = 1000 / mean of the slowest 1 % frame times; p50/p95/p99 frame time; GPU % (`nvidia-smi utilization.gpu`, plus PresentMon GPU-busy share); CPU % (machine, game process, busiest thread); VRAM (GPU total and per-process dedicated, peak and mean). |
| Runs | 1 warm-up + 5 measured per scene × config × mode; cold shader-cache run recorded separately (RD-008 §8.4). |
| Scenes | ≥ 3 per game, including ≥ 1 combat-heavy per game (POC-34). The original RT fork has RT only for TFE, so the four-way comparison is complete for TFE; TSE has configs B–D only. |
| Quality guard | Fixed frame captures at demo checkpoints; perceptual difference (e.g. FLIP) against the reference config, numbers only in the report (images stay local). |
| Isolation | `gpu-lock.ps1 run -Quiet`, watchdog, focus/input checks (existing harness). |

## 6. Hypotheses to profile (one per directive item)

Each row becomes work only when the profile shows it matters (§8 stop rule). "Probe" is the first measurement.

| # | Area | Hypothesis | Probe |
|---|---|---|---|
| H1 | BLAS/TLAS build, caching, updates | Dynamic models are rebuilt as new BLAS every frame instead of refitted or instanced; movable brushes force updates | Nsight GPU Trace: AS-build time per frame; count of builds vs updates |
| H2 | Static vs dynamic geometry | Geometry that never moves is classified dynamic (or the reverse), so it is re-uploaded | Per-frame upload byte counter in the RT layer |
| H3 | Vulkan sync and pipeline stalls | Full-pipeline barriers or a CPU wait on the previous frame's fence serialize CPU and GPU | GPU idle gaps in Nsight Systems; fence wait time |
| H4 | CPU-side rendering overhead | Scene traversal and RT upload on the game thread take a large share of 10 ms on the i5-11600K | CPU-busy vs GPU-busy from PresentMon; sampling profiler on the game thread |
| H5 | Shader execution and traversal | Divergent any-hit shaders (alpha-tested foliage, layered materials) dominate traversal | Nsight shader profiler per ray-gen pass |
| H6 | Redundant uploads | Textures or geometry are re-uploaded after scene changes or each frame | Upload counters; RTGL1 staging-buffer traffic |
| H7 | Texture caching, compression, VRAM | Upscaled overrides are uncompressed or not BCn, raising VRAM and bandwidth | VRAM per config; pack format census (aggregate counts only) |
| H8 | Denoising | A-SVGF passes cost a fixed several ms at 1440p | Per-pass GPU time |
| H9 | Light sampling and needless rays | All lights are sampled per pixel; shadow rays for lights that cannot contribute | Ray counts per pass; light count per frame |
| H10 | DLSS/FSR | FSR 1.0 is spatial; a temporal upscaler at "Quality" would cut ray work by ~2.25× pixels | N vs S vs T runs |
| H11 | Multithreading | Upload preparation could run off the game thread | Thread timeline |
| H12 | Frame pacing | p99 spikes come from shader compilation, AS rebuilds after load, or present-mode interaction | p99/1 % low vs mean; spike correlation with events |

## 7. Tools

| Tool | Use | Licence / note |
|---|---|---|
| PresentMon 2.6.0 (pinned, in use) | frame times, frame type, GPU busy | MIT (EXP-011) |
| `nvidia-smi`, WDDM counters | VRAM, utilization | NVIDIA driver tool / Windows |
| Nsight Systems / Nsight Graphics | CPU-GPU timeline, GPU Trace, RT shader profiling, AS inspection | proprietary, free; local only, never a CI dependency (RD-008 §8.4) |
| RenderDoc | frame inspection; RT pipeline capture on NVIDIA only with driver support (P7) | MIT; verify on 616.64 |
| Vulkan validation layers (SDK 1.4.363.0) | correctness, with the duplicate-message limit disabled for counting | Khronos, Apache-2.0 (tool use only) |
| Engine counters (to add) | upload bytes, BLAS builds/updates, ray counts, `VK_EXT_memory_budget` | SSTRE patches |

## 8. Rules

1. **No silent quality reductions.** Any change that alters the image beyond the quality-guard threshold (§5) must be an explicit setting, off by default unless the owner approves, and listed in a settings registry with its measured cost and benefit.
2. **Profile first.** No optimization work package starts without a profile that attributes its share of the frame time.
3. **Stop rule.** Stop optimizing and escalate to the owner when either (a) two consecutive optimization work packages each gain less than the larger of 3 % mean FPS or the measured regression threshold on the scene set, or (b) the Phase-1 effort budget is spent (proposed 25 pd, owner to confirm), and the target is not met. The escalation memo names the architectural limits found, the remaining gap per scene and mode, and realistic alternatives (temporal upscaling as the default for the target, an RTGL1 revision change, reduced-cost RT presets as explicit settings, a lower reference resolution).
4. **Frame generation** is reported, never counted.

## 9. Risks

| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| 100 FPS native at 1440p not reachable on RTGL1 v1.1.0 | medium [ASM] | high | stop rule; temporal-upscaler path; RTGL1 revision study (POC-42) |
| DLSS is the only temporal upscaler and cannot be distributed | high | medium | source-built FSR 2+ (MIT) evaluation; report T results per upscaler |
| Driver frame generation contaminates numbers | low | high | FG guard (§5) |
| Benchmark noise from other tracks | medium | medium | quiet mode, contention checks (existing) |
| Optimizations change the image | medium | high | quality guard, settings registry |
| Demo playback is not deterministic for combat | medium | medium | POC-14 replay checks; end-state comparison |

## 10. Recommendation

Reuse the POC-28 harness; extend it for 1440p, render-mode tagging, 1 % lows, the FG guard and per-thread CPU. Re-measure all baselines at 1440p before any optimization. Profile two scenes per game with Nsight, rank H1–H12 by measured share, and run optimization packages only in that order, each with a before/after benchmark and quality check. Treat the Vulkan validation clean-up and the RTGL1 defects as Phase 1 work: they can hide synchronization costs and invalidate measurements.

### 10.1 Scope added by owner [issue #34](https://github.com/Handelsonderneming-S-D-Broekhoven/SSTRE/issues/34)

Within M1, no duplicate packages: temporal AA/upscaling is POC-41 (characterization) plus POC-99 (motion vectors, jitter, history rejection, reactive masks, HUD exclusion, denoiser interaction); the persistent pipeline/shader cache, prewarming and invalidation are POC-100, with frame pacing in POC-40; the accessible benchmark mode with cold/warm cache figures is POC-101 on top of POC-33; hardware detection and recommended settings are POC-102, after the M1 evidence and always with manual override. The 100 FPS target stays unchanged, native, spatial and temporal modes are reported separately, frame generation never counts, and there is no silent quality reduction.

## 11. Decision dependencies

- Owner: whether temporal upscaling may satisfy the target (U2); the meaning of "high settings" (U1); the Phase-1 budget for the stop rule.
- Proposed ADR on performance target and measurement policy.
- RD-007 Q3 for any DLSS distribution (local measurement only meanwhile).

## 12. Next steps

POC-33 (harness v2) → POC-34 (scene set) → POC-35 (four-way baseline) → POC-36 (profiling) → POC-37..42 by measured priority, with POC-43..45 (validation, RTGL1 defects, quality guard) in parallel → POC-46 (optimized run D and final report). See the [backlog](../backlog.md#stage-m1--ray-tracing-and-engine-performance-directive-phase-1).

## 13. Addendum 2026-11-29: static source review of the RT path (M1PREP)

Track M1PREP did this review read-only while a quiet-mode benchmark held the machine. Nothing was built or run. Revisions: SSTRE-Engine `m01/integration` @ `68e9385d` (Preview3 integration; paths below are under `SamTSE/Sources/Engine/`, and the TFE copy has the same structure) and RTGL1 `m01/int-rtgl1` @ `ae157d8` (paths under `Source/`). Every finding is [SRC] and is a **hypothesis for M1 profiling** (POC-36), not a measured cost. The measured context is in the Context section of [ADR-0010](../adr/0010-performance-target-and-measurement-policy.md): the TSE 3_1 demo is nearly resolution-independent at 61–69 % GPU utilization, and TSE 1_3 runs at ~25 FPS whatever the legacy-light setting.

### 13.1 Per-frame call path

- [SRC] In RT mode, `RenderView` hands the world to the RT layer and returns, so the raster traversal does not run as well (`Rendering/Render.cpp:987`, `:1115-1118`). `SSRTMain::ProcessWorld` → `Scene::Update` runs every frame (`Raytracing/SSRT.cpp:512-535`, `Raytracing/Scene.cpp:80-108`). It clears the light vectors and calls `ProcessDynamicGeometry`.
- [SRC] `ProcessDynamicGeometry` walks the **whole world entity container every frame** to find background entities and directional lights (`Raytracing/Scene.cpp:567-602`, loop at `:574`). It then runs the viewer-sector traversal and the light conversion (`:604-605`), and the translucent-brush raster upload (`:607`). The cost is O(entities in the world) and does not depend on the view.

### 13.2 Visibility: RTModelCulling

- [SRC] The traversal is a breadth-first flood fill over sector portals, starting from the viewer's sectors (`Raytracing/RTModelCulling.cpp:440-580`). It stops only at a sector depth limit (`:243`), default 8 (`Raytracing/CustomInfo.cpp:126`, quality levels at `:536-551`). There is **no view-frustum or portal-clip test**. The sphere test on related sectors is commented out (`:503`), so sectors and entities behind the camera are processed as well. The raster renderer, by contrast, clips portals against the view.
- [SRC] To find the portals, the traversal visits every polygon of every reached sector each frame (`:562-577`, a `BPOF_PORTAL` test per polygon). Large open sectors with thousands of polygons pay this every frame, although the portal list never changes.
- [SRC] For each reached sector, the traversal visits every entity in it (`:158-191`). Every light-source entity is accepted without a size test (`:95-99`); other models must pass an angular-size test (`:87-132`). That test **multiplies the angular size by render area / (1920×1080)** (`:119-121`), so at 1440p more small models are accepted than at 1080p: a CPU cost that grows with resolution. The render size used here is the window size. It is scaled only in the custom resolution mode (`Raytracing/SSRT.cpp:505-509`), so with an upscaler preset it stays at the output size.
- [SRC] The bookkeeping uses an `std::unordered_map` of sector depths that is rebuilt and cleared every frame (`:50`, `:452`, `:509`, `:595`).

### 13.3 Dynamic geometry: models, particles, translucent brushes

- [SRC] Every accepted model is re-animated on the CPU each frame (`UnpackFrame` with normals, `Raytracing/RTModels.cpp:1052-1059`). It is then uploaded as `RG_GEOMETRY_TYPE_DYNAMIC` with full vertex, normal, UV and index arrays (`Raytracing/Scene.cpp:270-304`). Rasterized model parts, particles and translucent brush layers each get a separate `rgUploadRasterizedGeometry` call per part and per layer (`Raytracing/Scene.cpp:331`, `:371`; `Raytracing/SceneBrushes.cpp:572-588`).
- [SRC] Blended effect models also run the SE light lookup `RT_FindModelLights` every frame (`Raytracing/RTModels.cpp:1324-1328`; on by default, `Raytracing/SSRTGlobals.h:52`).
- [SRC] Dynamic textures are uploaded again through `rgUpdateDynamicMaterial` whenever they change (`Raytracing/TextureUploader.cpp:160-171`).

### 13.4 Acceleration structures (RTGL1)

- [SRC] The dynamic vertex collector is reset every frame (`ASManager.cpp:642-655`). Every dynamic BLAS is set up with `update = false`, i.e. it is **rebuilt from scratch every frame** (`:474`, `:657-691`), with the fast-build flag (`:1088-1096`). The previous frame's dynamic vertices and indices are copied every frame for motion vectors (`:1034-1066`).
- [SRC] When any movable brush transform changes (`Scene.cpp:183-189`), **all** static-movable BLAS are refitted (`ASManager.cpp:717-745`). The engine triggers this only on a real placement change (`Raytracing/SceneBrushes.cpp:422-449`). The vertex preprocessing pass then covers dynamic plus movable geometry (`Scene.cpp:73-75`). The TLAS is rebuilt every frame (`Scene.cpp:104-120`, `ASManager.cpp:974-1031`).
- [SRC] Static brush geometry is submitted once per level (`Raytracing/Scene.cpp:532-563`). The engine groups polygons per brush entity to stay under RTGL1's total geometry cap (`Raytracing/RTBrushes.cpp:753-760`).

### 13.5 Lights

- [SRC] Lights are converted every frame for the light entities the traversal reaches (`Raytracing/RTModels.cpp:1411`, `Raytracing/RTLights.cpp:1145-1217`). Matching fire-texture models to ignored legacy lights scans **all ignored lights for each potential light** (`Raytracing/RTLights.cpp:971-983`), O(potential × ignored) per frame. Each dynamic light with the offset fix does a nearest-polygon query and a world ray cast (`:895-897`, `:165-204`). When the cap is exceeded, and only then, the priority selection runs `nth_element` plus a sort (`:1088-1099`).
- [SRC] The cap is 1024 on both sides (`Raytracing/SSRTGlobals.h:89`; RTGL1 `LightManager.cpp:36`). Each light costs one upload call plus a hash-map update for previous-frame matching (`LightManager.cpp:220-255`).
- [SRC] The engine never sets `sectorID` on lights or geometry: there is no occurrence in `Raytracing/`. RTGL1 therefore puts every light into one sector's list (`LightManager.cpp:235-254`, `LightLists.cpp:93-123`).
- [SRC] For each sample, the shader looks at a stratified subset of **at most 8** lights from that list (`Shaders/RaygenCommon.h:348`, `:517-561`) and traces one shadow ray for the chosen light. **The GPU cost per pixel does not grow with the light count.** More lights mean more noise per sample, not more rays. This agrees with the LIGHT measurements (1_3 unchanged by legacy lights 0/3; on the 1_2 demo, a cap of 256 vs 1024 is within ~3 %). Sector light lists are therefore more a quality lever than a performance lever.

### 13.6 Submission and synchronization

- [SRC] RTGL1 runs two frames in flight (`ASManager.cpp:646`). Each frame has staging copies for lights, geometry info, dynamic vertices and light lists (`Scene.cpp:78-98`, `LightLists.cpp:125-140`). `vkDeviceWaitIdle` appears only on resize, shader reload and static submission (`ASManager.cpp:586`, `ShaderManager.cpp:104-111`, `Swapchain.cpp:374`), so no per-frame idle wait was found. A timeline is needed to see whether, and for how long, the CPU waits on the frame fence each frame (POC-40).

### 13.7 Hypotheses for M1 profiling

| ID | Hypothesis | Source evidence | Confirmed if (POC-36) | Possible image-neutral remedy |
|---|---|---|---|---|
| M1-H1 | Large TSE scenes are main-thread-bound in the RT scene traversal: the whole-entity walk, the frustum-less flood fill to depth 8 and the per-frame polygon scans for portals | §13.1, §13.2 | the RT traversal plus model preparation takes ≥ 30 % of the CPU frame on TSE 1_3, 2_1 or 3_1; GPU idle gaps appear in every frame | cache per-sector portal lists at level load; a conservative view-cone test with a margin for reflections and shadows (off-screen geometry still casts shadows and reflections, so the image must stay within the guard); walk only the movable and background entity lists |
| M1-H2 | Per-model CPU animation and dynamic upload, inflated by accepting more models at higher resolution, dominate the rest of the CPU frame | §13.2 (`:119-121`), §13.3 | CPU time scales with the accepted-model count; 1440p accepts measurably more models than 1080p | normalize the angular test to a fixed reference instead of the render area (needs a guard check); cache unpacked frames for models whose animation frame did not change; multithread the model preparation (H11) |
| M1-H3 | Rebuilding the dynamic BLAS every frame and refitting all movable BLAS cost several ms of GPU time in combat and in levels with many movable brushes | §13.4 | AS-build time per frame ≥ 5 % of the GPU frame time (the backlog's POC-37 threshold) | per-model BLAS with refit for animated models; refit only the movable BLAS that changed; instance static props |
| M1-H4 | The light path costs little CPU time and its GPU cost is bounded; the O(potential × ignored) matching shows up only in levels with many fire models | §13.5 | `RT_AddPotentialLightSources` takes < 0.5 ms per frame on 1_3 → no package; otherwise a spatial grid for the matching | a spatial hash for ignored lights; sector IDs for light lists (quality) |
| M1-H5 | Per-call submission overhead (one RTGL1 call per model part, particle batch, translucent layer and light) and frame-fence waits add CPU time and p99 spikes | §13.3, §13.6 | CPU time inside the `rg*` upload calls ≥ 1 ms per frame, or fence waits visible on the timeline | batch the rasterized uploads; a persistent pipeline cache (POC-100) |
| M1-H6 | Per-pixel ray-gen and denoiser passes dominate the GPU-bound scenes; temporal FSR at Quality removes ~55 % of that work | ADR-0010 context (fit), §3.2 | per-pass GPU time scales with render pixels; S-Q runs match the fit | temporal FSR (POC-41/99) |

These hypotheses refine H1–H12 in §6: M1-H1/H2 → H4/H11, M1-H3 → H1/H2, M1-H4 → H9, M1-H5 → H3/H12, M1-H6 → H8/H10.
