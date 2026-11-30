# Rendering defect register

> **Status: skeleton with seed entries, created by track DOCS on 2026-11-28.** Maintained by track R1 (POC-89) from M0.1 on. R1 files and triages defects; it does not fix engine code. The lead assigns each defect to the owning track. Stage and acceptance criteria: [roadmap](roadmap.md#preview-milestones-of-stage-m01); packages: [backlog](backlog.md#stage-m01--rendering-correctness-and-legacy-visual-modernization).

Owner directive 2026-11-28 (evening) §7: a prioritized register of visible rendering defects, covering missing or wrongly culled geometry, sky artefacts, transparency and blending, water and underwater transitions, fog and haze, material classification, light intensity and colour, particles, lightning and atmospherics, decals, animated textures, emissive materials, weapon rendering, HUD, shadows, normals, texture filtering and mipmaps, and menu rendering.

## Rules

- **GATE-05.** Entries name levels, entity classes, engine source identifiers and blend/flag names only. No game asset paths, file hashes or texture names; no screenshots. Per-asset details, positions and captures stay in R1's local workspace and are referenced by a local id.
- **Engine vs asset.** Every entry is classified before it is assigned: **engine** (SSTRE engine or RT layer), **RTGL1**, **asset-processing** (Remaster-Toolkit/AssetCompiler output), **content** (original data, not fixable without a declarative exception), or **unknown** (not yet isolated). The 7-configuration matrix of [RD-017](research/RD-017-legacy-effects-reconstruction.md) §4 is the standard isolation method.
- **Universal fixes.** The proposed correction is universal (engine, RTGL1 or recipe level). Per-texture, per-entity or per-level workarounds are not accepted; an unavoidable exception is declarative data with a documented reason.
- **Evidence labels** [DOC]/[SRC]/[EXP]/[ASM] apply to the cause fields.
- Priority follows impact on playability, visual correctness and the next presentation build (Preview3).

## Severity scale

| Severity | Meaning | Examples |
|---|---|---|
| **S1** blocker | Makes an area unplayable, or crashes or hangs; or misrepresents a core Preview3 feature in a showcase level | interior too dark to navigate; level hang |
| **S2** major | Conspicuous, frequent visual error in normal play, no in-renderer workaround | light volumes drawn as white boxes; broken effect class |
| **S3** minor | Visible but localized, rare or subtle | sky streaks in one level; one particle effect missing |
| **S4** cosmetic or tooling | Minimal visual impact, or affects tooling, captures or menus only | grey engine screenshots; option listed in the wrong mode |

S1 and S2 entries block the Preview3 exit unless the lead defers them with a reason (roadmap, "open blocking defect").

## Status vocabulary

`new` → `triaged` (classified, severity and owner set) → `investigating` → `root-caused` (confirmed root cause recorded) → `fix-in-progress` → `fixed` (merged on an integration branch) → `verified` (regression test passes on the candidate build) → `closed` (released in a preview).
Side exits: `deferred` (to Preview4 or a later stage, with reason), `wont-fix` (with reason, lead approval), `duplicate` (of RDF-NNN), `cannot-reproduce`.

## Summary

| ID | Title | Campaign | Renderer | Kind | Severity | Status | Owner track | POC |
|---|---|---|---|---|---|---|---|---|
| [RDF-001](#rdf-001-interiors-almost-black-in-rt) | Interiors almost black in RT | TFE, TSE | RT | unknown (engine/RT layer suspected) | S1 | verified | LIGHT (L1, L2) | POC-75..79 |
| [RDF-002](#rdf-002-translucent-light-volumes-drawn-as-white-boxes) | Translucent light volumes drawn as white boxes | TFE, TSE [ASM] | RT | unknown (engine/RTGL1 suspected) | S2 | verified | FXT (L3) | POC-80, POC-81 |
| [RDF-003](#rdf-003-lightning-looks-like-an-outlined-flashing-texture) | Lightning looks like an outlined flashing texture | TSE [ASM: both] | unknown | unknown | S2 | verified | FXT (FX1) + A3 | POC-82, POC-83, POC-85 |
| [RDF-004](#rdf-004-sky-streaks-in-tse-1_1_palenque-rt) | Sky streaks in TSE `1_1_Palenque` RT | TSE | RT | engine | S3 | investigating | engine-other (R1 proposal) → lead | POC-89 |
| [RDF-005](#rdf-005-chainsaw-first-person-particles-not-drawn-in-rt) | Chainsaw first-person particles not drawn in RT | TSE | RT | engine | S3 | verified | FXP (FX2) | POC-84 |
| [RDF-006](#rdf-006-se1-fog-and-haze-not-shown-in-rt) | SE1 fog and haze not shown in RT | TFE, TSE | RT | engine (+RTGL1) | S2 | root-caused | FXT | POC-80, POC-83 |
| [RDF-007](#rdf-007-engine-screenshots-grey-in-vulkan) | Engine screenshots grey in Vulkan | TFE, TSE | Vulkan raster, RT | engine | S4 | root-caused | engine-other (lead to assign) | POC-45 |
| [RDF-008](#rdf-008-rt-options-listed-in-the-vulkan-rendering-options-menu) | RT options listed in the Vulkan rendering-options menu | TFE, TSE | Vulkan raster, OpenGL [ASM] | engine | S4 | triaged | UI1 | POC-87 |
| [RDF-009](#rdf-009-sky-instead-of-distant-hillside-in-tse-1_1_palenque-rt) | Sky drawn instead of distant hillside in TSE `1_1_Palenque` RT | TSE | RT | not a defect | — | wont-fix | none | POC-89 |
| [RDF-010](#rdf-010-under-water-looks-like-open-air-in-tse-rt-no-water-medium) | Under water looks like open air in TSE RT | TSE | RT | engine | S3 | fix-in-progress | FXT | POC-80 |
| [RDF-011](#rdf-011-first-person-weapon-framed-differently-in-rt-weapon-fov-ignored) | First-person weapon framed differently in RT (weapon FOV ignored) | TFE, TSE | RT | engine | S2 | verified | WPN | POC-96 |
| [RDF-012](#rdf-012-lens-flares-and-light-coronas-missing-in-vulkan-raster) | Lens flares and light coronas missing in Vulkan raster | TSE (TFE to check) | Vulkan raster | engine (inherited from Classic-VK) | S3 | triaged | FXT | POC-83 |
| [RDF-013](#rdf-013-sunlit-outdoor-scenes-brighter-and-flatter-in-rt-than-in-raster) | Sunlit outdoor scenes brighter and flatter in RT | TSE | RT | engine | S3 | triaged | LIGHT | POC-76 |
| [RDF-014](#rdf-014-weapon-viewmodel-clips-into-walls-layers-not-separated-framing-too-zoomed-out) | Weapon viewmodel clipping, layering and framing | TFE, TSE [ASM] | to establish | engine | S2 | fixed in Preview4/4.1 (viewmodel fit), accepted by owner 2026-11-30 (#28 closed) | WPN | POC-96 |
| [RDF-015](#rdf-015-tse-chainsaw-model-shows-graphical-glitches) | TSE chainsaw model glitches | TSE | to establish | unknown | S3 | fixed in Preview4/4.1 (viewmodel fit), accepted by owner 2026-11-30 (#31 closed) | WPN | POC-97 |
| [RDF-016](#rdf-016-ultrawide-aspect-ratios-match-no-aspect-adjuster-window) | Ultrawide aspect ratios match no adjuster window | TFE, TSE | all | engine | S2 | root-caused | WPN | POC-96 |
| [RDF-017](#rdf-017-hud-scales-by-width-only-and-is-about-134-too-large-on-ultrawide) | HUD scales by width only (1.34× on ultrawide) | TFE, TSE | all | engine | S3 | root-caused | UI1 (follow-up) | POC-87 |
| [RDF-018](#rdf-018-console-last-lines-overlap-the-corner-logo-in-the-menu-at-1440p) | Console last-lines overlap the menu corner logo at 1440p | TFE, TSE [ASM] | all | engine | S4 | triaged | UI1 (follow-up) | POC-87 |
| [RDF-019](#rdf-019-tfe-weapon-shows-a-magentacyan-checker-texture-in-rt-test-override-shipped-in-preview2) | TFE weapon shows a checker test texture in RT (test override shipped) | TFE | RT | asset-processing (packaging) | S2 | verified | Integration | POC-92 |
| [RDF-020](#rdf-020-flashlight-hint-shown-in-tfe-rt-although-tfe-has-no-flashlight-binding) | Flashlight hint shown in TFE RT without a binding | TFE | RT | engine | S3 | triaged | engine-other | — |
| [RDF-021](#rdf-021-blue-light-beam-effect-at-the-end-of-the-tse-3_3-corridor-missing-in-rt) | Blue light-beam effect missing in RT (TSE 3_3) | TSE | RT | engine | S3 | triaged | FXT (R1 proposal) | POC-80 |
| [RDF-022](#rdf-022-tse-2_1-marker-1-renders-black-in-rt) | TSE `2_1` marker 1 renders black in RT | TSE | RT | engine (RT layer) [ASM] | S2 | new | LIGHT | POC-76 |
| [RDF-023](#rdf-023-rt-too-dark-during-the-tfe-01-opening-storm) | RT too dark during the TFE 01 opening storm (owner retest of Preview4) | TFE | RT | engine (RT layer) [ASM] | S2 | fixed in 0.1.0-preview4.1, accepted by owner 2026-11-30 | SKY | POC-127 |
| [RDF-024](#rdf-024-rt-sky-trailing-and-ghosting-in-tfe-01) | RT sky trailing and ghosting in TFE 01 (owner retest of Preview4) | TFE | RT | engine (RT layer) [ASM] | S3 | fixed in 0.1.0-preview4.1, accepted by owner 2026-11-30 | SKY | POC-127 |
| [RDF-025](#rdf-025-rt-brightness-flicker-and-pumping) | RT brightness flicker and pumping (owner retest of Preview4) | TFE (TSE to check) | RT | engine (RT layer) [ASM] | S3 | open (EXP-033, EXP-034: exposure ruled out; owner question open) | LIGHT5 | POC-131 |
| [RDF-026](#rdf-026-loading-a-savegame-crashes) | Loading a savegame crashes (owner retest of Preview4) | TSE (TFE to check) | RT; other launchers to check | engine | S1 | fixed in 0.1.0-preview4.1, accepted by owner 2026-11-30 | LOAD | POC-128 |
| [RDF-027](#rdf-027-saving-impossible-as-shipped-missing-savegame-subfolders) | Saving impossible as shipped: missing savegame subfolders (owner retest of Preview4) | TFE, TSE | all | packaging | S2 | fixed in 0.1.0-preview4.1, accepted by owner 2026-11-30 | LOAD (packaging) | POC-130 |
| [RDF-028](#rdf-028-foliage-and-cut-out-planes-look-wrong) | Foliage and cut-out planes look wrong (owner retest of Preview4) | to establish | to establish | to establish (assets or RT layer) | S3 | F2 + F3 in 4.1; accepted for this phase by owner 2026-11-30; F1 + alpha ringing correction: FOL3, Preview5; F5 thin-surface lighting: M2 | FOL, FOL2, FOL3 | POC-129, POC-137 |
| [RDF-029](#rdf-029-rt-visible-sky-ignores-the-se-blending-shade-layer) | RT visible sky ignores the SE blending shade layer (EXP-031) | TFE | RT | engine (RT layer, sky upload) | S3 minor | open; not a Preview4.1 blocker | SKY (follow-up) | POC-127 |

## Entry template

Copy for each new defect. Fields follow directive §7. Unknown fields say "unknown", not blank.

```markdown
### RDF-NNN: <short title>

| Field | Value |
|---|---|
| ID | RDF-NNN |
| Reported | <date>, <who / which run> |
| Reproduction | <level, start or checkpoint id, steps, settings/cvars, build> (positions and captures: local id only) |
| Campaign | TFE / TSE / both |
| Renderer | RT / Vulkan raster / OpenGL / all; textures original / enhanced |
| Affected class | <material or blend class, entity class, effect or particle class; no asset names> |
| Kind | engine / RTGL1 / asset-processing / content / unknown |
| Severity | S1..S4, with the reason |
| Suspected root cause | <hypothesis, [ASM]> |
| Confirmed root cause | <[SRC]/[EXP] with code location or experiment>, or "not yet" |
| Proposed universal correction | <engine / RTGL1 / recipe-level fix; declarative exception only with reason> |
| Regression test | <checkpoint ids in the POC-89 scene set, metric and threshold> |
| Performance implications | <expected or measured cost; M1 note> |
| Owner track / POC | <track>, <POC id> |
| Status | <status> (<date>) |
| Links | <EXP report, PR, commits> |
```

## Entries

### RDF-001: Interiors almost black in RT

| Field | Value |
|---|---|
| ID | RDF-001 |
| Reported | 2026-11-28, owner manual test of 0.1.0-preview2 |
| Reproduction | Play interiors that are adequately lit in Vulkan raster with RT on, in both campaigns; exact checkpoints to be defined by R1 in POC-89 (several per campaign, incl. non-showcase levels). Historic case: TSE `1_2_Palenque` spawn cave was black in RT until per-level cutscene lights were added (EXP-017 R3/R12). **R1 checkpoints (non-showcase, no manual lights):** `tse-corr-2_1m3` (torch-lit corridor: raster luma 33.9, RT 1.8, 97 % of pixels near-black, the torch flame is the only visible object; the weapon is black too), `tse-vol-2_4m1` (hall: raster 39.4, RT 10.7). The research sweep (`vk-enh` vs `rt-enh`) found the same in `tse-room-2_2m1`, `tse-part-2_2m20`, `tse-cave-3_1m20` and `tse-cave-3_2m18` (RT almost black; only emissive surfaces and particles visible), and in `tse-dark-1_3m20` (the red light colour of the room is lost: RT grey-brown). Outdoor and moonlit checkpoints (`tse-out-1_3m10`, `tse-snow-3_2m1`, `tse-night-3_1m1`) are lit. Local light sources (torches, lit windows) add nothing in RT. Details in EXP-025 §4. Fixed exposure −4 gives the same result (luma 1.7), so it is missing light, not exposure |
| Campaign | TFE, TSE |
| Renderer | RT; original and enhanced textures |
| Affected class | world lighting: sector ambient, brush shadowmap illumination, light entities (classes to be listed by POC-75) |
| Kind | unknown; engine/RT layer suspected |
| Severity | S1: areas become unplayably dark; central to Preview3 (P3-1..P3-3) |
| Suspected root cause | [ASM] RT does not use sector ambient and shadowmap illumination, and filters out some light entities (helper or invisible lights, threshold, culling); possibly worsened by exposure. See [RD-016](research/RD-016-legacy-lighting-reconstruction.md) H1–H4 |
| Confirmed root cause | not yet (POC-75) |
| Proposed universal correction | RD-016 order: native light conversion → legacy ambient term → lightmap-assisted compensation → probes only if needed; no per-level lights; remove the 1_2 cave override when redundant |
| Regression test | lit interior and intentionally dark checkpoints of the validation level set; P3-1, P3-2, P3-3. R1 harness: `matrix.ps1 -Ids tse-corr-2_1m3,tse-vol-2_4m1,tfe-corr-03m8,tfe-room-04m6 -Configs cvk,rt-orig,fix` with LIGHT's Bin, metric RT luma vs `cvk` (target within ±25 % at fixed exposure, no area < 50 % of raster) |
| Performance implications | to be measured per step (no point-light explosion; ambient term target ≤ 0.5 ms at 1440p [ASM]) |
| Owner track / POC | LIGHT (L1, L2), POC-75..79 |
| Status | **verified** (2026-11-28, INT, [EXP-028](experiments/EXP-028-preview3-integration.md)): on the 0.1.0-preview3 candidate the lit-interior checkpoints `tse-corr-2_1m3`, `tse-vol-2_4m1`, `tfe-room-04m6`, `tfe-water-09m5` pass P3-1 (corrected RT mean luminance ≥ 50 % of Vulkan raster, ≤ 25 % near-black pixels) with no per-level lights; fixed by LIGHT (`srt_iLegacyLights` 3). Under free auto exposure the corrected RT was 2–4× brighter than raster on intentionally dark checkpoints; the final candidate (`68e9385d`) uses clamped exposure (`srt_iExposureMode` 2, LIGHT3): 1.17× and 2.22× on the two dark checkpoints, P3-2 partial pending the owner decision (issue #56) |
| Links | [EXP-017](experiments/EXP-017-engine-integration.md), [EXP-018](experiments/EXP-018-rt-tse.md) |

### RDF-002: Translucent light volumes drawn as white boxes

| Field | Value |
|---|---|
| ID | RDF-002 |
| Reported | 2026-11-28, owner manual test of 0.1.0-preview2 |
| Reproduction | Rooms with translucent geometry that represents light entering through openings or light shafts; RT on. **R1 checkpoint `tse-vol-2_4m1`** (TSE `2_4_TowerOfBabylon`, marker 1): raster shows two soft yellow light shafts, RT (orig and enh identically) shows two opaque white-grey boxes over an otherwise black room — not a showcase level, so the defect is generic |
| Campaign | observed in the preview2 levels and TSE `2_4` [EXP]; TFE [ASM] |
| Renderer | RT; raster (Classic-VK, SSTRE Vulkan, OpenGL) as intended [EXP]; identical with original and enhanced textures, so not asset-processing [EXP] |
| Affected class | translucent brush polygons / light-effect surfaces; exact blend mode and flags to be identified |
| Kind | unknown; engine (blend translation) or RTGL1 (transparency handling) suspected |
| Severity | S2: conspicuous, recurring |
| Suspected root cause | [ASM] SE blend mode or translucency flag mistranslated to RTGL1, so the surface is lit and composited as a white volume. See [RD-017](research/RD-017-legacy-effects-reconstruction.md) H1 |
| Confirmed root cause | not yet (POC-80). **R1 [SRC] pointers for FXT:** `RT_GetPassThroughType` maps every `BPOF_TRANSLUCENT` brush polygon to `RG_GEOMETRY_PASS_THROUGH_TYPE_ALPHA_TESTED` (`Engine/Raytracing/RTBrushes.cpp:116-122`), `RT_ShouldBeRasterized` returns false for brushes (`:82-86`), and `IGNORE_BRUSH_COLOR` (`:143`, `:283-287`) drops the polygon colour; so a translucent brush is traced as a lit, alpha-tested opaque surface. R1 regression checkpoint `tse-vol-2_4m1` (light shafts) |
| Proposed universal correction | correct blend translation → semantic classification from flags/entity class (ADR-0016) → depth-correct compositing pass → optional volumetric replacement / HDR emissive with bloom |
| Regression test | light-volume checkpoints (P3-4) and transparent-material checkpoints (P3-7) |
| Performance implications | compositing pass cost to be measured; volumetrics configurable |
| Owner track / POC | FXT (L3), POC-80, POC-81 |
| Status | **verified** (2026-11-28, INT, [EXP-028](experiments/EXP-028-preview3-integration.md)): `tse-vol-2_4m1` on the candidate shows no white or grey boxes (FXT `srt_iTranslucentBrushMode`, `srt_iEffectModelShading`); the shafts are faint under auto exposure. P3-4 coverage (≥ 4 scenes on ≥ 2 levels per campaign) and the lead's review are still open |
| Links | — |

### RDF-003: Lightning looks like an outlined flashing texture

| Field | Value |
|---|---|
| ID | RDF-003 |
| Reported | 2026-11-28, owner manual test of 0.1.0-preview2 |
| Reproduction | A level with lightning strikes in the preview2 set; observe the strike. Fixed animation checkpoints to be defined in POC-90 |
| Campaign | TSE observed [ASM]; TFE to check |
| Renderer | unknown: to be isolated across the 7 configurations |
| Affected class | lightning effect (effect entity and its additive/alpha material) |
| Kind | unknown: asset-processing, renderer or both |
| Severity | S2: conspicuous effect in the presentation levels |
| Suspected root cause | [ASM] RGB in zero-alpha texels or halos from enhancement made visible by additive blending/filtering, and/or missing emissive treatment in RT. See RD-017 H2, H3 |
| Confirmed root cause | not yet (POC-82). Update 2026-11-28 (A3 via lead): **renderer side, not assets.** The texture is the original one and only looks right with additive blending; in RT, the tuning texture class `alpha_test_particles` (`Engine/Raytracing/CustomInfo.cpp:228`, checked at `:862`) forces alpha test on it. FXT owns the fix |
| Proposed universal correction | generic effect semantics (POC-83) and alpha-aware effect-texture recipes with fallback (POC-85); no lightning-only workaround before the class check |
| Regression test | lightning checkpoints in C1..C7 + corrected RT (P3-5); alpha metrics (P3-6) |
| Performance implications | RT emissive path cost to be measured |
| Owner track / POC | FXT (FX1) with A3, POC-82, POC-83, POC-85 |
| Status | **verified** (2026-11-28, INT, [EXP-028](experiments/EXP-028-preview3-integration.md)): TSE `1_0_InTheLastEpisode` storm on the candidate with `srt_bRasterGammaBlend` 1 and 0: bolts drawn as blended additive lines, no outlined texture (FXT `srt_iAdditiveEffectMode`); the lead's P3-5 review of all configurations is pending |
| Links | — |

### RDF-004: Sky streaks in TSE 1_1_Palenque RT

| Field | Value |
|---|---|
| ID | RDF-004 |
| Reported | 2026-11-28, preview2 release notes (known issue) |
| Reproduction | TSE `1_1_Palenque`, RT, level start (player under water): the sky seen **through the water surface** shows white/blue diagonal bands; checkpoint `tse-sky-1_1m0` |
| Campaign | TSE |
| Renderer | RT; visible with original and enhanced textures |
| Affected class | sky (RT sky type / background geometry) |
| Kind | engine (not the textures: classic textures show it too) |
| Severity | S3 |
| Suspected root cause | [ASM] RT sky handling (sky type or background-geometry tuning) for this world; possibly related to RDF-009. **R1 (2026-11-28):** same spot as RDF-009; the streaks are in the refracted sky. Refracted/reflected rays that miss geometry sample RTGL1's sky **cubemap**, which the engine creates at `rasterizedSkyCubemapSize = 256` per face (`Engine/Raytracing/SSRT.cpp:360`) and fills by rasterizing the background brushes per material layer with `DEPTH_TEST|DEPTH_WRITE` also for blended layers (`SceneBrushes.cpp:203-210`; RTGL1 `Rasterizer::DrawSkyToCubemap`). H1: low cubemap resolution stretched over a refracted, magnified view; H2: blended cloud layers writing depth make layer order matter in the cubemap. Primary-ray sky (drawn to the albedo buffer at screen resolution) is not affected in the outdoor checkpoints [EXP pending] |
| Confirmed root cause | not yet: needs an A/B build (cubemap 1024; blended sky layers without depth write) |
| Proposed universal correction | if H1: cubemap size as a quality setting (e.g. 512/1024); if H2: depth write off for blended sky layers (raster parity). Both generic |
| Regression test | sky checkpoint in `1_1_Palenque` (POC-89) |
| Performance implications | none expected |
| Owner track / POC | **R1 proposal: engine-other (RT sky), lead to assign**; FXT if H2 (blend/depth state). POC-89 |
| Status | investigating (2026-11-28, R1) |
| Links | [EXP-018](experiments/EXP-018-rt-tse.md), [EXP-025](experiments/EXP-025-rendering-audit.md) |

### RDF-005: Chainsaw first-person particles not drawn in RT

| Field | Value |
|---|---|
| ID | RDF-005 |
| Reported | 2026-11-28, preview2 release notes (known issue) |
| Reproduction | TSE, RT, fire the chainsaw in first person |
| Campaign | TSE (TFE to check) |
| Renderer | RT |
| Affected class | first-person weapon particles |
| Kind | engine (RT particle path) |
| Severity | S3 |
| Suspected root cause | [ASM] side effect of `c1537cfd` (no RT particle building outside the RT particle pass, which fixed a null-scene crash with these particles). See RD-017 H5 |
| Confirmed root cause | not yet (POC-84) |
| Proposed universal correction | route first-person particles into the RT particle pass with a valid scene, without reintroducing the crash |
| Regression test | first-person weapon particle checkpoint; crash regression on `1_2_Palenque` |
| Performance implications | small (a few dynamic particles per frame) [ASM] |
| Owner track / POC | FXP (FX2), POC-84 |
| Status | **verified** (2026-11-28, INT, [EXP-028](experiments/EXP-028-preview3-integration.md)): TSE `1_2_Palenque` RT, chainsaw fired in first person: particles drawn, no crash (FXP `srt_bParticlesFirstPerson`) |
| Links | [EXP-017](experiments/EXP-017-engine-integration.md) |

### RDF-006: SE1 fog and haze not shown in RT

| Field | Value |
|---|---|
| ID | RDF-006 |
| Reported | 2026-11-28, preview2 release notes (known issue) |
| Reproduction | TSE levels with sector fog or haze, RT on, compare with Vulkan raster. R1 checkpoint `tse-haze-3_3m5` (TSE `3_3_CorridorOfDeath`): the yellow-green distance haze of raster is absent in RT |
| Campaign | TSE; TFE to check (Serious-Engine-RT disables haze on several TFE worlds) |
| Renderer | RT |
| Affected class | sector fog and haze |
| Kind | engine (RT layer) |
| Severity | S2: atmospheric intent lost in many TSE areas |
| Suspected root cause | [SRC] EXP-018 A1: RT haze darkened everything beyond ~20 m, so preview2 sets RT haze off by default; SE1 fog is not translated into an RT medium |
| Confirmed root cause | **[SRC] (R1): the RT layer renders no SE1 fog or haze at all.** The only consumer is a boolean "camera is in a fog/haze sector": `RT_CheckViewerInHaze` (`Engine/Raytracing/RTModelCulling.cpp:269-300`) calls `GetHaze`/`GetFog` into dummy `CHazeParameters`/`CFogParameters` that are discarded and sets `Scene::SetCameraIsInHaze`; `SSRT.cpp:652` then sets `typeOfMediaAroundCamera = RG_MEDIA_TYPE_WATER` (water extinction from `srt_vWaterExtinction` x `srt_fWaterDensityMultiplier`, not the sector's colour or distances). That is the blue cast / far darkening of EXP-018 A1. Haze (`hp_colColor`, `hp_fNear`, `hp_fFar`, `hp_fDensity`) and fog (`fp_colColor`, `fp_fH0..H3`, `fp_fFar`, `fp_fDensity`, `fp_vFogDir`) never reach RTGL1; `RTLights.cpp:647` keeps `fFogHazeFade = 1`. RTGL1 in this tree has no fog/volumetric parameter (`RTGL1.h:1054`: media VACUUM/WATER/GLASS only). TFE uses the same code [SRC]; RT vs raster captures in EXP-025 |
| Proposed universal correction | (1) RTGL1 (generic, upstreamable): a cheap analytic distance + height fog term applied to primary-ray depth in compositing (colour, near/far or density, height band, direction), sky = far; (2) engine: per camera sector translate `CHazeParameters`/`CFogParameters` into it the way raster's `CRenderer::SetupFogAndHaze` does; (3) stop mapping haze to `RG_MEDIA_TYPE_WATER`. Behind a cvar; default on only after A/B (RD-016 Q11, RD-017 §6) |
| Regression test | R1 scene set fog/haze checkpoints (EXP-025 §3: `tse-fog-*`, `tfe-fog-*`); RT vs `vk-orig` far-field luma; far-field brightness check of EXP-018 A1 must not regress |
| Performance implications | analytic fog: one term per pixel, < 0.1 ms at 1440p [ASM]; volumetrics not needed for parity |
| Owner track / POC | FXT (lead decision 2026-11-28); RTGL1 change coordinated by the lead, LIGHT consulted for exposure. POC-80/POC-83 |
| Status | root-caused (2026-11-28, R1) |
| Links | [EXP-018](experiments/EXP-018-rt-tse.md), [EXP-025](experiments/EXP-025-rendering-audit.md) |

### RDF-007: Engine screenshots grey in Vulkan

| Field | Value |
|---|---|
| ID | RDF-007 |
| Reported | 2026-11-28, preview2 release notes (known issue); also EXP-011 issue 8 |
| Reproduction | Vulkan raster, take an engine screenshot |
| Campaign | TFE, TSE |
| Renderer | Vulkan raster and RT |
| Affected class | screen grab / read-back (engine screenshots, and every other `CDrawPort::GrabScreen` user, e.g. save-game and demo thumbnails) |
| Kind | engine |
| Severity | S4 for players; it blocks in-engine captures for the comparison harness (POC-90) and the quality guard (POC-45) |
| Suspected root cause | [ASM] the Vulkan back-end's screen grab does not read back the presented image |
| Confirmed root cause | **[SRC] (R1): not implemented.** `CDrawPort::GrabScreen` (`Engine/Graphics/DrawPort.cpp:1188-1291`) fills the buffer with `memset(..., 128, ...)` (uniform grey) and only OpenGL (`pglReadPixels`) and D3D overwrite it; the `GAT_VK` and `GAT_RT` branches (`:1277-1289`) only print "not implemented" in debug builds |
| Proposed universal correction | Vulkan: copy the last presented swapchain image (or the final colour target) to a host-visible buffer after the frame fence (`vkCmdCopyImageToBuffer`, BGRA->RGB); RT: RTGL1 has no read-back API in this tree, so either an RTGL1 "copy final image" entry point or a grab before present in the RT drawport |
| Regression test | screenshot of a known frame matches an external capture within the quality guard |
| Performance implications | none in normal play |
| Owner track / POC | engine-other (lead decision 2026-11-28), track to be assigned by the lead (Vulkan back-end; not on the M0.1 critical path). The R1 harness does not need it: it captures the window with `PrintWindow`, which works in all 7 configurations. POC-45 |
| Status | root-caused (2026-11-28, R1) |
| Links | — |

### RDF-008: RT options listed in the Vulkan rendering-options menu

| Field | Value |
|---|---|
| ID | RDF-008 |
| Reported | 2026-11-28, VS-E status (lead-accepted known issue) |
| Reproduction | Vulkan mode, Options → Video → Rendering options |
| Campaign | TFE, TSE |
| Renderer | Vulkan raster; OpenGL [ASM] |
| Affected class | menu (rendering options) |
| Kind | engine (menu configuration include) |
| Severity | S4 |
| Suspected root cause | [SRC] EXP-017: the RT options are included unconditionally into the rendering-options menu and only shown disabled outside RT |
| Confirmed root cause | partly (mechanism known) |
| Proposed universal correction | hide renderer-specific options when that renderer is not active |
| Regression test | menu test list: options per renderer |
| Performance implications | none |
| Owner track / POC | UI1, POC-87 |
| Status | triaged (2026-11-28) |
| Links | [EXP-017](experiments/EXP-017-engine-integration.md) |

### RDF-009: Sky instead of distant hillside in TSE 1_1_Palenque RT

| Field | Value |
|---|---|
| ID | RDF-009 |
| Reported | 2026-11-28, EXP-018 R3 (first observed TSE RT tuning artefact) |
| Reproduction | TSE `1_1_Palenque`, RT, look toward the distant hillside and trees that raster draws |
| Campaign | TSE |
| Renderer | RT |
| Affected class | background geometry / World Base handling |
| Kind | engine (RT layer) |
| Severity | S3 |
| Suspected root cause | [ASM] background geometry or World Base handling that Serious-Engine-RT solved per TFE level; TSE has only generic defaults |
| Confirmed root cause | **[EXP] EXP-018 "Correction to R3": not a defect.** At the level start the player is under water; raster draws the scene above the surface without refraction, RT refracts through the water surface and shows sky. R1 re-check in EXP-025 (spawn view, `vk-orig` vs `rt-orig`) |
| Proposed universal correction | none (physically correct RT behaviour) |
| Regression test | distant-view checkpoint in `1_1_Palenque` |
| Performance implications | none expected |
| Owner track / POC | none |
| Status | **wont-fix** (lead decision 2026-11-28): intended behaviour. Evidence: [EXP] EXP-018 R3 correction — bubbles in both raster and RT prove the camera is under water at the start; raster draws the above-water scene without refraction, RT refracts through the water surface (Snell's law), so sky and hanging plants appear where raster shows the hillside. The real defects at this spot are RDF-004 (streaks in the refracted sky) and RDF-010 (no water medium) |
| Links | [EXP-018](experiments/EXP-018-rt-tse.md), [EXP-025](experiments/EXP-025-rendering-audit.md) |

### RDF-010: Under water looks like open air in TSE RT (no water medium)

| Field | Value |
|---|---|
| ID | RDF-010 |
| Reported | 2026-11-28, R1 (EXP-025), from preview2 captures of the `1_1_Palenque` start |
| Reproduction | TSE `1_1_Palenque` level start (player under water), RT vs Vulkan raster; checkpoint `tse-sky-1_1m0`. TFE check: `tfe-water-09m5` |
| Campaign | TSE (TFE to compare: TFE tables keep haze on per world) |
| Renderer | RT; original and enhanced |
| Affected class | camera inside a water/fog sector (SE1 sector fog/haze used as under-water tint) |
| Kind | engine (RT layer) |
| Severity | S3: under-water areas lose their tint and read as air; refraction shows a bright, streaky sky (RDF-004) |
| Suspected root cause | [SRC] consequence of RDF-006: the RT layer only knows "camera in fog/haze sector" → `RG_MEDIA_TYPE_WATER`, and `CustomInfo::CanHazeBeApplied` (`Engine/Raytracing/CustomInfo.cpp:943-947`) returns the tuning `haze` flag, which preview2 sets to 0 for all TSE worlds (EXP-018 A1). So with haze off the camera is in vacuum even under water. Water sectors and haze sectors are not distinguished |
| Confirmed root cause | [SRC] mechanism confirmed; [EXP] raster/RT capture pair at the `1_1` start (EXP-025 §4) |
| Proposed universal correction | part of the RDF-006 fix: classify the camera sector from SE1 data (fog/haze parameters plus the water content type of the sector or the water brush) instead of one boolean; map real water to `RG_MEDIA_TYPE_WATER` with the sector's fog colour as extinction tint, and plain haze to the new fog term; no per-world `haze` switch |
| Regression test | `tse-sky-1_1m0` (RT tint vs raster), `tfe-water-09m5`; EXP-018 A1 far-field check must not regress |
| Performance implications | none (media type is already supported by RTGL1) |
| Owner track / POC | FXT (lead decision 2026-11-28), together with RDF-006 |
| Status | fix-in-progress (2026-11-28, INT, [EXP-028](experiments/EXP-028-preview3-integration.md)): FOG's `srt_iUnderwaterMediumMode` is in the candidate with default 0. Lead-requested A/B with mode 1 and `water_density_multiplier` 0.2: TSE `tse-sky-1_1m0` moves closer to Vulkan (luma 43.4 vs 66.4 at mode 0, Vulkan 31.7), TFE `tfe-water-09m5` moves away (81.6 vs 58.9, Vulkan 29.9); default left at 0 |
| Links | [EXP-018](experiments/EXP-018-rt-tse.md), [EXP-025](experiments/EXP-025-rendering-audit.md) |

### RDF-011: First-person weapon framed differently in RT (weapon FOV ignored)

| Field | Value |
|---|---|
| ID | RDF-011 |
| Reported | 2026-11-28, R1 (EXP-025) |
| Reproduction | any level, RT vs raster with the same frozen frame; e.g. `tse-out-1_3m10`, `tse-corr-2_1m3` |
| Campaign | TFE, TSE |
| Renderer | RT; original and enhanced |
| Affected class | first-person weapon models (`CPlayerWeapons`, `RMF_WEAPON`) |
| Kind | engine (RT layer) |
| Severity | S2: visible in every RT frame; the weapon is smaller, more centred and at a different angle than in raster/the original |
| Suspected root cause | — |
| Confirmed root cause | **[SRC]** raster draws the weapon with its own projection: `FOVL() = wpn_fFOV[weapon] * _fWeaponFOVAdjuster`, clip and depth range (`EntitiesMP/PlayerWeapons.es:1043-1053`). In RT, `CModelObject::SetupModelRendering` fills `CFirstPersonModelInfo.fovH` from that projection (`Engine/Models/RenderModel.cpp:483-494`), but `SSRTMain/Scene::ProcessFirstPersonModel` (`Raytracing/SSRT.cpp:481`, `Scene.cpp:474-476`) never uses `fovH`; the weapon is placed in camera space and rendered through the **world** projection (`plr_fFOV`). Same code in TFE (`Entities/PlayerWeapons.es`) |
| Proposed universal correction | apply the weapon projection: either scale the first-person geometry in view space by `tan(worldFOV/2) / tan(weaponFOV/2)` (x/y) before upload, or give RTGL1 a first-person projection (RTGL1 already has a first-person visibility class). Keep the first-person depth range so the weapon does not clip into walls |
| Regression test | weapon silhouette overlap RT vs `vk-orig` on `tse-out-1_3m10` and `tfe-out-06m2` (frozen frame) |
| Performance implications | none |
| Owner track / POC | WPN (lead decision 2026-11-28), POC-96, together with RDF-014/016 |
| Status | **verified** (2026-11-28, INT, [EXP-028](experiments/EXP-028-preview3-integration.md)): `tfe-out-06m2` corrected RT draws the weapon with the same framing as Vulkan raster (WPN `gfx_iViewmodelFOVMode`, `srt_bViewmodelProjection`) |
| Links | [EXP-025](experiments/EXP-025-rendering-audit.md) |

### RDF-012: Lens flares and light coronas missing in Vulkan raster

| Field | Value |
|---|---|
| ID | RDF-012 |
| Reported | 2026-11-28, R1 (EXP-025) |
| Reproduction | same frozen frame in OpenGL and Vulkan: sun flare in `tse-out-1_3m10`, torch corona in `tse-corr-2_1m3`; present in OpenGL, absent in Classic-VK reference and SSTRE Vulkan |
| Campaign | TSE (TFE to check) |
| Renderer | Vulkan raster (Classic-VK and SSTRE alike); RT skips raster flares by design (`DrawPort.cpp:1323`, RT has `srt_bLensFlares`) |
| Affected class | light-source lens flares (`CLensFlareType`), visibility via depth point checks |
| Kind | engine (Vulkan back-end), inherited from Classic-VK; not an SSTRE regression |
| Severity | S3: sun and torch glare is part of the original look |
| Suspected root cause | [ASM] the Vulkan branch of `UpdateDepthPointsVisibility` (`Engine/Graphics/DepthCheck.cpp:199+`, occlusion queries) reports flare points as hidden (query timing or depth-range mismatch), or `gfx_iLensFlareQuality` differs per API. [EXP] Forcing `gfx_iLensFlareQuality=3` in the Vulkan run gives the identical frame (luma 111.6, no flare), so the setting is not the cause; the depth-point visibility path remains the suspect |
| Confirmed root cause | not yet |
| Proposed universal correction | fix the Vulkan depth-point visibility path (read the depth value or use the query result of the previous frame consistently) |
| Regression test | `tse-out-1_3m10`, `tse-corr-2_1m3`: flare pixels present in `vk-orig` like in `gl-orig` |
| Performance implications | negligible |
| Owner track / POC | FXT (lead decision 2026-11-28): flares are an effect class. Pre-existing Classic-VK defect, S3, not a Preview3 blocker |
| Status | triaged (2026-11-28) |
| Links | [EXP-025](experiments/EXP-025-rendering-audit.md) |

### RDF-013: Sunlit outdoor scenes brighter and flatter in RT than in raster

| Field | Value |
|---|---|
| ID | RDF-013 |
| Reported | 2026-11-28, R1 (EXP-025) |
| Reproduction | `tse-out-1_3m10`: mean luma raster 111.6, RT 141.9 (orig) / 136.5 (enh); paving looks washed out, contact darkening from shadowmaps missing. `tse-snow-3_2m1`: raster 98.4, RT 161.7 (snow near clipping) |
| Campaign | TSE (TFE to check on `tfe-out-06m2`) |
| Renderer | RT |
| Affected class | sun-lit brush surfaces; exposure/tonemapping |
| Kind | engine (RT layer: sun intensity / exposure defaults for untuned worlds) |
| Severity | S3 |
| Suspected root cause | [ASM] generic TSE defaults `srt_fSunIntensity = 4` and auto exposure with `min log luminance = -4` (`CustomInfo.cpp:130-134`) are not calibrated against the original's sector light; the dark-interior side of the same calibration is RDF-001 |
| Confirmed root cause | not yet |
| Proposed universal correction | calibrate sun/sky intensity and exposure from SE1 data (directional light colour, sector ambient) as part of RD-016; verify with `-FixedExposure` A/B |
| Regression test | outdoor checkpoints: RT luma within ±15 % of `cvk` at fixed exposure |
| Performance implications | none |
| Owner track / POC | LIGHT (RD-016) (lead decision 2026-11-28), POC-76 |
| Status | triaged (2026-11-28) |
| Links | [EXP-025](experiments/EXP-025-rendering-audit.md) |

### RDF-014: Weapon viewmodel clips into walls, layers not separated, framing too zoomed out

| Field | Value |
|---|---|
| ID | RDF-014 |
| Reported | 2026-11-28, owner issue #28 (relayed by the lead) |
| Reproduction | walk up to a wall with a first-person weapon; compare weapon framing with the original (arm ends and stocks visible) |
| Campaign | to be established (TFE, TSE [ASM]) |
| Renderer | to be established; RT framing differs additionally, see RDF-011 |
| Affected class | first-person weapon models (`CPlayerWeapons`, `RMF_WEAPON`), viewmodel projection and depth range |
| Kind | engine |
| Severity | S2: visible in normal play all the time |
| Suspected root cause | under investigation (WPN). R1 note: raster uses a separate weapon projection (`wpn_fFOV` × `_fWeaponFOVAdjuster`, depth range 0–0.1, `EntitiesMP/PlayerWeapons.es:1043-1053`); RT ignores it (RDF-011, [SRC]); `_fWeaponFOVAdjuster` comes from the aspect adjusters (see RDF-016) |
| Confirmed root cause | not yet |
| Proposed universal correction | to be determined by WPN; one weapon projection per aspect ratio for all renderers |
| Regression test | R1 checkpoints with a weapon near a wall (to be added) plus `tse-out-1_3m10`, `tfe-out-06m2` |
| Performance implications | none expected |
| Owner track / POC | WPN, POC-96 |
| Status | **fixed in 0.1.0-preview4 / 4.1 (viewmodel fit); owner accepted 2026-11-30 (#58), issue #28 closed** (was pending retest 2026-11-29). Preview3 (`m01/integration`, [EXP-028](experiments/EXP-028-preview3-integration.md)) fixed the framing (as RDF-011) but not the RT clipping: owner #28 not accepted, the RT weapon intersects walls at oblique angles (EXP-026b). Preview4 (`m01/preview4`) adds `srt_iViewmodelFit` (default 1): the traced weapon is kept inside `srt_fViewmodelSafeRadius` 0.35 m of the eye, image unchanged. Not covered: enemies/doors closer than the radius (RT first-person layer, EXP-026b phase 2, not in Preview4). |
| Links | RDF-011, RDF-016 |

### RDF-015: TSE chainsaw model shows graphical glitches

| Field | Value |
|---|---|
| ID | RDF-015 |
| Reported | 2026-11-28, owner issue #31 (relayed by the lead) |
| Reproduction | TSE, select the chainsaw; exact symptoms not yet established |
| Campaign | TSE |
| Renderer | to be established |
| Affected class | first-person chainsaw weapon model (not its particles: those are RDF-005, FXP) |
| Kind | unknown |
| Severity | S3 (provisional, until the symptoms are known) |
| Suspected root cause | not yet |
| Confirmed root cause | not yet |
| Proposed universal correction | to be determined |
| Regression test | chainsaw first-person checkpoint (to be defined by WPN; harness `-Extra` can select the weapon) |
| Performance implications | unknown |
| Owner track / POC | WPN, POC-97 |
| Status | **fixed in 0.1.0-preview4 / 4.1 (viewmodel fit); owner accepted 2026-11-30 (#58), issue #31 closed** (was pending retest 2026-11-29). Preview3 ([EXP-028](experiments/EXP-028-preview3-integration.md)): no black bar in RT (WPN `srt_bWeaponNormalsOriented`). Preview4: the chainsaw blade no longer disappears into walls in RT (`srt_iViewmodelFit` 1, EXP-026b). |
| Links | RDF-005 (distinct) |

### RDF-016: Ultrawide aspect ratios match no aspect adjuster window

| Field | Value |
|---|---|
| ID | RDF-016 |
| Reported | 2026-11-28, UI1 [SRC] (relayed by the lead) |
| Reproduction | 3440×1440 (2.389) or 2560×1080 (2.370), any level |
| Campaign | TFE, TSE |
| Renderer | all |
| Affected class | aspect-dependent in-game FOV and HUD adjusters |
| Kind | engine |
| Severity | S2 on ultrawide displays (wrong FOV and HUD values); none at 16:9/16:10 |
| Suspected root cause | — |
| Confirmed root cause | [SRC] (UI1) `SetAdjusters` (`SeriousSam/SeriousSam.cpp:573`) matches exact aspect windows only; the 21:9 window is 2.32–2.34, so 2.37 and 2.389 fall back to the defaults |
| Proposed universal correction | derive the adjusters continuously from the aspect ratio (Hor+), or use nearest-window matching, for any aspect ratio |
| Regression test | UI1 resolution list (POC-87) at 3440×1440 and 2560×1080; FOV/HUD values logged |
| Performance implications | none |
| Owner track / POC | WPN (lead decision 2026-11-28), POC-96, together with RDF-011/014 |
| Status | root-caused (2026-11-28, UI1) |
| Links | RDF-014, RDF-017, [EXP-024](experiments/EXP-024-responsive-menu.md) |

### RDF-017: HUD scales by width only and is about 1.34× too large on ultrawide

| Field | Value |
|---|---|
| ID | RDF-017 |
| Reported | 2026-11-28, UI1 [SRC] (relayed by the lead) |
| Reproduction | ultrawide resolution (e.g. 3440×1440), in-game HUD |
| Campaign | TFE, TSE |
| Renderer | all |
| Affected class | in-game HUD layout |
| Kind | engine |
| Severity | S3 |
| Suspected root cause | — |
| Confirmed root cause | [SRC] (UI1) the HUD scale factor is computed from the width only |
| Proposed universal correction | scale by min(width/640, height/480) (or height) with safe-area anchoring, ADR-0017 |
| Regression test | UI1 resolution list (POC-87) |
| Performance implications | none |
| Owner track / POC | UI1 follow-up (lead decision 2026-11-28), POC-87 |
| Status | root-caused (2026-11-28, UI1) |
| Links | RDF-016, [EXP-024](experiments/EXP-024-responsive-menu.md) |

### RDF-018: Console last-lines overlap the corner logo in the menu at 1440p

| Field | Value |
|---|---|
| ID | RDF-018 |
| Reported | 2026-11-28, UI1b (relayed by the lead) |
| Reproduction | 2560×1440, main menu with console last-lines shown |
| Campaign | to check both (TFE, TSE [ASM]) |
| Renderer | all [ASM] |
| Affected class | menu / console overlay layout |
| Kind | engine (menu/console) |
| Severity | S4 |
| Suspected root cause | [ASM] the console last-lines and the menu corner logo are positioned independently, with no shared layout |
| Confirmed root cause | not yet |
| Proposed universal correction | lay out the console last-lines inside a menu safe area that excludes the logo (ADR-0017) |
| Regression test | UI1 resolution list (POC-87) at 2560×1440 |
| Performance implications | none |
| Owner track / POC | UI1 follow-up, POC-87 |
| Status | triaged (2026-11-28) |
| Links | [EXP-024](experiments/EXP-024-responsive-menu.md) |

### RDF-019: TFE weapon shows a magenta/cyan checker texture in RT (test override shipped in preview2)

| Field | Value |
|---|---|
| ID | RDF-019 |
| Reported | 2026-11-28, R1 research sweep (EXP-025) |
| Reproduction | TFE, RT, tommygun selected; checkpoints `tfe-out-06m2`, `tfe-hall-06m5`, `tfe-water-09m5` |
| Campaign | TFE |
| Renderer | RT only (raster does not use the KTX2 overrides); present in both the enhanced and the Classic preview2 TFE runtimes |
| Affected class | first-person weapon material (RT texture override set: albedo, normal, roughness/metal/emission) |
| Kind | **asset-processing / packaging** (not engine) |
| Severity | S2: the default TFE weapon looks broken in every RT frame of the preview build |
| Suspected root cause | — |
| Confirmed root cause | [EXP] the preview2 TFE runtimes contain three synthetic test override files for one weapon, created for the EXP-009 RT tests on 2026-11-27. They are byte-identical to the files E5 quarantined, and the same files are in the VS-A runtime templates that the preview was assembled from. File names and hashes are kept in R1's local notes (GATE-05) |
| Proposed universal correction | remove the test overrides from the VS-A runtime templates and the packaging input; add a packaging gate that rejects any override file that the slice manifest did not produce (a manifest diff) |
| Regression test | `tfe-out-06m2` `rt-enh` and `rt-orig`: weapon without checker pattern; packaging manifest check |
| Performance implications | none |
| Owner track / POC | Integration (POC-92, lead decision); the packaging check goes into the preview3 assembly script |
| Status | **verified** (2026-11-28, INT, [EXP-028](experiments/EXP-028-preview3-integration.md)): the Preview3 assembly rebuilds `OverridenTextures` and refuses every file that the slice package manifests did not produce (negative test with the EXP-009 file: refused); `tfe-out-06m2` RT shows the weapon without the checker pattern. Preview2 stays unchanged as the reference |
| Links | [EXP-025](experiments/EXP-025-rendering-audit.md), [EXP-009](experiments/EXP-009-rt-transplant-spike.md) |

### RDF-020: Flashlight hint shown in TFE RT although TFE has no flashlight binding

| Field | Value |
|---|---|
| ID | RDF-020 |
| Reported | 2026-11-28, R1 research sweep (EXP-025) |
| Reproduction | TFE, RT, a dark area (`tfe-corr-03m8`, `tfe-room-04m6`, `tfe-water-09m5`): the centre of the screen shows "Press a Flashlight button to toggle it" |
| Campaign | TFE |
| Renderer | RT |
| Affected class | HUD hint (RT flashlight tutorial) |
| Kind | engine |
| Severity | S3: misleading prompt, because TFE has no flashlight control (preview2 known issue) |
| Suspected root cause | [ASM] the RT flashlight tutorial hint (`srt_bFlashlightEnableTutorial`, `hud_bShowFlashlightHint`) is enabled in TFE although TFE has no Flashlight control |
| Confirmed root cause | not yet |
| Proposed universal correction | show the hint only if a control is bound to the flashlight action; add the TFE binding (the TSE `40416ad4` approach) |
| Regression test | `tfe-corr-03m8` `rt-enh`: no hint without a binding |
| Performance implications | none |
| Owner track / POC | engine-other (lead decision 2026-11-28) |
| Status | triaged (2026-11-28) |
| Links | [EXP-025](experiments/EXP-025-rendering-audit.md) |

### RDF-021: Blue light-beam effect at the end of the TSE 3_3 corridor missing in RT

| Field | Value |
|---|---|
| ID | RDF-021 |
| Reported | 2026-11-28, R1 research sweep (EXP-025) |
| Reproduction | TSE `3_3_CorridorOfDeath`, marker 5 (`tse-haze-3_3m5`): raster (Classic-VK, SSTRE Vulkan) shows a bright blue light cone above the far gate; RT orig and enh show nothing there |
| Campaign | TSE |
| Renderer | RT; original and enhanced alike, so not asset-processing |
| Affected class | translucent/additive light-beam effect (exact entity/blend class to be identified by FXT) |
| Kind | engine (RT layer) |
| Severity | S3: one prominent landmark effect; same family as RDF-002 (light volumes) |
| Suspected root cause | [ASM] the beam is an additive translucent model or brush. In RT, additive models are rasterized (`RT_ShouldBeRasterized`, `Engine/Raytracing/RTModels.cpp:70-88`), and translucent brushes are traced as alpha-tested opaque (`RTBrushes.cpp:116-122`). Either path can drop or hide it. Possibly culled by sector depth or angular size (`RTModelCulling.cpp:113-127`, `:234`), because it is far away |
| Confirmed root cause | not yet |
| Proposed universal correction | part of the RDF-002 blend/semantic classification (ADR-0016) |
| Regression test | `tse-haze-3_3m5` `rt-enh` vs `vk-enh`: beam visible |
| Performance implications | none expected |
| Owner track / POC | FXT (R1 proposal), POC-80 |
| Status | triaged (2026-11-28) |
| Links | RDF-002, [EXP-025](experiments/EXP-025-rendering-audit.md) |

### RDF-022: TSE 2_1 marker 1 renders black in RT

| Field | Value |
|---|---|
| ID | RDF-022 |
| Reported | 2026-11-28, FOGA comparison run, filed by INT ([EXP-028](experiments/EXP-028-preview3-integration.md)) |
| Reproduction | TSE `2_1_Ziggurrat`, coop marker 1, frozen frame (R1 harness): SSTRE Vulkan raster luma 36.1 with 27 % near-black pixels; RT (preview2 `rt-enh`) luma 0.9 with 99 % near-black; the FOGA build (`m01/foga`, without LIGHT's light conversion) is identical (0.9 / 99 %). Not yet checked on the Preview3 candidate with LIGHT's conversion |
| Campaign | TSE |
| Renderer | RT; Vulkan raster as intended |
| Affected class | world lighting at the level start (classes to be listed) |
| Kind | engine (RT layer) [ASM] |
| Severity | S2: a whole start area unplayably dark (same symptom as RDF-001) |
| Suspected root cause | [ASM] the same missing legacy light contributions as RDF-001; possibly related to the old low TSE `2_1` RT frame rate (15.8 FPS, RD-014), for example a light or geometry budget overflow in this level |
| Confirmed root cause | not yet |
| Proposed universal correction | as RDF-001 (no per-level lights) |
| Regression test | `tse-2_1m1` (to be added to the R1 scene set) `fix` vs `vk-enh`: P3-1 thresholds |
| Performance implications | to be measured together with the 2_1 frame-rate item |
| Owner track / POC | LIGHT, POC-76 |
| Status | new (2026-11-28) |
| Links | RDF-001, [EXP-028](experiments/EXP-028-preview3-integration.md) |

### RDF-023: RT too dark during the TFE 01 opening storm

| Field | Value |
|---|---|
| ID | RDF-023 |
| Reported | 2026-11-29/30, owner retest of Preview4 (0.1.0-preview4, 2026-11-29/30), relayed by the lead |
| Reproduction | TFE `01_Hatshepsut`, RT, with both SSTRE textures and Classic textures, during the level's opening storm. Vulkan and OpenGL are not affected in the same way. |
| Campaign | TFE |
| Renderer | RT |
| Symptoms | The RT image is far too dark during the storm: exposure too low, the player sees too little. The later change from a dark to a bright sky is the storm ending on its gameplay timer (expected behaviour, not a defect). |
| Scope | Both texture sets; RT only [ASM: other storm levels not yet checked]. |
| Kind | engine (RT layer) [ASM] |
| Severity | S2 |
| Suspected layer | [ASM] exposure adaptation or storm shading in the RT layer. |
| Confirmed root cause | not yet (observation only) |
| Owner track / POC | SKY, POC-127 |
| Status | fixed in 0.1.0-preview4.1 (`srt_iAnimatedBlendMode 1`), accepted by owner 2026-11-30 (#58) |
| Links | RDF-001, RDF-013, [#56](https://github.com/Handelsonderneming-S-D-Broekhoven/SSTRE/issues/56) (P3-2), LIGHT3 exposure mode (EXP-020c), FXT2 storm-shade hook (EXP-021b), EXP-031 (draft). Candidate blocker for Preview4.1 |

### RDF-024: RT sky trailing and ghosting in TFE 01

| Field | Value |
|---|---|
| ID | RDF-024 |
| Reported | 2026-11-29/30, owner retest of Preview4 (0.1.0-preview4, 2026-11-29/30), relayed by the lead |
| Reproduction | TFE `01_Hatshepsut`, RT; not seen in OpenGL or Vulkan (the owner checked both for the trailing). |
| Campaign | TFE |
| Renderer | RT |
| Symptoms | The sky trails or ghosts behind camera movement. |
| Scope | RT only. |
| Kind | engine (RT layer) [ASM] |
| Severity | S3 |
| Suspected layer | [ASM, unverified] temporal accumulation, denoiser or upscaler on sky pixels without valid motion vectors. |
| Confirmed root cause | not yet |
| Owner track / POC | SKY, POC-127 |
| Evidence 2026-11-30 | EXP-031 ([PR #95](https://github.com/Handelsonderneming-S-D-Broekhoven/SSTRE/pull/95)): the fix is the setting `srt_iSkyLayerOrder 1` in 0.1.0-preview4.1. RTGL1 upstream candidate (EXP-031): clear the sky albedo before the sky pass. |
| Status | fixed in 0.1.0-preview4.1 (`srt_iSkyLayerOrder 1`), accepted by owner 2026-11-30 (#58) |
| Links | RDF-023, RDF-029, EXP-031 |

### RDF-025: RT brightness flicker and pumping

| Field | Value |
|---|---|
| ID | RDF-025 |
| Reported | 2026-11-29/30, owner retest of Preview4 (0.1.0-preview4, 2026-11-29/30), relayed by the lead |
| Reproduction | RT, everywhere **including interiors** (owner clarification 2026-11-30), so not sky-related. The owner considers it understandable at this stage (secondary). |
| Campaign | TFE |
| Renderer | RT |
| Symptoms | Brightness flickers or pumps over time. |
| Scope | RT only [ASM]. |
| Kind | engine (RT layer) [ASM] |
| Severity | S3 |
| Suspected layer | [ASM] exposure adaptation. |
| Confirmed root cause | not yet |
| Owner acceptance 2026-11-30 | Remains open and documented (M0.1 LIGHT6 micro-flicker investigation, EXP-034). Acceptance of 0.1.0-preview4.1 is not evidence that this defect is resolved. |
| Evidence 2026-11-30 | EXP-033 ([PR #85](https://github.com/Handelsonderneming-S-D-Broekhoven/SSTRE/pull/85)) shows no brightness pumping with a static camera. The barrier fix is FPS-neutral and is not shown to fix the pumping. The motion cases (the owner's reproduction) are blocked by input injection and remain untested. |
| Evidence 2026-11-30 (EXP-034) | Exposure is ruled out. The main measured effect is an interior settle after movement (RTGL1 temporal accumulation suspected). Rare single-frame events while turning were seen and did not reproduce. This is not yet shown to match the owner's observation (owner question DEC-20261130-07 is open). The RTGL1 histogram barrier correctness fix in Preview4.1 is not an RDF-025 fix. |
| Owner track / POC | LIGHT5, POC-131 (moved from SKY on 2026-11-30) |
| Status | open (2026-11-30); not a Preview4.1 blocker |
| Links | RDF-023, EXP-020c, EXP-033, EXP-034 ([PR #97](https://github.com/Handelsonderneming-S-D-Broekhoven/SSTRE/pull/97)) |

### RDF-026: Loading a savegame crashes

| Field | Value |
|---|---|
| ID | RDF-026 |
| Reported | 2026-11-29/30, owner retest of Preview4 (0.1.0-preview4, 2026-11-29/30), relayed by the lead |
| Reproduction | TSE-Classic RT, level `1_1_Palenque`, right after the "Loaded game" message. Saving works. |
| Campaign | TSE (TFE to check) |
| Renderer | RT; other launchers to check |
| Symptoms | Access violation in the engine module when a savegame is loaded. |
| Scope | Seen in TSE-Classic RT; other launchers and TFE not yet reproduced. |
| Kind | engine |
| Severity | S1 |
| Suspected layer | engine (savegame load path) [ASM]. |
| Confirmed root cause | Use-after-free of the RT translucent-brush cache (introduced with the FXT translucent-brush path) after a same-level quickload: the cached scene was kept across the load because the level name did not change, and `SceneBrushes::UploadRasterizedTranslucent` then touched freed brush and animation objects (crash in `CAnimObject::FrameInTime`). Fix: the scene is marked stale when the game stops and is rebuilt on the next `ProcessWorld` (SSRT, TFE and TSE). Verified by crash-dump stack and source; runtime repro with the shipped DLL, no crash with the fix. |
| Evidence 2026-11-30 | Runtime validation: with the DLL as shipped in Preview4 the crash reproduced in TSE RT and TSE-Classic RT; with the fix it did not. Vulkan is unaffected. TFE did not reproduce. Per-asset evidence stays local. |
| Owner track / POC | LOAD, POC-128 |
| Status | fixed in 0.1.0-preview4.1, accepted by owner 2026-11-30 (#58) |
| Links | Candidate blocker for Preview4.1. RDF-027 is the separate packaging cause of failed saving |

### RDF-027: Saving impossible as shipped: missing savegame subfolders

| Field | Value |
|---|---|
| ID | RDF-027 |
| Reported | 2026-11-29/30, owner retest of Preview4 (0.1.0-preview4, 2026-11-29/30), relayed by the lead |
| Reproduction | Preview3 and Preview4 as shipped: try to save a game. |
| Campaign | TFE, TSE |
| Renderer | all |
| Symptoms | Saving was impossible. The build assembly created an empty `SaveGame` folder without the `PlayerN\Quick`, `Network\Quick` and `SplitScreen\Quick` subfolders the engine needs, and the engine does not create them. |
| Scope | All launchers of Preview3 and Preview4. |
| Kind | packaging |
| Severity | S2 |
| Suspected layer | packaging (build assembly script). |
| Confirmed root cause | yes: missing subfolders. Hotfixed in the Preview4 folder (empty folders only) and fixed in the assembly script for Preview4.1. |
| Owner track / POC | LOAD (packaging), POC-130 |
| Status | fixed in 0.1.0-preview4.1 (assembly script), accepted by owner 2026-11-30 (#58) |
| Links | RDF-026, POC-130 |

### RDF-028: Foliage and cut-out planes look wrong

| Field | Value |
|---|---|
| ID | RDF-028 |
| Reported | 2026-11-29/30, owner retest of Preview4 (0.1.0-preview4, 2026-11-29/30), relayed by the lead |
| Reproduction | Plants, palms, grates and similar cut-out planes in the Preview4 build. |
| Campaign | to establish |
| Renderer | to establish |
| Symptoms | Cut-out planes look wrong. |
| Scope | Not yet established (renderers, campaigns, texture sets). |
| Kind | to establish (assets or RT layer) |
| Severity | S3 |
| Suspected layer | unknown. Either texture upscaling (alpha, mip alpha coverage, dilation, premultiplication) or RT rendering (alpha-test or any-hit, threshold, mip level). |
| Confirmed root cause | not yet |
| Decision 2026-11-30 | The owner approved fixes F2 and F3 for Preview4.1 (track FOL2). |
| Owner track / POC | FOL, FOL2, POC-129 |
| Decision 2026-11-30 (second) | DEC-20261130-05 = B: the colour-only ringing clamp F3 stays in 4.1; a conservative alpha-channel ringing correction goes to Preview5, with a pack rebuild and an A/B of cut-out coverage and performance. DEC-20261130-06 = A: F1 footprint-matched alpha-test LOD goes to Preview5 (track FOL3, POC-137), validated independently and together with the alpha correction. F5 thin-surface lighting stays planned for M2. |
| Evidence 2026-11-30 | EXP-032b ([PR #96](https://github.com/Handelsonderneming-S-D-Broekhoven/SSTRE/pull/96)): F2 (`srt_iAlphaTestMode 1`) and F3 (colour ringing clamp) are in 0.1.0-preview4.1 with a small visible gain. |
| Status | F2 + F3 in 0.1.0-preview4.1; accepted for this phase by owner 2026-11-30 (#58: vegetation is not a blocker for M0.1 or M1); remaining alpha-channel ringing and footprint-matched alpha-test LOD (F1): separate FOL3 track for Preview5 (POC-137); thin-surface lighting (F5): M2 |
| Links | POC-123, POC-137, EXP-032, EXP-032b |

### RDF-029: RT visible sky ignores the SE blending shade layer

| Field | Value |
|---|---|
| ID | RDF-029 |
| Reported | 2026-11-30, found by EXP-031 ([PR #95](https://github.com/Handelsonderneming-S-D-Broekhoven/SSTRE/pull/95)) |
| Reproduction | TFE `01_Hatshepsut`, RT, facing the open sky. |
| Campaign | TFE |
| Renderer | RT |
| Symptoms | The RT visible sky ignores the SE blending shade layer. The TFE 01 storm sky and cliffs look brighter in RT than in raster (mean grey 66 vs 46 facing the open sky). |
| Scope | RT only; other levels not yet checked [ASM]. |
| Kind | engine (RT layer, sky upload) |
| Severity | S3 minor |
| Suspected layer | the sky upload in the engine does not apply the shade layer. |
| Confirmed root cause | not yet; candidate fix is engine-side in the sky upload |
| Owner track / POC | SKY (follow-up), POC-127 |
| Status | open (2026-11-30); not a Preview4.1 blocker |
| Links | RDF-023, RDF-024, EXP-031 |
