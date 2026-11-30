# ADR-0010: M1 performance target, measurement policy and investigation order

- **Status:** Accepted (owner answers P1-P5 2026-11-29; M1 kickoff directive 2026-11-30, [#58](https://github.com/Handelsonderneming-S-D-Broekhoven/SSTRE/issues/58)). Parameters P1-P5 below are **owner-approved** ([owner decision 2026-11-29 16:36 CET](https://github.com/Handelsonderneming-S-D-Broekhoven/SSTRE/pull/65#issuecomment-7258230448)). The reference baseline is the accepted, immutable **0.1.0-preview4.1** build (owner acceptance 2026-11-30)
- **Date:** 2026-11-29
- **Deciders:** project owner (target, "High" profile, stop-rule escalation), lead (measurement protocol, investigation order)
- **Evidence:** owner directive of 2026-11-28 (post-demonstration priorities) and its owner answers 1–4 of 2026-11-28; [roadmap](../roadmap.md) row M1; [backlog](../backlog.md#stage-m1--ray-tracing-and-engine-performance-directive-phase-1) POC-33..46 and POC-99..102; [RD-014](../research/RD-014-rt-performance.md), including the static source review in §13; [RD-014 annex A, harness v2 specification](../research/RD-014-annex-a-benchmark-harness-v2.md); [RD-008](../research/RD-008-testing-release.md) §8.4; [testing policy](../policies/testing-policy.md)

## Context

The owner directive of 2026-11-28 makes performance the first stage after the demonstration build. The roadmap now places M0.1 and Preview3 before it, and M1 started on 2026-11-30 after the owner accepted Preview4.1. **The reference baseline for all M1 comparisons is the accepted Preview4.1 build (immutable); preview2 and preview3 numbers are history, not the baseline.** The target is **about 100 FPS on an RTX 4070, ray tracing on, "High" settings, upscaled texture pack, 2560×1440 output, without frame generation**.

The owner's answers of 2026-11-28 settle the questions RD-014 left open (U1, U2, budget):

1. The ~100 FPS target applies to **temporal upscaling at the Quality preset on a path we can redistribute, i.e. FSR**. Native 1440p is always measured and reported, as a stretch goal. Frame generation never counts. DLSS does not count, because we cannot ship it.
2. "High graphical settings" means a **named "High" profile**: RT reflections, shadows and GI on, default denoiser, full-size textures. It is documented, fixed in the benchmarks, and approved by the owner before measurement starts.
3. The M1 budget is **25 person-days**. After that there is an evaluation point with the measurements: continue, or move on to the next stage.
4. The lead may file technical issues and PRs on upstream RTGL1 freely, within GATE-05 and the licensing rules.

Facts that shape the policy:

- [SRC] The SSTRE RTGL1 fork offers only FSR 1.0 (spatial: `Source/Shaders/FSR/ffx_fsr1.h`, `Source/Shaders/CmFsrEasu.comp`) and DLSS (`RG_RENDER_UPSCALE_TECHNIQUE_NVIDIA_DLSS`, `Include/RTGL1/RTGL1.h:1101`), RTGL1 `m01/int-rtgl1` @ `ae157d8`. **The mode the target is defined in (temporal FSR, Quality) does not exist yet.** It is built in POC-41/POC-99.
- [SRC] The Quality preset renders at 0.67 × the output size per axis (`Source/RenderResolutionHelper.h:129`), so 0.449 × the pixels of native.
- [EXP] E3's POC-91 runs on 2026-11-29 ([EXP-029](../experiments/EXP-029-preview3-perf-regression.md), complete: Preview2 and Preview3 integration builds, native, windowed client 2560x1440 and 1920x1080, engine demo-profile FPS, 3-5 valid runs per cell). Preview3 numbers, with Preview2 where it differs. They are history: the baseline for M1 is re-measured on Preview4.1 (POC-35). Preview4.1 itself was spot-checked at TFE demo 1, RT 1440p: 56.5 and 58.1 FPS against 58.3 for the reference.

| Scene (shipped demo) | Build | 1920x1080 FPS | 1440p FPS | GPU util. at 1440p | Reading |
|---|---|---|---|---|---|
| TFE demo 1 | Preview3 | 98.0 | 56.7 | 97 % | scales with pixel count: GPU-bound (Preview2: 104.3 / 62.6) |
| TFE demo 2 | Preview3 | 116.5 | 68.2 | 98 % | GPU-bound |
| TSE demo 1 (level 1_2_Palenque) | Preview3 | 71.0 | 40.7 | 99 % | GPU-bound (Preview2: 69.0 / 38.8) |
| TSE demo 3 (level 3_1_GothicCastle) | Preview3 | 29.7 | 29.7 | 73 % | **not resolution-dependent: CPU- or submission-bound** |

- [EXP] EXP-029 regression finding: Preview3 is 6 to 27 % slower than Preview2 in light-heavy cells (worst case TSE Persepolis checkpoint, -27 %; TFE Oasis checkpoint -12 %; TFE demo 1 RT -6 to -9 %), and the regressions are **caused by `srt_iLegacyLights`** (the M0.1 legacy-light reconstruction). Setting `srt_iLegacyLights=0` (L0) restores the Preview2 FPS in every regression cell (TSE cp-room 34.7 -> 47.8 vs 47.8 at Preview2; TFE cp-out 47.1 -> 56.0 vs 53.3). Legacy lights stay on in "High-v1" (P3, no silent quality reduction); their cost is a known M1 target, not a reason to turn them off.
- [EXP] LIGHT track, 2026-11-28 (1600×900): TSE 1_3_Teotihuacan static checkpoint ~25 FPS with `srt_iLegacyLights` 0 and 3 alike, and no FPS change from the light-cap priority. This is scene cost, not light cost. TSE 2_1_Ziggurrat measured 15.8 FPS earlier (lead handoff; resolution not recorded). All three large TSE scenes are 3–6× short of the target. Their low resolution sensitivity means an upscaler cannot close the gap.
- [ASM] A two-point fit (frame time = a + b × pixel share) to the GPU-bound rows predicts (with the final EXP-029 numbers), for FSR Quality before the upscaler's own cost: TFE demo 1 ≈ 8.3 ms (~120 FPS), TFE demo 2 ≈ 7.1 ms (~140 FPS), TSE demo 1 ≈ 11.9 ms (~84 FPS). For TSE demo 3 it predicts ≈ 33.7 ms (~30 FPS). To verify: POC-35 with FSR 1.0 Quality (same ray workload as temporal Quality) and later with temporal FSR.

## Decision

M1 follows one measurement policy and one investigation order. Comparisons are made against the accepted Preview4.1 build, which is kept immutable.

### 0. Owner-approved parameters ([owner decision 2026-11-29 16:36 CET](https://github.com/Handelsonderneming-S-D-Broekhoven/SSTRE/pull/65#issuecomment-7258230448))

| ID | Decision |
|---|---|
| P1 | **Aggregate:** the target is met when the geometric mean is ≥ 100 FPS across the agreed scene set, plus a per-scene 1 % low floor of 60 FPS. Individual results and misses are reported transparently. |
| P2 | **Exceptions:** a documented exception for large CPU-bound TSE scenes is allowed only after meaningful investigation and evidence. The investigation looks for generic solutions to the architectural bottlenecks, not scene-specific hacks. Remaining limitations are escalated explicitly. The floor is never silently waived and full attainment is never claimed when it is not reached. |
| P3 | **Profile:** the "High-v1" draft (§3) is approved as the fixed quality baseline, including the existing culling and lighting defaults. No silent quality reductions. |
| P4 | **Upscaler:** the temporal upscaler is **FSR 3.1** (upscaler only). It must be integrated into RTGL1, which has only FSR 1.0 and DLSS today: an **M1 work item** (POC-41/POC-99). Frame generation never counts. |
| P5 | **Pack:** configs C and D use the most complete stable upscaled pack per campaign, with versions and manifests pinned for M1. An optional extra upscale pass on the remaining eligible textures is authorized only if it can complete within one hour (after E3, respecting the no-AI rule for effect/mixed atlases and the QA gates, no paid compute); otherwise the existing stable pack is used. The pack is never changed mid-comparison. Coverage is documented, and the baseline is rebuilt if the pack changes. |

### 1. Target definition

| Item | Definition |
|---|---|
| Hardware | the reference PC (RTX 4070 12 GB, i5-11600K, 32 GB, Windows 11; RD-014 P8). Driver and OS build are recorded per run |
| Output | exactly 2560×1440, borderless or exclusive fullscreen. A run whose client area is not 2560×1440 is invalid (the E3 window runs above had 2560×1415) |
| Profile | the owner-approved **"High"** profile (§3). Changing it means a new profile version and new baselines |
| Assets | config C/D: the upscaled pack, identified by its local manifest hash (the hash stays local, GATE-05) |
| **Target mode** | **T-FSR-Q**: temporal FSR 3.1 upscaler (source-built, MIT, POC-41/99, P4), Quality preset |
| Always reported | **N** native 1440p (stretch goal); **S-Q** FSR 1.0 at Quality (interim proxy for the ray workload of T-FSR-Q, never counts toward the target); **T-DLSS** local measurement only, never counts and never distributed; **FG** reported separately, never counts |
| Verdict metric | per scene, the median over ≥ 5 valid runs of the run mean FPS. Aggregate (owner-approved, P1): **"target met" when the geometric mean over the scene set is ≥ 100 FPS in T-FSR-Q and no scene's 1 % low is below 60 FPS**. Per-scene results and every miss are reported alongside the aggregate |
| Scene set | POC-34: ≥ 3 TFE and ≥ 3 TSE scenes, ≥ 1 combat-heavy each, plus TSE 1_3_Teotihuacan and 2_1_Ziggurrat as named large-scene cases |

### 2. Measurement protocol

The implementation is harness v2 ([RD-014 annex A](../research/RD-014-annex-a-benchmark-harness-v2.md)), which extends the POC-28 harness instead of replacing it.

1. **Isolation:** every benchmark batch runs under `gpu-lock.ps1 run -Quiet`, with the game watchdog, no desktop interaction (input invalidates a run), contention checks (foreign GPU ≥ 5 %, foreign CPU > 10 % invalidate) and a network-off runtime.
2. **Runs:** 1 warm-up plus ≥ 5 measured runs per scene × config × mode, with a cold shader-cache run recorded separately. A cell is valid when CV of mean FPS is ≤ 3 %. The regression threshold per cell is `max(1 %, 3 × CV, 3 × 1.4826 · MAD / median)` (RD-008 §8.4).
3. **Metrics per run:** mean FPS, 1 % low (one definition, see annex A gap G4), p50/p95/p99/p99.9 frame time, GPU utilization and GPU-busy share, CPU % (machine, process, busiest thread), VRAM peak and mean (whole GPU and per process), render resolution and upscaler mode, and frame type (FG guard).
4. **Scene modes:** *demo* (shipped and locally recorded demos, real-time playback) and *checkpoint* (level plus spawn marker, fixed measurement window). The checkpoint mode has a *live* variant (simulation runs) and a *frozen* variant (world frozen after warm-up, as in the R1 comparison harness) for per-pass attribution and quality captures.
5. **Four-way comparison:** A (Serious-Engine-RT, original assets, TFE only), B (SSTRE RT, original assets), C (SSTRE RT, upscaled pack), D (optimized SSTRE RT, upscaled pack), each in N, S-Q and, once available, T-FSR-Q.
6. **Ledger and reuse:** every cell is recorded in the shared ledger. A result is reused only when revision, config, assets and code path still apply (testing policy §3). Research-stage questions use the cheapest run; repeated quiet-mode runs only for baselines and real performance experiments.
7. **Attribution before optimization:** POC-36 attributes ≥ 90 % of the frame time per scene to named CPU phases or GPU passes and gives a CPU- vs GPU-bound verdict before any optimization package starts.

### 3. "High" profile (draft `High-v1`, approved by the owner as the fixed baseline, P3)

RT on; reflections/refractions, shadows (sphere-light shadow bounces 2, directional 8, spotlight 2: current `srt_iMaxBounceShadows*` defaults) and indirect illumination on; default A-SVGF denoiser settings; full-size textures (no texture size cap or mip bias); current culling defaults (`srt_iCullingMaxSectorDepth` 8, quality level 0, `srt_fCullingMinAngularSize` 1.5); current M0.1 lighting defaults (`srt_iLegacyLights` 3, exposure mode default); vsync off, no frame cap, HUD as in normal play. The profile is a versioned file (for example `High-v1`) that the harness applies and hashes into `run.json`. Any cvar a later optimization changes in a way that alters the image becomes a separate, named setting and does not change `High-v1`.

### 4. Quality guard (POC-45)

- No silent quality reduction. A change whose image difference exceeds the guard threshold ships only as an explicit, documented setting with measured cost and benefit, listed in the settings registry. Defaults change only with owner approval.
- Guard: deterministic captures at frozen checkpoints and demo freeze points, same exposure (fixed-exposure mode), perceptual metric (FLIP or equivalent). The threshold is set from the noise floor of the same build run twice, because a path tracer with temporal accumulation is not bit-deterministic. For T modes, a temporal-stability metric (static-camera frame-to-frame difference) is added (POC-99).
- Images stay local (GATE-05). Public reports carry numbers only.

### 5. Stop rule and escalation

Stop M1 optimization and escalate when, with the target still missed: (a) two consecutive optimization packages each gain less than max(3 % mean FPS, the measured regression threshold) on the scene set; or (b) the owner's **25 person-day** budget is spent. The lead then writes the POC-46 memo: four-way table, verdict per mode, remaining gap per scene and mode, architectural limits found (with evidence), and realistic alternatives with cost and image impact. The lead opens a `decision-required` issue, and the owner decides: continue (with a new budget) or move on to the next stage. An architectural limit found earlier (for example a single-threaded game loop that bounds a scene regardless of rendering) triggers the memo for that scene early, without waiting for (a) or (b).

### 6. Investigation order (ranked by expected value)

Expected value = probability that the hypothesis holds × frame-time share it could recover × share of the scene set it affects ÷ effort. Each row still needs POC-36 profiling before an optimization package starts (backlog rule 2). Source evidence is in [RD-014 §13](../research/RD-014-rt-performance.md#13-addendum-2026-11-29-static-source-review-of-the-rt-path-m1prep).

| Rank | Candidate | Evidence so far | Why this rank | First probe | Package |
|---|---|---|---|---|---|
| 1 | **Large-TSE-scene CPU cost** (TSE 1_3 ~25 FPS at ~1000 lights, 2_1 ~15.8 FPS, 3_1 demo ~28 FPS): main-thread scene traversal and per-frame dynamic geometry preparation | [EXP] 3_1 demo almost resolution-independent, GPU 43–73 %, process CPU ≈ 0.8 of one logical core; 1_3 independent of legacy lights. [SRC] whole entity list walked every frame; portal flood fill without a view test, to sector depth 8; every polygon of every reached sector scanned for portals; CPU vertex unpack of every accepted model (RD-014 §13, M1-H1/H2) | The largest gaps (3–6×); upscaling cannot help, so without this the TSE scenes cannot reach the target; several cheap, image-neutral fixes are plausible (caching portal lists, view-dependent culling with a conservative margin) | per-thread CPU sampling and engine scope timers around `ProcessWorld`, game logic and `rgDrawFrame`; model and sector counts per frame | POC-36 → POC-40 (+ POC-37) |
| 2 | **Temporal FSR (Quality) path**: the target mode itself | [SRC] only FSR 1.0 and DLSS in the fork; [ASM] fit predicts ~120–140 FPS on the TFE demos and ~85 FPS on TSE demo 1 at Quality | Certain, large gain on all GPU-bound scenes, and a prerequisite for measuring the target at all. Ranked second only because it does nothing for rank-1 scenes | S-Q runs now (same ray workload); FSR 2/3 integration spike | POC-41, POC-99 |
| 3 | **BLAS/TLAS rebuilds**: dynamic BLAS rebuilt from scratch every frame; all static-movable BLAS refitted when any movable brush moves | [SRC] RTGL1 `SetupBLAS` with `update = false` for dynamic geometry every frame; `ResubmitStaticMovable` refits every movable BLAS (RD-014 §13, M1-H3) | Cost grows with the number of accepted models, which rank 1 inflates; GPU and CPU both pay. Medium probability, medium share | Nsight GPU Trace: AS-build time per frame; counts of models, vertices and movable refits | POC-37 |
| 4 | **GPU per-pixel cost** in GPU-bound scenes (ray-gen passes, denoiser, texture bandwidth of the upscaled pack) | [EXP] TFE/TSE demo 1 scale with pixel count, GPU 99.6 %; [SRC] texture sampling with `textureGrad` (RD-014 §3.2) | Large share where GPU-bound, but rank 2 already cuts it by ~2×; the remaining wins are mostly settings with image impact, which the guard makes expensive | per-pass GPU time; C vs B (pack cost) | POC-39, POC-38 |
| 5 | **CPU submission and synchronization** (per-upload API overhead, staging copies, two frames in flight, pipeline-compilation hitches) | [SRC] each model part, particle batch, translucent brush layer and light is a separate RTGL1 call per frame; 2 frames in flight (RD-014 §13, M1-H5) | Probably part of rank 1 rather than separate; separately relevant for p99 and 1 % low | GPU idle gaps and fence-wait time in Nsight Systems; hitch count cold vs warm cache | POC-40, POC-100 |
| 6 | **Light cap and light lists** | [EXP] 1_3 FPS unchanged by legacy lights 0/3 and by the cap priority; 1_2 demo: cap 256 vs 1024 within ~3 %. [SRC] the shader evaluates at most 8 candidate lights per sample whatever the count; one global light list because no sector IDs are passed; CPU fire-model matching is O(potential × ignored) per frame (RD-014 §13, M1-H4) | Low performance value; sector light lists are a **quality** item (fewer noisy samples), and the CPU matching cost is folded into rank 1's profile | light counts and CPU time of `RT_AddPotentialLightSources` in the rank-1 profile | POC-39 (quality: RD-016 follow-up) |

Vulkan validation clean-up (POC-43) and the upstream RTGL1 defects (POC-44) run in parallel with ranks 1–3. Synchronization errors can hide stalls and invalidate measurements.

## Alternatives considered

| Alternative | Pros | Cons | Why not chosen (or: still open) |
|---|---|---|---|
| Target in native 1440p | simplest, no upscaler dependency | [ASM] needs ~1.5–1.8× on GPU-bound scenes and 3–6× on large TSE scenes; contradicts owner answer 1 | owner answer 1: native is the stretch goal |
| Count DLSS toward the target | exists today in the fork | cannot be distributed (RD-007 §5.3); owner answer 1 | rejected |
| Use FSR 1.0 (spatial) Quality as the target mode | exists today, same ray workload | spatial only, lower image quality; owner asked for temporal | used only as the interim proxy S-Q, never counts |
| Per-scene target (every scene ≥ 100) | strict, no averaging | one CPU-bound level can block M1 although most scenes pass | not chosen: owner decision P1 (geometric mean plus per-scene 1 % low floor) |
| Optimize the light path first (most visible "1000 lights" symptom) | intuitive | [EXP] light count does not move FPS on 1_3; [SRC] the GPU cost per sample is bounded | ranked 6 |
| Move to RTGL1 `hl1` (light grid, ReSTIR) first | upstream answer to light sampling | API-incompatible, large port; does not address rank 1 | POC-42 desk study only, decision in the proposed RTGL1-baseline ADR |

## Consequences

- Until temporal FSR exists, no run can show the target as met. M1 reports N and S-Q, and the S-Q results bound what T-FSR-Q can reach (minus the upscaler's own cost, a few tenths of a millisecond to ~1 ms at this size [ASM]).
- The large TSE scenes need CPU work in the engine's RT scene traversal, and possibly in the game loop. A game-loop limit outside the renderer would be an architectural limit and goes to the stop-rule memo early.
- Harness v2 must fix the gaps listed in annex A before POC-35 (exact 1440p client area, mode tag, FG guard, busiest-thread CPU, a single 1 % low definition, automatic ledger entries).
- POC-45 must exist before the first optimization package merges, because the guard decides whether a change is a free optimization or a setting.
- Revisit this ADR if the owner changes the target mode, the hardware or the budget, or if POC-36 shows the large TSE scenes are bound outside the renderer.

Former open owner questions, all decided on 2026-11-29 16:36 CET ([owner decision 2026-11-29 16:36 CET](https://github.com/Handelsonderneming-S-D-Broekhoven/SSTRE/pull/65#issuecomment-7258230448)):

1. **Aggregation:** decided, P1 (geometric mean ≥ 100 FPS, 1 % low floor 60 FPS per scene).
2. **Large TSE scenes:** decided, P2 (documented exception only after meaningful, generic investigation; explicit escalation).
3. **"High-v1":** decided, P3 (approved, including the culling and legacy-light defaults).
4. **Temporal FSR version:** decided, P4 (FSR 3.1 upscaler; to be integrated into RTGL1 as an M1 work item).
5. **Upscaled pack for TSE:** decided, P5 (most complete stable pack per campaign, pinned; optional one-hour extra pass).

## Acceptance criteria

- The owner has answered questions 1–5 (done, 2026-11-29 16:36 CET). Remaining: pin the pack versions and manifests (P5) before POC-35.
- Annex A gaps G1–G6 are closed in harness v2. Five runs of one RT cell give CV ≤ 3 %, and a deliberately FG-contaminated run is rejected.
- The "High-v1" profile file exists, is applied by the harness, and its hash appears in every run record.
- POC-35 has produced the A/B/C baseline at 1440p in N and S-Q under this protocol.
