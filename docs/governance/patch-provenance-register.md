# SSTRE-Engine patch provenance register

| Field | Value |
|---|---|
| Status | **Draft** (track LIC, POC-132, owner issue #78). Evidence record, **not legal advice**. Rights statements below describe what the published material shows. They are not a legal finding of ownership. |
| Date | 2026-11-30 |
| Covers | SSTRE-Engine `4279a0e5`: `patches/classic-vk` 0001–0064, `patches/rtgl1` 0001–0010, `patches/serious-engine-rt` 0001–0007 (81 patches) |
| Related | [licensing audit](licensing-audit.md), [decision matrix](licensing-decision-matrix.md), [ADR-0008](../adr/0008-engine-patch-distribution.md) and its amendment A1, SSTRE-Engine `THIRD_PARTY_NOTICES.md` and `patches/classic-vk/README.md` |

## 1. Principles

1. **A separate diff is not an independent work.** A patch that changes an upstream file is a modification of that file. Where SSTRE hunks are themselves original, they are still published as part of a derivative of the upstream work and under its licence. The register records them as "SSTRE-authored hunks", not as stand-alone works.
2. **AI assistance is recorded, not resolved.** Every patch is authored by the owner's account. 73 patches carry a `Co-Authored-By` trailer for Claude Opus 5.5 and 8 for Claude Sonnet 5.5. The register does not assume that AI-assisted output is protected by copyright, or that the owner holds exclusive rights in it ([audit](licensing-audit.md) Q-L2). "Owner (author field)" means only what the commit metadata says.
3. **Upstream notices and history are preserved.** Ported files keep their original notices. Upstream history is never published (ADR-0008). Nothing in this register changes a licence or rewrites a commit.
4. **Third-party material is credited where it appears.** Ported code, vendored code, backports and generator output are listed with their origin and licence.

## 2. Classes

| Class | Meaning | Licence as published |
|---|---|---|
| **O-up** | SSTRE-authored hunks in upstream engine files (Croteam / Classic-VK lineage) | `GPL-2.0-only`, as part of the modified file |
| **O-port** | SSTRE-authored hunks in files that were ported from Serious-Engine-RT (Sultim Tsyrendashiev); the file is mixed | `GPL-2.0-only` |
| **O-mit** | SSTRE-authored hunks in existing MIT files of RayTracedGL1 | **not stated** (audit Q-L3) |
| **O-new** | new files written for SSTRE that contain no substantial upstream text | `GPL-2.0-only` (SPDX in file), unless marked "(MIT)" |
| **P** | code ported or adapted from Serious-Engine-RT, with SSTRE adaptations | `GPL-2.0-only` (upstream notices) |
| **B** | backport of an upstream commit of the same project | licence of that upstream (MIT for RTGL1) |
| **V** | vendored third-party code | its own licence |
| **G** | generator output (parsers, scanners, tables) | licence of the generator skeleton and of the input |
| **D** | deletion exported without content (`--irreversible-delete`) | no content |
| **DATA** | SSTRE-authored tuning data | `GPL-2.0-only` (SPDX in file) |
| **DATA-mig** | data migrated mechanically from upstream values | `GPL-2.0-only`, credits the upstream source |

## 3. Line-origin metrics

For each patch, "significant" added lines (at least 12 characters after whitespace normalisation, not only punctuation) are looked up in: **Base**, the tree the series applies to at its pin (Classic-VK `510d36f9` for `classic-vk`, Serious-Engine-RT `0e7f223c` for `serious-engine-rt`, RTGL1 `b1eb3d8c` for `rtgl1`); **Upstream**, the secondary source (Serious-Engine-RT for `classic-vk`; RTGL1 `hl1` HEAD `2457acc2` for `rtgl1`; none for `serious-engine-rt`); **Unmatched**, neither. A match is identical text, not proof of copying; common idioms match too. Unmatched text includes generator output and reformatted upstream data, so it is not proof of originality. The script is kept in the LIC track's local workspace and can be re-run on any revision.

## 4. Register

"GPL-2.0-or-later eligibility" answers whether the patch contains material that the owner could *additionally* offer under GPL-2.0-or-later ([decision matrix](licensing-decision-matrix.md) §3.1), subject to legal review (audit Q-L8) and confirmation of rights (Q-L2). "No" means the material is upstream-derived or exists only as hunks inside a GPL-2.0-only file. "Q-L3" refers to the open licence question for hunks in MIT files. "Context: upstream holders" means the patch reproduces context lines of upstream files under their own notices.

| Series | Patch | Subject (abridged) | Date | Classes | Sig. lines | Base % | Upstream % | Unmatched % | Licence as published | Rights holders | GPL-2.0-or-later eligibility |
|---|---|---|---|---|---|---|---|---|---|---|---|
| classic-vk | 0001 | build(win): call trusted win_bison/win_flex instead of bundled Bison.... | 27 Nov 2026 | O-up | 64 | 0 | 0 | 100 | GPL-2.0-only | owner (author field), AI-assisted; context: upstream holders | no |
| classic-vk | 0002 | build(win): drop legacy flex skeletons (-S Flex.skl/smcFlex.skl)  | 27 Nov 2026 | O-up | 16 | 0 | 0 | 100 | GPL-2.0-only | owner (author field), AI-assisted; context: upstream holders | no |
| classic-vk | 0003 | build(win): run win_flex with --wincompat  | 27 Nov 2026 | O-up | 32 | 0 | 0 | 100 | GPL-2.0-only | owner (author field), AI-assisted; context: upstream holders | no |
| classic-vk | 0004 | build(win): force-include Engine/StdH.h in flex-generated scanners  | 27 Nov 2026 | O-up | 10 | 60 | 0 | 40 | GPL-2.0-only | owner (author field), AI-assisted; context: upstream holders | no |
| classic-vk | 0005 | fix(win): declare syywrap extern "C" in smcScwin.l  | 27 Nov 2026 | O-up | 4 | 50 | 0 | 50 | GPL-2.0-only | owner (author field), AI-assisted; context: upstream holders | no |
| classic-vk | 0006 | build(win): include winres.h instead of MFC afxres.h in game .rc files  | 27 Nov 2026 | O-up | 4 | 0 | 0 | 100 | GPL-2.0-only | owner (author field), AI-assisted; context: upstream holders | no |
| classic-vk | 0007 | feat(net): compile-time switch to disable master-server communication  | 27 Nov 2026 | O-up | 76 | 13 | 0 | 87 | GPL-2.0-only | owner (author field), AI-assisted; context: upstream holders | no |
| classic-vk | 0008 | fix(gfx): stop FilterBitmap row buffer overflow on textures wider tha... | 27 Nov 2026 | O-up | 42 | 10 | 0 | 90 | GPL-2.0-only | owner (author field), AI-assisted; context: upstream holders | no |
| classic-vk | 0009 | feat(gfx): allow tex_iNormalSize 12 and report oversized texture uplo... | 27 Nov 2026 | O-up | 32 | 12 | 0 | 88 | GPL-2.0-only | owner (author field), AI-assisted; context: upstream holders | no |
| classic-vk | 0010 | rt(engine): import the ray-tracing layer from Serious-Engine-RT (TFE)  | 27 Nov 2026 | P | 6082 | 17 | 82 | 1 | GPL-2.0-only | Sultim Tsyrendashiev (ported code/values); context: upstream holders | no |
| classic-vk | 0011 | rt(engine): port the GAT_RT hooks into the Classic-VK graphics/render... | 27 Nov 2026 | P | 441 | 10 | 88 | 2 | GPL-2.0-only | Sultim Tsyrendashiev (ported code/values); context: upstream holders | no |
| classic-vk | 0012 | rt(engine): make ray tracing runtime-optional (delay-loaded RTGL1, no... | 27 Nov 2026 | P, O-new, O-up | 139 | 18 | 24 | 58 | GPL-2.0-only | owner (author field), AI-assisted; Sultim Tsyrendashiev (ported code/values); context: upstream holders | loader files only: candidate |
| classic-vk | 0013 | rt(entities): port the TFE RT entity hooks (flashlight, HUD, weapon r... | 27 Nov 2026 | P, O-up | 30 | 20 | 63 | 17 | GPL-2.0-only | owner (author field), AI-assisted; Sultim Tsyrendashiev (ported code/values); context: upstream holders | no |
| classic-vk | 0014 | rt(game): select GAT_RT at runtime in the game exe, raster stays defa... | 27 Nov 2026 | P, O-up | 48 | 23 | 46 | 31 | GPL-2.0-only | owner (author field), AI-assisted; Sultim Tsyrendashiev (ported code/values); context: upstream holders | no |
| classic-vk | 0015 | rt(menu): offer "Ray Tracing" as a graphics API and add the RT render... | 27 Nov 2026 | P, O-up | 156 | 22 | 37 | 41 | GPL-2.0-only | owner (author field), AI-assisted; Sultim Tsyrendashiev (ported code/values); context: upstream holders | no |
| classic-vk | 0016 | rt(engine): log failed RTGL1 calls in release builds  | 27 Nov 2026 | O-port | 10 | 0 | 0 | 100 | GPL-2.0-only | owner (author field), AI-assisted | no |
| classic-vk | 0017 | feat(bench): add +demo command-line option for benchmark playback  | 27 Nov 2026 | O-up | 36 | 56 | 0 | 44 | GPL-2.0-only | owner (author field), AI-assisted; context: upstream holders | no |
| classic-vk | 0018 | fix(game): finish demo playback cleanly (profile report, post-exec)  | 27 Nov 2026 | O-up | 38 | 11 | 0 | 89 | GPL-2.0-only | owner (author field), AI-assisted; context: upstream holders | no |
| classic-vk | 0019 | build(linux): compile TFE without the ray-tracing layer (SE1_RAYTRACI... | 28 Nov 2026 | O-up | 73 | 4 | 22 | 74 | GPL-2.0-only | owner (author field), AI-assisted; context: upstream holders | no |
| classic-vk | 0020 | rt(engine,tse): import the ray-tracing layer into the TSE engine tree  | 28 Nov 2026 | P | 6082 | 17 | 82 | 1 | GPL-2.0-only | Sultim Tsyrendashiev (ported code/values); context: upstream holders | no |
| classic-vk | 0021 | rt(engine,tse): port the GAT_RT hooks into the TSE graphics/render code  | 28 Nov 2026 | P | 441 | 10 | 88 | 2 | GPL-2.0-only | Sultim Tsyrendashiev (ported code/values); context: upstream holders | no |
| classic-vk | 0022 | rt(engine,tse): make ray tracing runtime-optional in the TSE engine  | 28 Nov 2026 | P, O-new, O-up | 139 | 18 | 24 | 58 | GPL-2.0-only | owner (author field), AI-assisted; Sultim Tsyrendashiev (ported code/values); context: upstream holders | loader files only: candidate |
| classic-vk | 0023 | rt(game,tse): select GAT_RT at runtime in the TSE game exe  | 28 Nov 2026 | P, O-up | 48 | 23 | 46 | 31 | GPL-2.0-only | owner (author field), AI-assisted; Sultim Tsyrendashiev (ported code/values); context: upstream holders | no |
| classic-vk | 0024 | rt(menu,tse): offer "Ray Tracing" as a graphics API in the TSE menu  | 28 Nov 2026 | P, O-up | 100 | 25 | 57 | 18 | GPL-2.0-only | owner (author field), AI-assisted; Sultim Tsyrendashiev (ported code/values); context: upstream holders | no |
| classic-vk | 0025 | rt(engine,tse): log failed RTGL1 calls in release builds (TSE)  | 28 Nov 2026 | O-port | 10 | 0 | 0 | 100 | GPL-2.0-only | owner (author field), AI-assisted | no |
| classic-vk | 0026 | rt(entities,tse): port the RT entity hooks to EntitiesMP  | 28 Nov 2026 | P, O-up | 30 | 20 | 63 | 17 | GPL-2.0-only | owner (author field), AI-assisted; Sultim Tsyrendashiev (ported code/values); context: upstream holders | no |
| classic-vk | 0027 | rt(controls,tse): bind the RT flashlight in the default TSE controls  | 28 Nov 2026 | P | 2 | 0 | 100 | 0 | GPL-2.0-only | Sultim Tsyrendashiev (ported code/values); context: upstream holders | no |
| classic-vk | 0028 | rt(engine,tse): load per-world RT tuning from SSTRE/RT/WorldTuning.txt  | 28 Nov 2026 | O-new, O-port, DATA-mig | 482 | 6 | 10 | 84 | GPL-2.0-only | owner (author field), AI-assisted; Sultim Tsyrendashiev (ported code/values) | `CustomInfoTuning.cpp` only: candidate (§8) |
| classic-vk | 0029 | rt(engine,tfe): use the runtime RT tuning table in the TFE tree too  | 28 Nov 2026 | O-new, O-port, DATA-mig | 660 | 5 | 7 | 88 | GPL-2.0-only | owner (author field), AI-assisted; Sultim Tsyrendashiev (ported code/values) | `CustomInfoTuning.cpp` only: candidate (§8) |
| classic-vk | 0030 | build(linux): compile TSE without the ray-tracing layer (SE1_RAYTRACI... | 28 Nov 2026 | O-up | 73 | 4 | 22 | 74 | GPL-2.0-only | owner (author field), AI-assisted; context: upstream holders | no |
| classic-vk | 0031 | rt(data,tse): explicit RT entries for the showcase worlds 1_0 and 1_1  | 28 Nov 2026 | DATA | 20 | 0 | 0 | 100 | GPL-2.0-only | owner (author field), AI-assisted | candidate (low originality) |
| classic-vk | 0032 | rt(data,tse): disable RT "haze" by default; fixes darkness beyond ~20 m  | 28 Nov 2026 | DATA | 11 | 0 | 0 | 100 | GPL-2.0-only | owner (author field), AI-assisted | candidate (low originality) |
| classic-vk | 0033 | rt(tse,tfe): batch brush polygons per entity; respect RTGL1 static ca... | 28 Nov 2026 | O-port | 286 | 4 | 17 | 79 | GPL-2.0-only | owner (author field), AI-assisted | no |
| classic-vk | 0034 | rt(tse,tfe): don't build RT particles outside the RT particle pass  | 28 Nov 2026 | O-port | 24 | 0 | 0 | 100 | GPL-2.0-only | owner (author field), AI-assisted | no |
| classic-vk | 0035 | rt(data,tse): light the 1_2_Palenque start cave in RT  | 28 Nov 2026 | DATA | 32 | 0 | 0 | 100 | GPL-2.0-only | owner (author field), AI-assisted | candidate (low originality) |
| classic-vk | 0036 | rt(controls,tse): add the flashlight button to existing control profi... | 28 Nov 2026 | O-up | 18 | 22 | 0 | 78 | GPL-2.0-only | owner (author field), AI-assisted; context: upstream holders | no |
| classic-vk | 0037 | rt(lights): convert SE1 static lights without a model (srt_iLegacyLig... | 28 Nov 2026 | O-port | 398 | 4 | 10 | 86 | GPL-2.0-only | owner (author field), AI-assisted | no |
| classic-vk | 0038 | rt(lights): convert legacy static lights by default (srt_iLegacyLight... | 28 Nov 2026 | O-port | 4 | 0 | 0 | 100 | GPL-2.0-only | owner (author field), AI-assisted | no |
| classic-vk | 0039 | rt(data,tse): retire the 1_2_Palenque cutscene_light workaround  | 28 Nov 2026 | DATA | 3 | 0 | 0 | 100 | GPL-2.0-only | owner (author field), AI-assisted | candidate (low originality) |
| classic-vk | 0040 | rt(exposure): add srt_fExposureFloor (per-level auto-exposure floor d... | 28 Nov 2026 | O-port | 10 | 0 | 0 | 100 | GPL-2.0-only | owner (author field), AI-assisted | no |
| classic-vk | 0041 | rt(lights): prioritise legacy lights when the light budget is exceede... | 28 Nov 2026 | O-port | 140 | 6 | 0 | 94 | GPL-2.0-only | owner (author field), AI-assisted | no |
| classic-vk | 0042 | ui(menu): aspect-safe menu canvas, console text scale, layout debug (... | 28 Nov 2026 | O-up | 680 | 6 | 0 | 94 | GPL-2.0-only | owner (author field), AI-assisted; context: upstream holders | no |
| classic-vk | 0043 | fix(viewmodel): aspect-correct first-person weapon FOV (tfe,tse)  | 28 Nov 2026 | O-up | 52 | 0 | 0 | 100 | GPL-2.0-only | owner (author field), AI-assisted; context: upstream holders | no |
| classic-vk | 0044 | fix(rt,viewmodel): draw the first-person weapon with its own projecti... | 28 Nov 2026 | O-port, O-up | 362 | 3 | 1 | 97 | GPL-2.0-only | owner (author field), AI-assisted; context: upstream holders | no |
| classic-vk | 0045 | fix(rt,viewmodel): orient generated weapon normals with the authored ... | 28 Nov 2026 | O-port | 56 | 0 | 0 | 100 | GPL-2.0-only | owner (author field), AI-assisted | no |
| classic-vk | 0046 | harness(demo): optional demo checkpoints for render comparisons (TFE+... | 28 Nov 2026 | O-up | 70 | 0 | 0 | 100 | GPL-2.0-only | owner (author field), AI-assisted; context: upstream holders | no |
| classic-vk | 0047 | rt(particles): raster-parity and correctness fixes in the RT particle... | 28 Nov 2026 | O-port, O-up | 322 | 4 | 5 | 91 | GPL-2.0-only | owner (author field), AI-assisted; context: upstream holders | no |
| classic-vk | 0048 | rt(particles,tse): draw the first-person chainsaw particles in RT  | 28 Nov 2026 | O-up | 9 | 11 | 0 | 89 | GPL-2.0-only | owner (author field), AI-assisted; context: upstream holders | no |
| classic-vk | 0049 | debug(particles): gfx_iParticleCensus per-class particle counts (TFE+... | 28 Nov 2026 | O-port, O-up | 100 | 8 | 0 | 92 | GPL-2.0-only | owner (author field), AI-assisted; context: upstream holders | no |
| classic-vk | 0050 | rt(raster): pass RgDrawFrameRasterizedParams to RTGL1 (TFE+TSE)  | 28 Nov 2026 | O-port | 24 | 0 | 0 | 100 | GPL-2.0-only | owner (author field), AI-assisted | no |
| classic-vk | 0051 | rt(raster): srt_bRasterDepthBehindRefraction defaults to 0 (no repro ... | 28 Nov 2026 | O-port | 6 | 0 | 0 | 100 | GPL-2.0-only | owner (author field), AI-assisted | no |
| classic-vk | 0052 | rt(fx): blend-semantic translation of translucent brushes, effect cen... | 28 Nov 2026 | O-port | 476 | 3 | 10 | 88 | GPL-2.0-only | owner (author field), AI-assisted | no |
| classic-vk | 0053 | rt(fx): additive particles are never alpha-tested (lightning)  | 28 Nov 2026 | O-port | 66 | 0 | 6 | 94 | GPL-2.0-only | owner (author field), AI-assisted | no |
| classic-vk | 0054 | rt(fx): SE model shading for rasterized effect model surfaces  | 28 Nov 2026 | O-port, O-up | 134 | 15 | 4 | 81 | GPL-2.0-only | owner (author field), AI-assisted; context: upstream holders | no |
| classic-vk | 0055 | rt(fx): census prints the mean SE-shaded vertex colour of shaded parts  | 28 Nov 2026 | O-port | 16 | 0 | 0 | 100 | GPL-2.0-only | owner (author field), AI-assisted | no |
| classic-vk | 0056 | rt(fx): census counts polygons per world blending table index (srt_iE... | 28 Nov 2026 | O-port | 20 | 0 | 10 | 90 | GPL-2.0-only | owner (author field), AI-assisted | no |
| classic-vk | 0057 | rt(fx): storm/lightning shade scale for RT sun and sky (srt_iAnimated... | 28 Nov 2026 | O-port | 36 | 6 | 0 | 94 | GPL-2.0-only | owner (author field), AI-assisted | no |
| classic-vk | 0058 | rt(fx): translucent alpha-channel model surfaces keep the blended pat... | 28 Nov 2026 | O-port | 14 | 0 | 0 | 100 | GPL-2.0-only | owner (author field), AI-assisted | no |
| classic-vk | 0059 | rt(media): water medium from the camera sector content type, independ... | 28 Nov 2026 | O-port | 58 | 0 | 0 | 100 | GPL-2.0-only | owner (author field), AI-assisted | no |
| classic-vk | 0060 | rt(media): keep srt_iUnderwaterMediumMode default 0 until underwater ... | 28 Nov 2026 | O-port | 2 | 0 | 0 | 100 | GPL-2.0-only | owner (author field), AI-assisted | no |
| classic-vk | 0061 | rt(fog): srt_iLegacyFogMode maps SE1 fog/haze to RTGL1 distance fog (... | 28 Nov 2026 | O-port | 168 | 4 | 4 | 93 | GPL-2.0-only | owner (author field), AI-assisted | no |
| classic-vk | 0062 | rt(fog): diagnostics for srt_iLegacyFogMode (TFE+TSE)  | 28 Nov 2026 | O-port | 88 | 2 | 0 | 98 | GPL-2.0-only | owner (author field), AI-assisted | no |
| classic-vk | 0063 | rt(exposure): srt_iExposureMode (0 auto, 1 fixed, 2 clamped auto) aro... | 28 Nov 2026 | O-port | 30 | 0 | 0 | 100 | GPL-2.0-only | owner (author field), AI-assisted | no |
| classic-vk | 0064 | rt(exposure): srt_iExposureMode defaults to 2 (clamped auto), fixed -... | 29 Nov 2026 | O-port | 4 | 0 | 0 | 100 | GPL-2.0-only | owner (author field), AI-assisted | no |
| rtgl1 | 0001 | Shaders: make getTexture a macro (build with Vulkan SDK 1.4.363 glslc)  | 27 Nov 2026 | B | 1 | 0 | 100 | 0 | MIT | RTGL1 upstream contributors (MIT) | no |
| rtgl1 | 0002 | Add clean-room KTX 2.0 container reader (Ktx2Reader)  | 27 Nov 2026 | O-new, G | 694 | 3 | 0 | 96 | GPL-2.0-only; generator input licence (Q-L5); file says GPL-2.0-only | owner (author field), AI-assisted; facts from KTX spec / Vulkan headers | new SSTRE files: candidate |
| rtgl1 | 0003 | Vendor zstd 1.5.7 single-file decompressor (BSD-3-Clause OR GPL-2.0)  | 27 Nov 2026 | V | 17989 | 52 | 0 | 48 | BSD-3-Clause OR GPL-2.0-only | Meta Platforms, Inc. and affiliates | no |
| rtgl1 | 0004 | ImageLoader: use Ktx2Reader; remove libktx from the build  | 27 Nov 2026 | O-mit | 54 | 9 | 0 | 91 | not stated (Q-L3) | owner (author field), AI-assisted | Q-L3 |
| rtgl1 | 0005 | Add tests and fuzz loop for the KTX2 reader  | 27 Nov 2026 | O-new | 684 | 2 | 1 | 97 | GPL-2.0-only | owner (author field), AI-assisted | new SSTRE files: candidate |
| rtgl1 | 0006 | Remove the libktx sources (Source/KTX)  | 27 Nov 2026 | D | 0 | - | - | - | n/a (no content) | - | no |
| rtgl1 | 0007 | zstd: record the checksum of the committed (LF) zstddeclib.c  | 27 Nov 2026 | O-new | 4 | 0 | 0 | 100 | GPL-2.0-only | owner (author field), AI-assisted | new SSTRE files: candidate |
| rtgl1 | 0008 | Rasterized: optional gamma-space blending and depth behind refraction  | 28 Nov 2026 | O-mit, O-new (MIT) | 436 | 16 | 2 | 82 | not stated (Q-L3); MIT | owner (author field), AI-assisted | new shader files already MIT; hunks: Q-L3 |
| rtgl1 | 0009 | CmRasterGamma.comp: copyright notice of the contributor  | 28 Nov 2026 | O-new (MIT) | 1 | 0 | 0 | 100 | MIT | owner (author field), AI-assisted | already MIT (published) |
| rtgl1 | 0010 | Distance fog after resolve: RgDrawFrameFogParams  | 28 Nov 2026 | O-mit, O-new (MIT) | 318 | 18 | 1 | 82 | not stated (Q-L3); MIT | owner (author field), AI-assisted | new shader files already MIT; hunks: Q-L3 |
| serious-engine-rt | 0001 | build(win): call trusted win_bison/win_flex instead of bundled Bison.... | 27 Nov 2026 | O-up | 32 | 0 | 0 | 100 | GPL-2.0-only | owner (author field), AI-assisted; context: upstream holders | no |
| serious-engine-rt | 0002 | build(win): drop legacy flex skeletons (-S Flex.skl/smcFlex.skl)  | 27 Nov 2026 | O-up | 8 | 0 | 0 | 100 | GPL-2.0-only | owner (author field), AI-assisted; context: upstream holders | no |
| serious-engine-rt | 0003 | build(win): emit precompiled-header include from flex %top block  | 27 Nov 2026 | O-up | 4 | 50 | 0 | 50 | GPL-2.0-only | owner (author field), AI-assisted; context: upstream holders | no |
| serious-engine-rt | 0004 | build(win): run win_flex with --wincompat for Engine scanners  | 27 Nov 2026 | G, O-up | 1818 | 5 | 0 | 95 | GPL-3.0-or-later WITH Bison-exception-2.2 (Bison skeleton) + generator input licence; GPL-2.0-only | owner (author field), AI-assisted; Free Software Foundation (Bison skeleton); upstream grammar holders; context: upstream holders | no |
| serious-engine-rt | 0005 | build(win): define YY_SKIP_YYWRAP in Engine scanners  | 27 Nov 2026 | O-up | 4 | 0 | 0 | 100 | GPL-2.0-only | owner (author field), AI-assisted; context: upstream holders | no |
| serious-engine-rt | 0006 | build(ecc): raise YYINITDEPTH to 1000 for bison 3.8  | 27 Nov 2026 | O-up | 3 | 0 | 0 | 100 | GPL-2.0-only | owner (author field), AI-assisted; context: upstream holders | no |
| serious-engine-rt | 0007 | build(win): use winres.h instead of MFC afxres.h in game/server .rc  | 27 Nov 2026 | O-up | 4 | 0 | 0 | 100 | GPL-2.0-only | owner (author field), AI-assisted; context: upstream holders | no |

## 5. Summary by class

| Class | Patches | Comment |
|---|---|---|
| P (ported from Serious-Engine-RT) | classic-vk 0010–0015, 0020–0024, 0026, 0027 | Sultim Tsyrendashiev's notices are kept in ported files; each commit message credits the source. The new `RenderingOptionsRT.cfg` (0015, 0024) credits the source in a comment but has only the SSTRE copyright line (audit F7) |
| O-port (SSTRE hunks in ported files) | classic-vk 0016, 0025, 0028, 0029, 0033, 0034, 0037, 0038, 0040, 0041, 0044, 0045, 0047, 0049–0064 | mixed files: SSTRE and Sultim Tsyrendashiev. No in-file modification notice (audit F6) |
| O-up (SSTRE hunks in upstream engine files) | classic-vk 0001–0009, 0017–0019, 0030, 0036, 0042, 0043, 0046, 0048 and the engine parts of the P patches; serious-engine-rt 0001–0007 | 0007–0009 add a dated SSTRE notice; later patches do not. 0013 and 0043 touch TFE entity files of undetermined provenance (RD-007 Q4) |
| O-new (new SSTRE files) | classic-vk 0012/0022 (`RTGL1Loader`), 0028/0029 (`CustomInfoTuning.cpp`); rtgl1 0002 (`Ktx2Reader`, generator script), 0005 (tests), 0007 (vendoring record) | candidates for an additional GPL-2.0-or-later offer. `CustomInfoTuning.cpp` fills structures defined by ported code; checked for 0028/0029 in §8: no ported expression found (3 of 225 significant lines match Serious-Engine-RT: two `#include` lines and one `extern` declaration) |
| O-new (MIT) | rtgl1 0008, 0009, 0010 (three shader files) | published under MIT; the grant cannot be withdrawn; contradicts the current notices text (audit F4) |
| O-mit | rtgl1 0004, 0008, 0010 | licence of the hunks not stated (Q-L3) |
| DATA / DATA-mig | classic-vk 0031, 0032, 0035, 0039 / 0028, 0029 | the tables in 0028 (TSE) and 0029 (TFE) carry the texture class lists and per-world values migrated from Serious-Engine-RT; the generator is not published (audit F11, §8) |
| B | rtgl1 0001 | backport of RTGL1 `a2ad71e`, credited |
| V | rtgl1 0003 | zstd 1.5.7, `BSD-3-Clause OR GPL-2.0-only`, © Meta Platforms, Inc. and affiliates |
| G | serious-engine-rt 0004; rtgl1 0002 (format table) | Bison 3.8.2 output `GPL-3.0-or-later WITH Bison-exception-2.2`; flex output; generated table (audit F5, F10) |
| D | rtgl1 0006 | removal of the Apache-2.0 KTX subset |

## 6. Rights holders appearing in the series

| Holder (as stated in the material) | Material | Licence |
|---|---|---|
| Handelsonderneming S.D. Broekhoven, trading as ITEagle Europe | SSTRE notices in new files and in classic-vk 0007–0009, 0012, 0015, 0019, 0022, 0024, 0028–0030; rtgl1 0002, 0005, 0009, 0010 | `GPL-2.0-only`; `MIT` for the three rtgl1 shader files |
| "SSTRE contributors" | rtgl1 0008 (replaced by 0009) | `MIT` |
| Sultim Tsyrendashiev | ported RT layer, hooks, menu gadgets, migrated tuning values; RTGL1 context | `GPL-2.0-only` (Serious-Engine-RT); `MIT` (RTGL1) |
| Croteam Ltd. and Classic-VK contributors | context lines and modified upstream files | `GPL-2.0-only` |
| Meta Platforms, Inc. and affiliates | zstd | `BSD-3-Clause OR GPL-2.0-only` |
| Free Software Foundation, Inc. | Bison 3.8.2 skeleton; GPL text vendored with zstd | `GPL-3.0-or-later WITH Bison-exception-2.2`; licence text |
| RTGL1 contributor of upstream `a2ad71e` | backport in rtgl1 0001 | `MIT` |

## 7. Maintenance

- Re-run the line-origin script and update this register when a patch is added or re-exported, and when an upstream pin changes (ADR-0008 item 6).
- A new patch that ports, vendors, backports or generates material states its origin in the commit message and in `THIRD_PARTY_NOTICES.md` (ADR-0008 A1) and gets a class here.
- Upstream contributions (EXT) are prepared from the upstream file and carry the upstream licence. An upstream submission does not change the register row of the source patch.

## 8. A7 verification: classic-vk 0029 (and 0028)

Owner decision A7 (2026-11-30, issue #78): proceed on the working assumption that patch 0029 is eligible for relicensing, provided it contains no original textures and no upstream code; verify the actual contents and provenance; escalate copied protected expression or unresolved upstream obligations. Patch 0028 has the same structure and was checked with it. Method: the line-origin analysis of §3 per file, plus a verbatim search of every asset identifier of the tuning table in Serious-Engine-RT `Sources/Engine/Raytracing/CustomInfo.cpp` at `0e7f223c`.

| File in 0029 (0028 identical in structure) | Contents | Provenance found | Eligible for GPL-2.0-or-later? |
|---|---|---|---|
| Textures or other binary content | none: the patch is text only (no binary hunk) | — | condition met |
| `CustomInfoTuning.cpp` (new, 225 significant lines) | SSTRE loader for the tuning table | 3 lines match Serious-Engine-RT, all non-expressive (two `#include` lines, one `extern` declaration); 30 lines match common Classic-VK idioms; no upstream comments | **yes, candidate** (subject to GATE-06 and Q-L2) |
| `CustomInfo.cpp` hunks (96 significant added lines) | Sultim Tsyrendashiev's constructor and defaults, re-arranged around the new loader | 45 lines exist only in Serious-Engine-RT, including 7 of its comments (upstream prose) | **no**: retained upstream expression in a ported GPL-2.0-only file. Stays `GPL-2.0-only` |
| `CustomInfo.h` hunks (16 lines) | SSTRE declarations for the loader inside the ported header | no upstream match | no practical benefit: hunks inside a ported GPL-2.0-only file |
| `WorldTuning.txt` (0029: 239 key/value lines; 0028: 27) | per-world numeric values, world names, and 68 asset identifiers in 17 texture classes | no upstream code or comments; **all 68 identifiers occur verbatim in Serious-Engine-RT's tables**; the values were migrated mechanically from the same tables. The identifiers name third-party game files; the selection and classification were made by the upstream author | **no** (as SSTRE work). The values and identifiers are largely factual, but the selection is upstream's and the identifiers are third-party names. The file keeps `GPL-2.0-only` and its upstream credit. Relicensing it would need the upstream author's permission or a legal view that the selection is not protected |

**Result.** The working assumption holds only for `CustomInfoTuning.cpp`. The rest of 0029 (and of 0028) contains upstream expression or upstream-derived data and stays `GPL-2.0-only`. Escalated: (1) retained upstream code and comments in the `CustomInfo.cpp` hunks; (2) the upstream-curated identifier lists in the tuning tables, which also needed a GATE-05 decision (audit F11, decision matrix A7).

**Owner decisions (2026-11-30, issue #78).** DEC-20261130-02: the upstream-derived tuning tables and the upstream expression in 0028 and 0029 stay `GPL-2.0-only` with upstream attribution; only eligible original additions, including `CustomInfoTuning.cpp` subject to provenance verification, remain candidates for additional licence offers after GATE-06. DEC-20261130-03: functionally necessary identifiers copied verbatim from public upstream source are permitted under GATE-05, subject to the upstream licence and attribution; paths and hashes from local game installations stay forbidden. The escalation is closed. No licence changes as a result.
