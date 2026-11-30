# Roadmap

**Current stage: M1, RT and Engine Performance** (started 2026-11-30). Stage M0.1 (Rendering Correctness & Legacy Visual Modernization) is **closed**: the owner accepted **0.1.0-preview4.1** on 2026-11-30 ([issue #58](https://github.com/Handelsonderneming-S-D-Broekhoven/SSTRE/issues/58), comment 7286814361). Earlier history: presentation build 0.1.0-preview3 and the required polish build 0.1.0-preview4 (owner directive 2026-11-29, [issue #58](https://github.com/Handelsonderneming-S-D-Broekhoven/SSTRE/issues/58#issuecomment-7258851780)). M0 is done: 0.1.0-preview2 was delivered on 2026-11-28 (umbrella PRs #14–#18 merged). Phase 0 was reviewed by the owner on 2026-11-27. No calendar or budget is approved; effort is estimated per work package in the [backlog](backlog.md).

## Priority order (owner directives, binding)

**Preview2 → Rendering Correctness & Legacy Visual Modernization (M0.1) → Preview3 → required Preview4 polish gate (owner directive 2026-11-29: formal M1 starts only after Preview4 owner acceptance) → M1 Performance Optimization → M3 Geometry Enhancement → M2 PBR & Hex-Tiling → M4 Native Controller Support → M5 Multicontroller & Split-Screen → M6 Console Port Research.; then, deferred and non-blocking: Post-PBR visual enhancements (issue #36, may overlap M4), Modding and community (issue #38) and Release engineering (issue #39, before a public stable release).**

Origin of the M3-before-M2 order: owner [issue #22](https://github.com/Handelsonderneming-S-D-Broekhoven/SSTRE/issues/22) (geometry enhancement before PBR and hex-tiling, because the angular look of the original geometry is the more prominent limitation). The stage IDs M2 and M3 are kept so that existing cross-references stay valid; **M3 runs before M2**. Independent research and CPU-side preparation (for example the gameplay-capture survey POC-94) may overlap earlier stages.

Parallel track: the MSDF font track (POC-88, origin owner [issue #21](https://github.com/Handelsonderneming-S-D-Broekhoven/SSTRE/issues/21)) runs in parallel with M1. It blocks neither Preview3, which ships with the original bitmap fonts, nor the start of M1. Its GPU validation follows the GPU-lock and quiet-mode rules and never runs during benchmark campaigns.

The owner's evening directive of 2026-11-28, issued after testing preview2, inserted stage M0.1 and superseded the stage order of the earlier 2026-11-28 directive ("Demonstration Build → Performance Optimization → …"); all other rules of that directive stay in force. Full M1 optimization does not start until Preview3 (or Preview4) is validated and committed. Profiling infrastructure (for example harness v2, POC-33) may continue in parallel, and performance observations made during M0.1 are recorded for [RD-014](research/RD-014-rt-performance.md). CPU-only research, asset processing and tooling may run in parallel with any stage if they do not disturb measurements (GPU lock and quiet mode). The earlier directive's "Phase 1" is stage M1, its "Phase 2" is M2 + M3 (now in the order M3, then M2), and its "Phase 3" is M4 + M5.

| Stage | Objective | Entry criteria | Exit criteria (measurable) | Work packages | Status |
|---|---|---|---|---|---|
| **M0** Demonstration build | Integrated, playable preview: Classic-VK engine, optional RT, local HD layers, reproducibly AI-enhanced textures for the slice levels | sprint-2 pieces available | preview2 assembled locally; TFE `01_Hatshepsut` and TSE `1_0_InTheLastEpisode` and `1_1_Palenque` play in RT, Vulkan and OpenGL, and `1_2_Palenque` does not hang; engine patch series and docs merged after green CI; nothing questionable published (GATE-05) | sprint 2 ([backlog status](backlog.md#phase-1-sprint-status-2026-11-27)) | **done**: 0.1.0-preview2 delivered 2026-11-28 ([EXP-017](experiments/EXP-017-engine-integration.md), [EXP-019](experiments/EXP-019-vertical-slice-assets.md)); PRs #14–#18 merged; the preview2 build is kept unchanged as the reference build |
| **M0.1** Rendering correctness and legacy visual modernization | A visually correct, representative rendering baseline before performance work: universal legacy lighting reconstruction in RT, translucent light volumes, lightning and atmospheric effects, particles, general rendering defects, menu textures and responsive menu scaling | M0 exit; owner directive 2026-11-28 (evening); preview2 reference build kept | the [Preview3](#010-preview3) exit criteria P3-1..P3-13 pass; the menu criteria UI-1..UI-6 pass in Preview3, or in [Preview4](#010-preview4-required-gate) with the reason recorded; every S1/S2 entry of the [rendering defect register](rendering-defects.md) is `verified`, `closed`, or `deferred` by the lead with a reason | POC-75..93 ([backlog](backlog.md#stage-m01--rendering-correctness-and-legacy-visual-modernization)); dossiers [RD-016](research/RD-016-legacy-lighting-reconstruction.md), [RD-017](research/RD-017-legacy-effects-reconstruction.md), [RD-018](research/RD-018-menu-ui-modernization.md) | **closed** (owner acceptance of 0.1.0-preview4.1, 2026-11-30) |
| **M1** RT and engine performance | ≈100 FPS mean with RT, "High" profile and the upscaled pack at 2560×1440 on an RTX 4070, without frame generation | **Preview4 owner acceptance** (Preview4 exit criteria pass, the build is assembled, docs are merged after green CI; owner directive 2026-11-29, [issue #58](https://github.com/Handelsonderneming-S-D-Broekhoven/SSTRE/issues/58#issuecomment-7258851780)); benchmark harness v2 (POC-33) ready | (a) four-way benchmark A/B/C/D on ≥ 3 TFE and ≥ 3 TSE scenes incl. combat, with avg FPS, 1 % low, p50/p95/p99, GPU %, CPU % and VRAM, reported per mode (native, spatial, temporal, frame generation); (b) target met in the agreed mode, **or** the stop rule triggered and the owner has decided on the escalation memo; (c) 0 Vulkan validation errors in RT and raster on the test levels; (d) RTGL1 defects classified and fixed or documented; (e) no image change without an explicit setting (quality guard) | POC-33..46 | **in progress** (started 2026-11-30; comparisons against the immutable reference build 0.1.0-preview4.1) |
| **M3** Geometry enhancement (runs **before** M2; Origin: [issue #22](https://github.com/Handelsonderneming-S-D-Broekhoven/SSTRE/issues/22)) | Less visible angularity of prominent geometry: shading facets (normal smoothing, terminator correction) and real silhouette angularity (selective offline subdivision or mesh refinement), world brushes and model meshes (characters, enemies, props, curved architecture) treated separately, ranked by a gameplay-capture survey | **M1 exit** (optimized baseline D recorded); the CPU-only survey POC-94 may overlap M1 | RD-013 §7 criteria and the issue #22 acceptance criteria (RD-013 §1.1): measurable and visible improvement on the top-ranked POC-94 scenes of both campaigns; gameplay, collision, animation, material mapping, UVs, LOD and sector/portal/visibility semantics unchanged; all backends validated; triangle, memory, BLAS/TLAS and frame-time cost against the M1 baseline in POC-53; all techniques optional. Displacement (RD-013 technique 4) is **not** in M3: it needs M2 height maps and is the M2 follow-up POC-95 | POC-94, POC-54..56 | not started |
| **M2** PBR and hex-tiling (after M3; Origin: [issue #22](https://github.com/Handelsonderneming-S-D-Broekhoven/SSTRE/issues/22)) | PBR materials (normal, roughness, metallic, height, emissive), automated classification and QA, compression and packing, quality profiles; realtime stochastic hex-tiling as a generic RTGL1 feature, with baked, hybrid and low-end variants; follow-up: optional displacement of M3 render meshes from the new height maps | **M3 exit** (geometry enhancement validated; the M1 baseline D stays the cost reference) | (a) RD-008 §5 phase-5 criteria a–d; (b) hex-tiling criteria in RD-011 §7; (c) each feature benchmarked alone and combined against D (POC-53), including the M3 features; none with disproportionate cost is on by default; (d) PBR and hex-tiling work on the M3 render meshes (tangents per UV chart) | POC-47..53, POC-95 | not started |
| **M4** Native controller support | PC fully usable without keyboard and mouse; Xbox, DS4/DualSense and generic pads; Steam Input; Steam Deck | M3 and M2 implemented and validated, i.e. M2 exit (input design may start earlier, CPU only) | RD-012 §7 items 1–3; Steam Deck validated on hardware | POC-57..60; parallel, low priority, non-blocking: POC-98 (custom crosshair and sniper overlay, after M2) | not started |
| **M5** Multicontroller and split-screen | Per-player assignment, mixed devices, 4-player split-screen; RT split-screen feasibility | M4 exit | RD-012 §7 item 4 | POC-61..62 | not started |
| **M6** Console ports | **Research only** (ADR-0007): keep RD-009/RD-010 current and the interfaces portable | none | no console build is made; a port would need an IP-holder licence, a platform agreement and counsel answers (RD-007 Q14/Q19) | POC-63 | research |
| **Deferred tracks** (after M3 and M2; not on the M0.1–M5 critical path) | Post-PBR visual enhancements ([issue #36](https://github.com/Handelsonderneming-S-D-Broekhoven/SSTRE/issues/36)); Modding and community ([issue #38](https://github.com/Handelsonderneming-S-D-Broekhoven/SSTRE/issues/38)); Release engineering ([issue #39](https://github.com/Handelsonderneming-S-D-Broekhoven/SSTRE/issues/39)) | M3 and M2 done; research may overlap late milestones | per track in the backlog; no public binaries before the RD-007/RD-010 gates | POC-105..108; POC-112..115; POC-116..121 | not started |

Cross-cutting rules (details in the [backlog](backlog.md#rules-for-all-stage-m1m5-packages) and, for M0.1, [its rules](backlog.md#rules-for-stage-m01-packages)): no silent quality reductions; root cause before fixes, universal engine or asset-pipeline solutions before per-texture, per-entity or per-level workarounds; profile before optimizing; frame generation never counts toward a target; a diminishing-returns stop rule with escalation to the owner; TFE and TSE both; Vulkan and OpenGL raster keep working alongside optional RT; original gameplay and art direction preserved; licensing, clean-room and publication gates unchanged.

## Preview milestones of stage M0.1

These are the owner's acceptance criteria (directive §10) in measurable form. Thresholds marked [ASM] are proposals: track R1 calibrates them against run-to-run noise in POC-90 before the first acceptance run, and the lead records the final values here. Scenes and checkpoints come from the regression scene set (POC-89) and the comparison harness (POC-90). Captures and per-asset data stay local (GATE-05); public reports give level names, entity and blend classes, and numbers only.

Definitions used below:

- **Configurations**: the 7 comparison configurations of [RD-017](research/RD-017-legacy-effects-reconstruction.md) §4 (Classic-VK reference with original textures; SSTRE Vulkan, OpenGL and RT, each with original and with enhanced textures), plus **corrected RT**, the Preview3 candidate.
- **Luminance**: relative luminance of the capture in linear light (Rec. 709 weights), 0–1. **Fixed exposure**: RT auto-exposure replaced by a documented constant, for diagnostics only. Criteria about playability use the normal gameplay exposure.
- **Lit interior checkpoint**: an enclosed-space checkpoint whose Vulkan-raster reference capture has mean luminance ≥ 0.08 [ASM]. **Intentionally dark checkpoint**: one whose reference mean luminance is < 0.04 [ASM], or one the lead marks as dark in the scene set.
- **Validation level set**: the 3 showcase levels (TFE `01_Hatshepsut`, TSE `1_0_InTheLastEpisode` and `1_1_Palenque`) plus ≥ 3 non-showcase levels per campaign, chosen by R1 and not tuned by any track. An unmodified community level is added where licensing and the publication gates allow it.
- **Open blocking defect**: a [rendering defect register](rendering-defects.md) entry of severity S1 or S2 whose status is not `verified`, `closed`, `deferred` or `wont-fix`.
- **Quality-guard threshold**: the perceptual-difference threshold of POC-45; until POC-45 lands, R1's POC-90 noise floor (same build twice) × 2 [ASM].

### 0.1.0-preview3

| | Criterion |
|---|---|
| **Entry** | POC-75..87 and POC-89..91 each done, or deferred by the lead to Preview4 or M1 with the reason recorded in the backlog; engine, RTGL1 and asset-pipeline changes merged on the integration branches after green CI; the POC-90 harness runs the full checkpoint list unattended for the 7 configurations + corrected RT |
| **Contents** | integrated TFE and TSE RT; all preview2 functionality; fully upscaled showcase assets for Hatshepsut, Palenque and In the Last Episode; universal legacy lighting reconstruction; corrected translucent light volumes; corrected lightning and atmospheric effects; improved particle rendering and particle assets; further defect fixes; enhanced menu textures and responsive menu scaling (or Preview4), with the **original bitmap fonts** (MSDF fonts follow from the parallel POC-88 track, [issue #21](https://github.com/Handelsonderneming-S-D-Broekhoven/SSTRE/issues/21)); updated graphics profiles; reproducible runtime packaging (binary manifest, kept locally); updated technical documentation; comparison screenshots and benchmark results kept under the publication gates |
| **Exit** | P3-1..P3-13 below pass; UI-1..UI-6 pass or are carried into the required Preview4 (POC-93); the build is assembled locally, its docs and the EXP reports are merged after green CI |

| # | Directive criterion | Measurable form |
|---|---|---|
| P3-1 | Originally lit interiors no longer become unplayably dark only because RT is on | On every lit interior checkpoint of the validation level set, corrected RT at gameplay exposure has mean luminance ≥ 50 % of the Vulkan-raster reference, and ≤ 25 % of its pixels are below luminance 0.01 [ASM thresholds]; RDF-001 is `verified` |
| P3-2 | Intentionally dark areas keep their intended atmosphere | On every intentionally dark checkpoint, corrected RT mean luminance is ≤ 2× the raster reference [ASM] and does not exceed the nearest lit checkpoint of the same level; the lead's side-by-side review of these checkpoints is recorded as pass |
| P3-3 | Lighting reconstruction works across levels without manually positioned lights | P3-1 and P3-2 hold on ≥ 3 non-showcase levels per campaign with **0** added per-level light entries (no new cutscene lights or light whitelists in any RT tuning table), and with the temporary `1_2_Palenque` cave light override disabled for the run; POC-79 removes the override if it is redundant |
| P3-4 | Legacy light-effect geometry is no longer drawn as white boxes in validated scenes | Every light-volume checkpoint (≥ 4 scenes on ≥ 2 levels per campaign where raster draws such volumes [ASM count]) is reviewed as pass; 0 open blocking defects of the light-volume class (RDF-002 and its children) |
| P3-5 | Lightning no longer resembles a visibly outlined flashing texture | At the fixed lightning checkpoints in all 7 configurations + corrected RT, the lead's review is pass for corrected RT and for SSTRE raster with enhanced textures; the enhanced textures used by the lightning effect pass the P3-6 alpha metrics; RDF-003 is `verified` |
| P3-6 | Enhanced special effects keep their original transparency and visual intent | For 100 % of effect- and particle-class textures in the enhanced pack, either (a) alpha coverage at the material's alpha-test or blend threshold is within ±2 percentage points of the original at every mip level, and mean RGB in fully transparent texels deviates from the original by ≤ 4/255 [ASM], or (b) the recipe fell back to the original asset with a recorded reason (POC-85) |
| P3-7 | Legitimate transparent materials continue to render correctly | On the transparent-material checkpoints (windows, water, fog, glass, alpha-tested foliage, particles), corrected RT differs from preview2 RT by no more than the quality-guard threshold, or the difference is an intended correction listed in the release notes; 0 new open blocking defects in these classes |
| P3-8 | Particle effects show no significant new rendering regressions | On the particle checkpoints in RT, Vulkan and OpenGL: 0 new open blocking defects against preview2; the number of emitted particles per checkpoint is unchanged (same demo, same engine counter) |
| P3-9 | Existing Vulkan and OpenGL functionality stays intact | TFE and TSE × Vulkan and OpenGL: menu, level load and demo playback to the end pass 100 %; raster captures differ from preview2 by no more than the quality-guard threshold except listed intended changes; 0 new Vulkan validation errors against preview2 on the test levels |
| P3-10 | All three showcase levels pass runtime and active gameplay validation | Each showcase level × RT, Vulkan and OpenGL: the level loads and ≥ 10 min [ASM] of active play including combat (or play to the level end) completes without crash, hang or watchdog kill; 0 RTGL1 API errors; no open S1 register entry on these levels |
| P3-11 | Additional non-showcase levels pass representative lighting and effects tests | ≥ 3 non-showcase levels per campaign pass P3-1, P3-2, P3-4, P3-7 and P3-8 on their checkpoints |
| P3-12 | Performance regressions are measured and documented | POC-91 report: preview2 vs Preview3 on the same scenes, RT and raster, under `-Quiet`, ≥ 5 valid runs per cell, with mean FPS, 1 % low and p99 per scene; the incremental cost of each substantial correction (on/off A/B) is listed; every regression beyond the cell's regression threshold is named with its cause and an M1 note |
| P3-13 | Publication gates, licensing restrictions and CI requirements stay enforced | `scripts/validate_repo.py` and REUSE lint green in every repository touched; GATE-05 review of all public docs and commits (no asset paths, file hashes or texture names); no game data, restricted screenshots or binaries published; the build stays local (ADR-0006) |

Menu criteria (in Preview3, or in the required Preview4 gate):

| # | Directive criterion | Measurable form |
|---|---|---|
| UI-1 | Enhanced menu assets are validated | 100 % of UI-class assets in the POC-86 inventory are either accepted by the UI recipe QA (glyph comparison against the original passes, no added outlines, transparency preserved) or fall back to the original; the enhanced UI layer stays opt-in under ADR-0009 |
| UI-2 | The menu layout scales correctly across the specified resolutions | At 1280×720, 1280×800, 1920×1080, 2560×1440, 3440×1440 and 3840×2160, in RT, Vulkan and OpenGL, every screen of the POC-87 menu test list has 0 elements clipped or off-screen and 0 overlapping interactive regions, and the background aspect-ratio error is ≤ 1 % (from the menu layout dump) |
| UI-3 | Ultrawide and Steam Deck aspect ratios are supported | UI-2 passes at 3440×1440 (21:9) and 1280×800 (16:10), with no stretched background or element (aspect error ≤ 1 %) |
| UI-4 | Text stays sharp and readable | With the original bitmap fonts: the smallest glyph cap height is ≥ 9 px at 1280×800 (target 12 px, as in POC-68) and no glyph is clipped or misaligned at any of the 6 resolutions. The former sharpness clause (≥ 1 font texel per screen pixel, or a distance-field/vector path) conflicts with shipping bitmap fonts and moves to the MSDF track POC-88 (Origin: [issue #21](https://github.com/Handelsonderneming-S-D-Broekhoven/SSTRE/issues/21)); it is not a Preview3/Preview4 criterion |
| UI-5 | Interactive regions stay aligned with visual elements | An automated click test on every item of the test list at all 6 resolutions: a click at the visual centre activates that item in 100 % of cases; hit box vs drawn box offset ≤ 2 px |
| UI-6 | The menu stays suitable for future controller navigation | Every interactive item of the test list is reachable through the focus abstraction (POC-87; moved from POC-88, which became the MSDF font track per [issue #21](https://github.com/Handelsonderneming-S-D-Broekhoven/SSTRE/issues/21)) with directional input only; a design note maps focus, selection state and button prompts to the M4 input design ([RD-012](research/RD-012-input-local-multiplayer.md)) |

### 0.1.0-preview4 (required M0.1 polish gate)

Owner directive 2026-11-29 ([issue #58](https://github.com/Handelsonderneming-S-D-Broekhoven/SSTRE/issues/58#issuecomment-7258851780)): before the formal start of M1, an integrated **M0.1 Preview4** build is required (no longer optional). This supersedes the earlier Preview3-only acceptance gate. M1 preparation may continue in parallel.

| | Criterion |
|---|---|
| **Content** | (1) viewmodel clipping correction, including the chainsaw ([POC-96](backlog.md#stage-m01--rendering-correctness-and-legacy-visual-modernization), [POC-97](backlog.md#stage-m01--rendering-correctness-and-legacy-visual-modernization); owner issues [#28](https://github.com/Handelsonderneming-S-D-Broekhoven/SSTRE/issues/28) and [#31](https://github.com/Handelsonderneming-S-D-Broekhoven/SSTRE/issues/31)); (2) validated interior-radiance (LIGHT4) adjustments; (3) corrected Preview3 release notes; (4) other ready, low-risk M0.1 polish. Only validated changes go in; residual or deferred items are reported explicitly. No M1 optimization goes in. Menu work (UI-1..UI-6) stays optional content, included only where validated |
| **Validation** | targeted smoke and visual checks on the changed paths; performance-regression checks on the changed paths (`-Quiet`, ≥ 5 valid runs per changed cell); E3 and EXP-029 evidence reused for unchanged paths; P3-13 publication gates re-checked |
| **Deliverable** | a versioned local build with launch instructions, provenance, changelog, known limitations and an owner acceptance checklist |
| **Exit** | the Preview4 build is assembled and its docs are merged after green CI; the owner accepts Preview4 against the checklist. Formal M1 execution begins only after this acceptance |

The definitive M1 benchmark baseline is recorded on the accepted Preview4.1 (immutable reference build for M1 comparisons), with EXP-029 as the Preview3 reference.

#### Owner retest (2026-11-29/30) and Preview4.1 fix round

The owner retested 0.1.0-preview4. The findings are recorded as [RDF-023..028](rendering-defects.md) (observations, not yet root-caused); tracks SKY (POC-127), LOAD (POC-128), FOL (POC-129) and the packaging fix (POC-130).

- **Preview4 was not accepted as such;** the findings below led to Preview4.1, which the owner accepted on 2026-11-30 (see "M0.1 closure" below).
- **Blockers for Preview4.1:** the savegame-load crash (RDF-026, LOAD) and the RT image being far too dark during the TFE 01 opening storm (RDF-023, SKY).
- **Investigated in parallel:** RT sky trailing (RDF-024), brightness pumping (RDF-025) and foliage/cut-out planes (RDF-028, FOL). Each goes into Preview4.1 if validated, otherwise it is listed as a known issue.
- **Update 2026-11-30 (Preview4.1 scope):**
  - RDF-028: fixes F2 and F3 are now in scope (owner approved 2026-11-30; track FOL2).
  - RDF-026: the fix was validated at runtime on 2026-11-30. The TSE RT and TSE-Classic RT crash reproduced with the shipped DLL and did not reproduce with the fix; Vulkan is unaffected; TFE did not reproduce.
  - RDF-025: EXP-033 ([PR #85](https://github.com/Handelsonderneming-S-D-Broekhoven/SSTRE/pull/85)) shows no pumping with a static camera. The barrier fix is FPS-neutral and not shown to fix the pumping, so RDF-025 stays open; the motion cases are blocked by input injection.
- **Preview4.1 status (2026-11-30):** assembled and validated 2026-11-30 as a local build; accepted by the owner on 2026-11-30 (see "M0.1 closure" below).
  - Contents: RDF-026 fixed (quickload use-after-free); RDF-023 fixed (`srt_iAnimatedBlendMode 1`); RDF-024 fixed (`srt_iSkyLayerOrder 1`); RDF-028 F2 (`srt_iAlphaTestMode 1`) and F3 (colour ringing clamp) with a small visible gain; an RTGL1 histogram barrier correctness fix (not an RDF-025 fix).
  - RDF-023, RDF-024, RDF-026 and RDF-027 are "fixed in 0.1.0-preview4.1, accepted by owner 2026-11-30".
  - Engine patch series: SSTRE-Engine #11 (classic-vk 0065-0076, rtgl1 0011-0012). Experiments: EXP-031 ([#95](https://github.com/Handelsonderneming-S-D-Broekhoven/SSTRE/pull/95)), EXP-032b ([#96](https://github.com/Handelsonderneming-S-D-Broekhoven/SSTRE/pull/96)), EXP-033 ([#85](https://github.com/Handelsonderneming-S-D-Broekhoven/SSTRE/pull/85)), EXP-034 ([#97](https://github.com/Handelsonderneming-S-D-Broekhoven/SSTRE/pull/97)).
  - RDF-025 stays open: EXP-034 rules out exposure; the main measured effect is an interior settle after movement (RTGL1 temporal accumulation suspected), plus rare single-frame events while turning that do not reproduce. It is not yet shown to match the owner's observation (owner question DEC-20261130-07 open).
  - New low-severity finding RDF-029 (RT visible sky ignores the SE blending shade layer, from EXP-031); follow-up in SKY, not a Preview4.1 blocker.
- **Owner decisions 2026-11-30:** DEC-20261130-05 = B (keep the colour-only F3 in 4.1; a conservative alpha-channel ringing correction goes to Preview5 with a pack rebuild and an A/B of cut-out coverage and performance). DEC-20261130-06 = A (F1 footprint-matched alpha-test LOD goes to Preview5, track FOL3, POC-137, validated independently and together with the alpha correction; F5 thin-surface lighting stays planned for M2).
- **Preview5 scope (planned):** track FOL3 (POC-137): RT foliage F1 plus the alpha ringing correction (RDF-028). Dev-only input-injection test hook POC-138 supports the regression suite and the RDF-025 motion cases.
- **Included:** the savegame folder fix (RDF-027). Preview3 and Preview4 shipped without the save subfolders, so saving was impossible; the assembly script is fixed for Preview4.1.
- Formal M1 started on 2026-11-30 after owner acceptance of Preview4.1.

#### M0.1 closure: owner acceptance of 0.1.0-preview4.1 (2026-11-30)

The owner approved Preview4.1 on 2026-11-30 ([issue #58](https://github.com/Handelsonderneming-S-D-Broekhoven/SSTRE/issues/58), comment 7286814361) and closed the M0.1 owner acceptance gate. Issues #28 (weapon viewmodel) and #31 (chainsaw) were closed with this acceptance (POC-96, POC-97).

- **Owner statement on vegetation (RDF-028):** vegetation remains acceptable for this phase and is not a blocker for M0.1 or M1. The outstanding alpha-channel ringing and footprint-matched alpha-test LOD improvements remain a separate FOL3 track for Preview5 (POC-137), as previously approved; thin-surface lighting (F5) remains in M2.
- **Known open item:** the RDF-025 / LIGHT6 micro-flicker investigation stays open and documented (EXP-034). Acceptance is not evidence that every known defect is resolved.
- **Immutable reference:** Preview4.1 is kept unchanged as the accepted reference build for all M1 comparisons.

**Accepted build identity (0.1.0-preview4.1)**

| Item | Value |
|---|---|
| Version | 0.1.0-preview4.1 |
| Engine | branch `m01/preview41`, commit `c958939b` |
| Public patch series | SSTRE-Engine #11 (classic-vk 0065-0076, rtgl1 0011-0012) |
| RTGL1 | `15916cd` |
| Content | vertical slice v1 plus the FOL2 F3 slice |

**Validation evidence summary**

- Assembly and provenance checks passed.
- RDF-019: 4/4.
- Static and hardware regression suite (REG) passed, including REG-LOAD-001 (savegame load) on TSE RT, TSE-Classic RT, TSE Vulkan and TFE RT.
- Smoke test: 12/12 launchers.
- SKY: TFE storm in RT and Vulkan, 0.49.
- Foliage checks passed.
- FPS, TFE d1, RT, 1440p: 56.5 and 58.1 against 58.3 for the reference.

**Release notes (0.1.0-preview4.1)**

- Fixed: savegame load crash (RDF-026); savegame folder packaging, so saving works as shipped (RDF-027); RT too dark during the TFE 01 opening storm (RDF-023); RT sky trailing and ghosting (RDF-024).
- Improved: foliage and cut-out planes, colour ringing clamp and alpha-test mode (RDF-028 F2 and F3); RTGL1 histogram barrier correctness fix.
- Known limitations: RDF-025 RT micro-flicker (open, under investigation); RDF-028 alpha-channel ringing and footprint-matched alpha-test LOD (FOL3, Preview5); RDF-029 RT visible sky ignores the SE blending shade layer (low severity); thin-surface lighting (M2).

## Foundation phases (Phase 0 plan)

The original phase table stays valid as a list of capabilities. Its order is now governed by the stages above.

| Phase | Objective | Status / where it went |
|---|---|---|
| 0 | Bootstrap and evidence-based research | done (owner-reviewed 2026-11-27) |
| 1 | Engine baseline | builds and TFE/TSE launch done; the performance baseline moves into M1 (POC-35, at 2560×1440) |
| 2 | Asset extraction and mapping | partly done (EXP-007/008/012); continues in parallel (CPU) |
| 3 | AI toolkit prototype | PoC done for the slice (EXP-013); continues in parallel |
| 4 | First full texture build | after M1 has set the VRAM and performance budget; CPU work may run in parallel |
| 5 | PBR integration | = M2 (after M3, [issue #22](https://github.com/Handelsonderneming-S-D-Broekhoven/SSTRE/issues/22)) |
| 6 | Rendering and TSE compatibility | RT on TSE done for the slice (EXP-018); rendering correctness in M0.1 (RD-016..018); full coverage spread over M0.1, M1, M3 and M2 |
| 7 | PC alpha | after M4 (controller support is part of a usable PC build) |
| 8 | Console feasibility and ports | = M6, research only |
| 9 | Public stable release | after counsel clears the binary-distribution blockers (RD-007, RD-010) |

Notes:

- Console work is optional and must not block a viable PC release. Xbox Series X|S, PS5 and Switch/Switch 2 are research targets, not promised ports. See [RD-006](research/RD-006-platforms.md), [RD-009](research/RD-009-ps5-homebrew.md) and [RD-010](research/RD-010-homebrew-distribution.md).
- Future games are outside the current delivery scope.
- Stage order after M1 is M3 (geometry) and then M2 (PBR and hex-tiling), per owner [issue #22](https://github.com/Handelsonderneming-S-D-Broekhoven/SSTRE/issues/22); displacement mapping (RD-013 technique 4) is the M2 follow-up POC-95 because it needs M2 height maps.
- The MSDF font track (POC-88, [issue #21](https://github.com/Handelsonderneming-S-D-Broekhoven/SSTRE/issues/21)) runs in parallel with M1 and is integrated once validated; it is not an entry or exit criterion of Preview3, Preview4 or M1.
- Owner directives #34..#39 (backlog): #34 adds POC-99..102 to M1 (temporal quality, pipeline cache, benchmark mode, hardware detection after M1 evidence) and extends POC-33, 40, 41; #35 is POC-103, parallel with M3 and not a Preview3 or M1 gate; POC-104 (parallax occlusion mapping research) sits in M2; #37 adds POC-109..111 to M4 (HUD/FOV/raw mouse, then display modes, then accessibility); the deferred tracks #36, #38 and #39 are listed in the stage table and do not delay Preview3 or M1.
- Owner decisions 2026-11-29 ([issue #58 comment 7256356526](https://github.com/Handelsonderneming-S-D-Broekhoven/SSTRE/issues/58#issuecomment-7256356526)): physical AMD RDNA2 Linux validation is deferred until hardware is confirmed (blocks nothing, never claimed); RD-015 `docker build` is authorized with no internet exposure; POC-122 (community maps for local testing) and POC-123 (non-AI conventional processing of mixed effect/opaque atlases) are research within existing work and are not Preview3 acceptance gates.
- Dedicated server (owner [issue #64](https://github.com/Handelsonderneming-S-D-Broekhoven/SSTRE/issues/64), [RD-020](research/RD-020-dedicated-server.md), POC-124): a standing parallel track (audit, hardening and validation of the TFE/TSE `DedicatedServer` and a Linux/Windows headless build; loopback or isolated testing only). It is **not** a Preview3 or M1 gate; builds and runs wait until the quiet-mode benchmark window allows.
- Standing practice tracks (owner issues #81..#84, 2026-11-30; none is a release gate): POC-133 permanent regression suite (REG; every fixed defect gets a test or a documented exception; CI lightweight, hardware tests local under the locks); POC-134 standing security maintenance (SEC; Dependabot triage, static analysis, dependency scanning, isolated fuzzing, CVE initiation under the existing disclosure and embargo rules); POC-135 reproducible builds and release provenance (planning now in [plans/reproducible-builds.md](plans/reproducible-builds.md), implementation in M1, not a Preview4.1 blocker, coordinated with LIC POC-132 and RD-015); POC-136 upstream intake (EXT, [plans/upstream-intake.md](plans/upstream-intake.md); complements #45, no automerge or unreviewed pin changes).
- From M0.1 on, visible rendering defects are tracked in the prioritized [rendering defect register](rendering-defects.md) (RDF-001…).
- Gate criteria for the foundation phases are in [RD-008](research/RD-008-testing-release.md) §5. Proposed ADRs for the new stages are listed in the [backlog](backlog.md#proposed-adrs-for-the-leadowner).
