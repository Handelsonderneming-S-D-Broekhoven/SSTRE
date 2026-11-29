# EXP-028: 0.1.0-preview3 candidate integration, build and release-stage acceptance (POC-92)

| | |
|---|---|
| Track | INT (Integration) |
| Stage | M0.1, **release** stage of the staged-testing policy (owner issue #26): the full matrix runs here |
| Work package | POC-92 Preview3 assembly, packaging, docs, acceptance |
| Register | RDF-001, 002, 003, 005, 010, 011, 014, 015, 019, new RDF-022 (status updates in [rendering-defects.md](../rendering-defects.md)) |
| Engine branch | SSTRE-Engine `m01/integration` @ `68e9385d` (tree `4d8af506`) from `sprint2/integration` @ `7eeed884` (local, not pushed); the RT acceptance was re-run at `68e9385d` (§5.8); raster results are reused from `f68cca28` (raster code unchanged) |
| RTGL1 | fork `m01/foga-rtgl1` @ `ae157d8` (= FXP `243b8ee` + copyright fix `df67d6b` + FOGA distance fog `ae157d8`), rebuilt by INT (local branch `m01/int-rtgl1`) |
| Patch series | SSTRE-Engine `feature/m01-series` @ `dc98613b` (from `feature/integrated-series` @ `2ef1cfec`): classic-vk 64 patches, rtgl1 10 patches; local |
| Date | 2026-11-28 |
| Status | partial: the final candidate `68e9385d` is built, assembled and passes the runtime, regression and packaging checks; P3-2 partial (owner decision #56), P3-3/P3-4/P3-10/P3-11 partly covered, P3-12 is E3's (open); see §6 |

## 1. Summary

- **26 commits from seven M0.1 tracks** are integrated on `m01/integration` (LIGHT 5, UI1 1, WPN 3, FXP 6, FXT 7, FOG 2, FOGA 2). Two textual conflicts: `RT_Particle_Flush` (FXT vs FXP, rule of EXP-022 A1) and the camera-sector checks in `Scene.*`/`RTModelCulling.cpp` (FOG vs FOGA, both kept). FXT2's storm scale and LIGHT's light conversion touch different paths of `RTLights.cpp` and compose. FOGA's `srt_iLegacyFogMode` stays default 0 (null fog parameters: RTGL1 behaviour unchanged); per-sector fog parity is deferred until after Preview3 (lead decision).
- **Two FXP commits carried build outputs** (48 generated sources and `Engine/Release` artifacts added by `0a85734c`, plus a changed `Engine.exp` in `2a0d050a`). They broke the clean Linux build (Windows paths and `io.h` in generated scanners). The integrated commits drop them; the commit messages say so. No source line changed.
- **Builds:** Windows Release x64 TFE and TSE exit 0, Linux clean container build rc 0 (20 binaries), RTGL1 rebuilt from `243b8ee` with byte-identical SPIR-V. A local `release-bin` with `manifest.json` and the build `G:\SSTRE-Builds\0.1.0-preview3` (local only, ADR-0006) are assembled.
- **RDF-019 packaging check:** the assembly rebuilds `OverridenTextures` from scratch and refuses any file that the slice package manifests did not produce. The negative test with the EXP-009 test file is refused.
- **Release-stage runs:** 12/12 launchers reach the menu; RT showcase starts pass with 0 RTGL1 errors; corrected RT fixes the black interiors (RDF-001) and the white light boxes (RDF-002), lightning is blended (RDF-003), the weapon framing matches raster (RDF-011), the chainsaw renders (RDF-005, RDF-015). Validation-layer error counts equal preview2's (RT 26/51, Vulkan 6 vs 8). All runs: watchdog ok, 0 sockets.
- **Exposure:** with free auto exposure (mode 0) corrected RT was **2–4× brighter than raster** in intentionally dark interiors (cause: RTGL1 exposure policy, EXP-020). The final candidate uses LIGHT3's clamped exposure (`srt_iExposureMode` 2, lead decision): the mean luminance error against raster falls from 1.28 to 0.43; the TSE `3_1` cave passes P3-2 (1.17×), the TFE `03` tomb stays above the 2× threshold (2.22×). **P3-2 is partial, pending the owner decision (issue #56).**
- **FOG A/B (lead request):** mode 1 with `water_density_multiplier` 0.2 brings TSE `1_1` closer to Vulkan but moves TFE `09_Sewers` further away. The default stays 0 and no data commit is made (§5.5).

## 2. Merged commits

Patch numbers refer to the exported series (0001–0036 = preview2, unchanged).

| Patch | Integrated | Source (track) | Subject |
|---|---|---|---|
| 0037 | `e1933a95` | `47eeb4d2` (LIGHT) | rt(lights): convert SE1 static lights without a model (srt_iLegacyLights) |
| 0038 | `d6c36561` | `3c482c98` (LIGHT) | rt(lights): convert legacy static lights by default (srt_iLegacyLights = 3) |
| 0039 | `ddeb64bf` | `ed930793` (LIGHT) | rt(data,tse): retire the 1_2_Palenque cutscene_light workaround |
| 0040 | `1e9f9d5e` | `b4e84ddd` (LIGHT) | rt(exposure): add srt_fExposureFloor (per-level auto-exposure floor default, stays -4) |
| 0041 | `35646db8` | `b10a3258` (LIGHT) | rt(lights): prioritise legacy lights when the light budget is exceeded, log once per level |
| 0042 | `dc7f8dee` | `9cafcd29` (UI1) | ui(menu): aspect-safe menu canvas, console text scale, layout debug (POC-87/88) |
| 0043 | `b33ffcb4` | `fb87d08f` (WPN) | fix(viewmodel): aspect-correct first-person weapon FOV (tfe,tse) |
| 0044 | `69c40bcb` | `d6deca8a` (WPN) | fix(rt,viewmodel): draw the first-person weapon with its own projection (tfe,tse) |
| 0045 | `c87fe930` | `552b2b6d` (WPN) | fix(rt,viewmodel): orient generated weapon normals with the authored normals (tfe,tse) |
| 0046 | `48f354a2` | `d07ec23f` (FXP) | harness(demo): optional demo checkpoints for render comparisons (TFE+TSE) |
| 0047 | `74ec4add` | `0a85734c` (FXP) | rt(particles): raster-parity and correctness fixes in the RT particle pass (TFE+TSE) |
| 0048 | `872ac76f` | `78081e7a` (FXP) | rt(particles,tse): draw the first-person chainsaw particles in RT |
| 0049 | `814f187c` | `2a0d050a` (FXP) | debug(particles): gfx_iParticleCensus per-class particle counts (TFE+TSE) |
| 0050 | `fe167d2d` | `c0580ab6` (FXP) | rt(raster): pass RgDrawFrameRasterizedParams to RTGL1 (TFE+TSE) |
| 0051 | `3f67a25f` | `769e62aa` (FXP) | rt(raster): srt_bRasterDepthBehindRefraction defaults to 0 (no repro yet) |
| 0052 | `04b0aa2a` | `e60381d3` (FXT) | rt(fx): blend-semantic translation of translucent brushes, effect census |
| 0053 | `3502425e` | `ea90c65c` (FXT) | rt(fx): additive particles are never alpha-tested (lightning) |
| 0054 | `2159cf83` | `9e244975` (FXT) | rt(fx): SE model shading for rasterized effect model surfaces |
| 0055 | `9c5e2f05` | `5ebab5c3` (FXT) | rt(fx): census prints the mean SE-shaded vertex colour of shaded parts |
| 0056 | `7390b98f` | `50a84b4e` (FXT) | rt(fx): census counts polygons per world blending table index (srt_iEffectCensus) |
| 0057 | `62a91b19` | `63e2b2b8` (FXT) | rt(fx): storm/lightning shade scale for RT sun and sky (srt_iAnimatedBlendMode) |
| 0058 | `9f900b42` | `dede1306` (FXT) | rt(fx): translucent alpha-channel model surfaces keep the blended path (srt_iTranslucentModelMode) |
| 0059 | `e6171323` | `04d0c311` (FOG) | rt(media): water medium from the camera sector content type, independent of haze |
| 0060 | `f68cca28` | `c5390ebf` (FOG) | rt(media): keep srt_iUnderwaterMediumMode default 0 until underwater extinction is tuned |
| 0061 | `5c7017d6` | `b242cec8` (FOGA) | rt(fog): srt_iLegacyFogMode maps SE1 fog/haze to RTGL1 distance fog (TFE+TSE) |
| 0062 | `84fa4d1d` | `d46b5343` (FOGA) | rt(fog): diagnostics for srt_iLegacyFogMode (TFE+TSE) |
| 0063 | `b17b12e2` | `a20c0764` (LIGHT3) | rt(exposure): srt_iExposureMode (0 auto, 1 fixed, 2 clamped auto) around srt_fExposureFixed; default 0 |
| 0064 | `68e9385d` | – (INT, lead decision) | rt(exposure): srt_iExposureMode defaults to 2 (clamped auto), fixed -1, clamp 1 |

Every integrated commit keeps its original message and gets a `(from m01/<track> <sha>)` line before the trailers. TSE tuning-file rule (VS-E): `comm -23` of the `.tex` lines TSE vs TFE is empty (57/57).

## 3. Conflicts and resolutions

| Where | Tracks | Resolution |
|---|---|---|
| `Scene.h`, `Scene.cpp`, `RTModelCulling.cpp` (TFE and TSE) | FOG `04d0c311` vs FOGA `b242cec8` (FOGA was based on `m01/fxp`, without FOG) | Additive conflicts (underwater flag vs viewer fog/haze parameters, and the two per-sector checks `RT_CheckViewerUnderwater` / `RT_CheckViewerFogHaze`): both sides kept, in that order. The two features read the same camera sectors independently |
| `RTParticles.cpp` `RT_Particle_Flush` (TFE and TSE) | FXT `ea90c65c` vs FXP `0a85734c` | Textual conflict. Merged as in EXP-022 A1: `isAlphaTested = (forced && !(srt_iAdditiveEffectMode > 0 && additive)) \|\| (srt_bParticleColorFix && PBT_TRANSPARENT)`, `isRasterized = isSky \|\| !isAlphaTested`; FXP's statistics and FXT's census call both kept |
| `RTLights.cpp` directional light; `SSRT.cpp` `skyColorMultiplier` | FXT2 `63e2b2b8` (storm scale) vs LIGHT | No textual conflict. The storm scale multiplies the sun colour (`sunIntensity × storm × (1 − clouds)`) and the sky multiplier. LIGHT changed the spherical/legacy light path, the counters and the light budget, not the directional light. The two compose. Open point for LIGHT/FXT (not a merge decision): legacy point lights are not scaled by the storm, and auto exposure partly undoes the storm darkening |
| `SetAdjusters()` (`SeriousSam.cpp`) and `GetViewmodelFOV` | UI1 `9cafcd29` vs WPN `fb87d08f` | No conflict; both changes kept. The proposed world-FOV/HUD Hor+ rule for RDF-016 is **not** applied and stays open |
| Build outputs in `0a85734c` / `2a0d050a` | FXP | Dropped from the integrated commits (48 added files, 1 modified binary); note in the commit messages |

## 4. Build provenance

| Item | Value |
|---|---|
| Engine | `m01/integration` @ `68e9385d` (tree `4d8af506`), base `7eeed884`; earlier candidates `f68cca28` (tree `a3ca0daa`), `84fa4d1d` (tree `a1bfa43d`) |
| Windows | VS 2022, MSVC 14.35.32215 (v143), Windows SDK 10.0.22000.0, MSBuild Release\|x64, `/p:UseOfMfc=false`, Vulkan SDK 1.4.363.0, trusted WinFlexBison 2.5.25; clean build (`git clean -fdx`, LF checkout) at `68e9385d`: TFE 137 s, TSE 78 s, exit 0 |
| Linux | Docker `ubuntu:22.04@sha256:b000e69a…`, gcc 11.4, CMake Release (`SE1_RAYTRACING=0`); rc 0, 126 s, 20 files (at `68e9385d`) |
| RTGL1 | `m01/foga-rtgl1` @ `ae157d8` (on `df67d6b`, `243b8ee`, from `sprint2/rtgl1-sstre` `0eb4c4a`, upstream v1.1.0), RelWithDebInfo, Ninja, DLSS off, CMake 4.4.4, MSVC 14.35.32215, glslc (shaderc v2026.4); 47 SPIR-V files byte-identical to FOGA's package (at `243b8ee`: 46, identical to FXP's). The lead named `df67d6b`; the fog API the engine needs is in its child `ae157d8`, the tip of `m01/foga-rtgl1` |
| release-bin | 146 files + `manifest.json` (local), engine `68e9385d` |
| Assets | slice-v1 overlaid with A3's slice-v2 candidate (same file set; 14 changed effect entries). KTX2 validation of the 14 changed overrides passed, all checksums verified; the slice-v2 textures loaded in the showcase runs without texture errors |
| Build hygiene | no logs, saves, profiles or persistent settings in the build (checked by the assembly script); tests clean up after themselves |

Note for reproducers: create the engine worktree **and** `git archive` with `core.autocrlf=false`. A worktree checked out with the system default (`autocrlf=true`) and then reset leaves CRLF files that `git status` reports as clean. That broke the Linux archive and made `sstre_patches.py export` fail on patch 0013 (`diff-tree` reads stat-clean worktree files). The first Windows build (`f68cca28`) was compiled from such a CRLF checkout (line endings only); the `84fa4d1d` build is from a clean LF checkout.

## 5. Release-stage validation

Procedure: three GPU-lock holds (owner INT, each ≤ 30 min) on the assembled build or on R1 harness runtimes with the release-bin binaries (`fix` configuration). Watchdog on every run (rule 1c). Network: 0 TCP/UDP sockets at every capture. The preview2 configurations are reused from the ledger where revision, config and checkpoint match.

### 5.1 Launchers and level starts

| Check | Result | Coverage |
|---|---|---|
| 12 launchers (4 roots × RT/Vulkan/OpenGL) to the menu, pointer parked outside the window | 12/12 menu, 0 RTGL1 / 0 Vulkan errors | executed |
| TSE `1_1`, `1_2` RT: god mode, all weapons, walk, strafe, jump, fire, 100 s | pass; 1_2 spawn cave lit **without** the removed cave lights; FPS seen 59 (1_1 under water) and 80 (1_2), 1600×900 windowed | executed |
| TSE `1_0` RT, 100 s | pass (cutscene level, ends in NETRICSA; no player control on this level) | executed |
| TFE `01_Hatshepsut` RT | level runs, intro cutscene at 95 s (FPS seen 151); active play **not reached**: a second 240 s run ends in the NETRICSA welcome screen (needs ESC after the intro); FPS seen 151 in the intro | executed; active play deferred |
| Validation layers: RT `srt_bDebugValidation=1` and Vulkan raster with the loader-enabled Khronos layer, TFE 01 + TSE 1_2, preview3 vs preview2 | RT log errors 26 / 51 (preview2: 26 / 51); Vulkan layer errors 6 / 6 (preview2: 8 / 8): 0 new | executed |

### 5.2 R1 checkpoints, corrected RT (enhanced) vs preview2 (auto exposure, frozen frame)

Mean luminance (0–255) and near-black fraction of the window capture.

| Checkpoint | Class | Vulkan (p2) | RT p2 | RT p3 | P3 verdict |
|---|---|---|---|---|---|
| `tse-corr-2_1m3` | lit interior | 34.3 / 0.06 | 1.7 / 0.97 | 108.3 / 0.02 | P3-1 pass (RDF-001); 3.2× raster |
| `tse-vol-2_4m1` | lit hall, light shafts | 44.7 / 0.24 | 10.3 / 0.91 | 143.1 / 0.01 | P3-1 pass; no white boxes (RDF-002); shafts faint |
| `tfe-room-04m6` | lit interior, torches | 69.7 / 0.02 | 84.2 / 0.03 | 120.3 / 0.00 | P3-1 pass |
| `tfe-water-09m5` | sewer under water | 29.9 / 0.14 | 6.3 / 0.95 | 58.9 / 0.18 | P3-1 pass; no water tint (RDF-010 open) |
| `tfe-corr-03m8` | intentionally dark tomb stair | 27.0 / 0.23 | 15.1 / 0.53 | 99.2 / 0.09 | **P3-2 fail** (3.7× raster) |
| `tse-cave-3_1m20` | intentionally dark cave | 45.8 / 0.18 | 1.1 / 0.99 | 97.5 / 0.01 | **P3-2 fail** (2.1× raster) |
| `tse-out-1_3m10` | bright outdoor, alpha-tested foliage | 111.0 / 0.00 | 136.5 / 0.01 | 132.2 / 0.01 | P3-7: within 3 % of preview2 RT |
| `tfe-out-06m2` | outdoor, weapon | 110.6 / 0.00 | 157.7 / 0.00 | 154.1 / 0.00 | RDF-011 framing = Vulkan; RDF-019 no checker (enh and orig) |
| `tse-sky-1_1m0` | under water spawn | 31.7 / 0.11 | 54.8 / 0.02 | 66.4 / 0.02 | RDF-010 open (default 0) |

0 RTGL1 errors, watchdog ok in all runs. Non-showcase levels without added lights: TSE `2_1`, `2_4`, `3_1`; TFE `03`, `04`, `09` (P3-3: 0 added light entries; the only change to the tuning tables is the removal of the `1_2_Palenque` cave lights).

### 5.3 Effects

| Check | Result |
|---|---|
| FXT lightning A/B rerun with gamma blending on (TSE `1_0` storm, 24 frames 30–76 s, `srt_bRasterGammaBlend` 1 vs 0, Vulkan) | bolts are blended additive lines in RT with gamma blending on and off; no outlined texture; the storm flash darkens/brightens the RT scene; gamma on vs off differ only slightly in these frames. **Lead review (2026-11-28): pass** — the bolts are thin glowing arcs |
| Chainsaw in first person, TSE `1_2` RT (WPN P4 recipe) | chainsaw drawn without the black bar, its debris particles drawn (RDF-005, RDF-015) |

### 5.4 Vulkan and OpenGL regression (same checkpoints)

Corrected build (`fix`, enhanced textures) vs preview2 on the same frozen frames; mean luminance / near-black fraction.

| Checkpoint | Vulkan p2 | Vulkan p3 | OpenGL p2 | OpenGL p3 |
|---|---|---|---|---|
| `tse-corr-2_1m3` | 34.3 / 0.056 | 34.3 / 0.056 | 33.2 / 0.074 | 33.2 / 0.074 |
| `tse-vol-2_4m1` | 44.7 / 0.240 | 44.7 / 0.240 | 42.5 / 0.265 | 42.5 / 0.265 |
| `tse-sky-1_1m0` | 31.7 / 0.108 | 31.7 / 0.108 | 31.1 / 0.130 | 31.1 / 0.130 |
| `tse-out-1_3m10` | 111.0 / 0.003 | 111.0 / 0.003 | 113.2 / 0.003 | 113.2 / 0.003 |
| `tfe-corr-03m8` | 27.0 / 0.234 | 27.0 / 0.234 | 26.7 / 0.246 | 26.7 / 0.246 |
| `tfe-room-04m6` | 69.7 / 0.015 | 69.7 / 0.015 | – (not run) | 69.6 / 0.022 |
| `tfe-water-09m5` | 29.9 / 0.142 | 29.9 / 0.142 | – (not run) | 29.9 / 0.141 |
| `tfe-out-06m2` | 110.6 / 0.001 | 110.7 / 0.001 | 110.7 / 0.002 | 110.7 / 0.002 |

All 16 preview3 raster cells are within 0.1 of preview2 (where measured); watchdog ok, 0 Vulkan errors. At 1600×900 (16:9) the weapon-FOV change gives the same framing as preview2, as intended (WPN). Demo playback to the end (`dem_bProfile`, post-exec quit): TSE `auto-demo0001` (139.7 s) and TFE `auto-demo0002` (51.2 s), Vulkan and OpenGL, all four play to the end and quit by themselves; watchdog ok. FPS seen (not a benchmark): Vulkan 143.7 / 143.3 (vsync-limited), OpenGL 278.5 / 623.7.

### 5.5 FOG A/B (lead request, EXP-027b follow-up)

| Checkpoint | Vulkan (p2) | p3 mode 0 (default) | p3 mode 1 + density 0.2 |
|---|---|---|---|
| `tse-sky-1_1m0` | 31.7 | 66.4 | **43.4** (closer, blue-green tint) |
| `tfe-water-09m5` | 29.9 | 58.9 | 81.6 (further away; no green tint in either) |

The rule was: flip the default only if both are closer to `vk-enh`. TFE moves away, so `srt_iUnderwaterMediumMode` stays 0 and no tuning data commit is made. [ASM] TFE `09_Sewers` has its own `water_extinction`; lowering the density in `[defaults]` clears the water further and auto exposure brightens it. A per-campaign value (TSE only) is the likely next step for FOG.

### 5.7 After the FOGA merge (`84fa4d1d`, targeted RT reruns)

Lead scope: one rebuild (build-all, release-bin, assembly), then only the fog checkpoints in mode 0 and one RT smoke per game. The full RT acceptance rerun follows the LIGHT3 exposure work.

| Check | Result |
|---|---|
| `tse-sky-1_1m0`, `tfe-water-09m5` corrected RT, `srt_iLegacyFogMode` 0 | luma 66.3 / 58.9, the same as at `f68cca28` (66.4 / 58.9): mode 0 leaves RT unchanged |
| `tfe-fog-10m6`, `tse-haze-3_3m5` corrected RT, mode 0 | luma 142.3 / 94.1; watchdog ok, 0 RTGL1 errors (no fog, as preview2: RDF-006) |
| RT launcher to the menu, TFE and TSE | 2/2, 0 errors |
| Assembly | RDF-019 check passed again (139 / 2 / 271 / 1 overrides); no state files |

Coverage: executed (ledger `INT` auto entries of 2026-11-29 00:1x); the rest of §5 is reused from `f68cca28`, because FOGA's code path is off at mode 0 [SRC] and the raster paths are unchanged.

### 5.8 Final candidate `68e9385d` (clamped exposure, `srt_iExposureMode` 2), full RT acceptance rerun

LIGHT3's exposure modes plus the lead's defaults (mode 2, fixed -1, clamp 1; EXP-020c, issue #55). Clean rebuild, new release-bin and assembly. Raster results of §5.4 are reused (raster code unchanged since `f68cca28`).

| Checkpoint | Class | Vulkan (p2) | RT mode 0 (`f68cca28`) | **RT mode 2** | Ratio to raster | Verdict |
|---|---|---|---|---|---|---|
| `tse-corr-2_1m3` | lit interior | 34.3 / 0.06 | 108.3 / 0.02 | **61.6 / 0.06** | 1.80× | P3-1 pass |
| `tse-vol-2_4m1` | lit hall, light shafts | 44.7 / 0.24 | 143.1 / 0.01 | **91.9 / 0.02** | 2.06× | P3-1 pass |
| `tfe-room-04m6` | lit interior | 69.7 / 0.02 | 120.3 / 0.00 | **72.2 / 0.02** | 1.04× | P3-1 pass |
| `tfe-water-09m5` | sewer under water | 29.9 / 0.14 | 58.9 / 0.18 | **32.4 / 0.29** | 1.08× | P3-1 **borderline fail**: near-black 29 % > 25 % |
| `tfe-corr-03m8` | intentionally dark | 27.0 / 0.23 | 99.2 / 0.09 | **59.9 / 0.20** | 2.22× | P3-2 **fail** (> 2×) |
| `tse-cave-3_1m20` | intentionally dark | 45.8 / 0.18 | 97.5 / 0.01 | **53.4 / 0.06** | 1.17× | P3-2 pass |
| `tse-out-1_3m10` | bright outdoor | 111.0 / 0.00 | 132.2 / 0.01 | **111.9 / 0.03** | 1.01× | P3-7 pass; RDF-013 much improved |
| `tfe-out-06m2` | outdoor, weapon | 110.6 / 0.00 | 154.1 / 0.00 | **124.8 / 0.00** | 1.13× | RDF-011/019 as before |
| `tse-sky-1_1m0` | under water | 31.7 / 0.11 | 66.4 / 0.02 | **44.9 / 0.12** | 1.42× | RDF-010 open |
| `tfe-fog-10m6` | sunlit long view | 123.2 / 0.00 | 142.3 (`84fa4d1d`) | **115.3 / 0.01** | 0.94× | no fog (RDF-006) |
| `tse-haze-3_3m5` | haze corridor | 85.6 / 0.00 | 94.1 (`84fa4d1d`) | **66.0 / 0.12** | 0.77× | no haze (RDF-006); RDF-021 |

Mode 2 lowers every RT checkpoint towards raster; the mean relative luminance error against raster drops from 1.28 (mode 0) to 0.43 over the nine §5.2 checkpoints. 0 RTGL1 errors, watchdog ok in all 11 runs.

Second hold at `68e9385d`: 4/4 RT launchers to the menu; TSE `1_1`, `1_2` active play (god mode, movement, fire) and TFE `01_Hatshepsut` active play after the intro (ESC at 200 s closes NETRICSA; FPS seen 129); RT validation layer 26 / 51 errors (= preview2); 1_0 lightning (gamma on/off) and the chainsaw runs repeated; 0 RTGL1 errors, watchdog ok in all runs (ledger INT 2026-11-29 01:xx, logs `holdG1.out`, `holdG2.out`).

### 5.6 Coverage

| Run set | Status | Ledger |
|---|---|---|
| launchers, RT starts, validation (hold A) | executed | `…223825-INT-6174`, `-4903`, `-7687`; TFE01/1_0 first attempt `-4591` invalidated (ESC opened the game menu: these levels do not start in NETRICSA) |
| R1 RT checkpoints (hold B) | executed (9 fix runs); preview2 Vulkan/RT reused from R1 and FOG runs, TFE 03/04 re-run | auto-ledger `INT` entries of 2026-11-28 22:40–22:57 |
| FOG A/B, lightning, chainsaw | executed | `…230624-INT-2550`, `-417`, `-58` |
| RDF-019 on original textures | first attempt invalidated (the harness reused the enhanced fix capture: the reuse key does not include `-FixBase`); re-run executed | `…230305-INT-9641` |
| demo playback (hold E), TFE 01 long run (hold D) | executed | `…232919-INT-6695` (D, inconclusive: NETRICSA); E `…233714-INT-2953` pass |
| raster regression (hold C) | executed (16 fix runs, 4 preview2 OpenGL runs; Vulkan p2 reused) | auto-ledger |
| 10-min active play per showcase level × RT/Vulkan/OpenGL (P3-10) | deferred: 100 s per level in RT only; Vulkan/OpenGL covered by the checkpoints | – |
| P3-4 light-volume set (≥ 4 scenes, 2 levels per campaign), P3-6 alpha metrics (A3, EXP-023), P3-8 particle counts | partly reused from EXP-021/022/023; not re-run on the candidate | – |
| Formal performance (P3-12) | not INT's: track E3 (POC-91). FPS seen is recorded above, not benchmarked | – |

## 6. Acceptance P3-1..P3-13

| # | Verdict | Evidence / coverage |
|---|---|---|
| P3-1 | **pass** on 3 of 4 lit interiors at `68e9385d`; `tfe-water-09m5` borderline (luminance 1.08× raster, but 29 % near-black > 25 %) | §5.8 (mode 2); at mode 0 all 4 passed (§5.2); RDF-001 verified |
| P3-2 | **partial**, pending the owner decision (issue #56) | mode 2: `tse-cave-3_1m20` 1.17× raster (pass), `tfe-corr-03m8` 2.22× (above the 2× threshold); mode 0 was 2.1× / 3.7×. The lead's side-by-side review is open |
| P3-3 | partial | 0 added light entries, cave override removed; 3 non-showcase levels per campaign checked for P3-1 (mode 2: pass except the `09` near-black fraction); P3-2 partial as above |
| P3-4 | partial | white boxes gone on `tse-vol-2_4m1` (plus FXT's 1_1/1_2 checks, EXP-021); the full light-volume set and the lead's review are open |
| P3-5 | **pass** (lead review of the 1_0 storm sheet, 2026-11-28) | §5.3; RDF-003 verified; the other 7 configurations were reviewed by FXT (EXP-021) |
| P3-6 | reused | A3 EXP-023: the 13 effect textures of slice-v2 were re-processed with the alpha-safe effect recipe (no fallback); slice-v2 is in the build, KTX2-validated and loaded without errors |
| P3-7 | partial pass | outdoor foliage within 3 % of preview2 RT; underwater stays as preview2 (RDF-010); glass/fog checkpoints not in the set |
| P3-8 | partial | 0 new blocking particle defects in the runs; emitted-count comparison reused from EXP-022 (census), not re-run |
| P3-9 | **pass** | 12/12 menus; 4/4 demos to the end; 16/16 raster checkpoint cells within 0.1 luminance of preview2; 0 new validation errors; §5.1, §5.4 |
| P3-10 | partial | showcase levels load and run in RT without crash, hang or watchdog kill, 0 RTGL1 errors; active play on TFE 01, TSE 1_1 and 1_2 in RT at `68e9385d` (1_0 is a cutscene level); 10-min play and the Vulkan/OpenGL play cells deferred |
| P3-11 | partial | P3-1 and P3-7 pass on the non-showcase checkpoints (except `09` near-black, above); P3-2 partial; P3-4/P3-8 as above |
| P3-12 | open (E3, POC-91) | – |
| P3-13 | pass (local) | GATE-05 script on the engine branch vs `7eeed884` and on this report: ok; `validate_repo.py` 0 errors; no binaries, game data or screenshots published; nothing pushed |

UI-1..UI-6: not re-run here (UI1 EXP-024 covers them at `9cafcd29`, which is integrated unchanged).

## 7. Remaining defects and proposals

- **Exposure (P3-2):** clamped exposure (LIGHT3, mode 2) is the Preview3 default; the TFE `03` tomb stair remains 2.22× raster and the `2_4` shafts 2.06×. Owner decision pending (issue #56).
- RDF-010 underwater: default 0; per-campaign density needed (§5.5).
- RDF-016: the world-FOV/HUD Hor+ rule is not applied (open, UI1/WPN).
- RDF-006 (RT fog/haze): FOGA's distance fog is integrated behind `srt_iLegacyFogMode` (default 0); per-sector parity deferred after Preview3.
- **RDF-022 (new, LIGHT):** TSE `2_1` marker 1 renders black in RT (preview2 and the FOGA build without LIGHT); possibly related to the old 15.8 FPS `2_1` reading; not yet checked on the candidate.
- RDF-013: outdoor RT still brighter than raster (`tfe-out-06m2` 154 vs 111).
- Patch series: 0043 (WPN, flagged TFE `PlayerWeapons.es`) was reviewed by the lead (`REVIEWED-FLAGGED.json`, `e1aee03c`). Re-exported without `--allow-flagged`: classic-vk 62 and rtgl1 10 patches (new rtgl1 0008–0010 = the SSTRE fork commits), round trips equal the source trees (`a1bfa43d`, `1c197239`); `check` 79 patches, 0 errors; GATE-05 ok; pre-push guard ok.
- Harness notes for R1: the reuse key of `r1-compare.ps1` does not include `-FixBase`. TFE `01` and TSE `1_0` do not start in NETRICSA, so an ESC there opens the game menu.

## 8. Procedure (reproducible, local scripts in `G:\sstre-tmp\int\scripts\`)

1. `pick.sh <track> <sha>…` (cherry-pick with the `from` line; `--continue` after a resolved conflict).
2. `build-rtgl1.bat <src> <build>` (create `<src>\Build` first), then copy DLL, LIB, headers and SPIR-V into `int\rtgl1\`.
3. `build-all.ps1` (Windows TFE/TSE + Linux container; `git -c core.autocrlf=false archive` first).
4. `make-release-bin.ps1`, `assemble-preview3.ps1 -EngineSha <sha>`.
5. `smoke-preview3.ps1 -Parts M,G,V,L`, `session-r1.ps1 -Part B|C|D`, `holdD.ps1`, each inside `gpu-lock.ps1 run -Owner INT`.
6. Patch series: `sstre_patches.py export classic-vk --from m01/integration --source-repo <wt> --validator <umbrella>/scripts/validate_repo.py --max-patch-kib 1280 --verify [--allow-flagged]`, then `check`.
