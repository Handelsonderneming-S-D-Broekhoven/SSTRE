# Licensing audit: compatibility and provenance matrix

| Field | Value |
|---|---|
| Status | **Draft for owner and legal review.** Owner decisions of 2026-11-30 on the resulting questions are recorded in the [decision matrix](licensing-decision-matrix.md) §0. Evidence-based audit. It is **not legal advice and not a legal clearance**. Every conclusion is either an observed fact with its source or a labelled hypothesis. |
| Date | 2026-11-30 |
| Track | LIC, backlog POC-132 (owner directive, issue #78) |
| Related | [ADR-0006](../adr/0006-licensing-boundaries.md), [ADR-0008](../adr/0008-engine-patch-distribution.md), [notices policy](../policies/notices-policy.md), [RD-007](../research/RD-007-licensing.md), [EXP-003](../experiments/EXP-003-runtime-dependency-licensing.md), [EXP-004](../experiments/EXP-004-upstream-publication-audit.md), [upstream contribution policy](../policies/upstream-contributions.md), [patch provenance register](patch-provenance-register.md), [decision matrix](licensing-decision-matrix.md) |

## 1. Scope and method

Revisions audited (all `origin/main` as fetched locally on 2026-11-29/30):

| Repository | Commit |
|---|---|
| SSTRE | `7465e84` |
| SSTRE-Engine | `4279a0e5` (patch series: classic-vk 0001–0064, rtgl1 0001–0010, serious-engine-rt 0001–0007) |
| SSTRE-AssetCompiler | `3ddca5f` |
| SSTRE-Manifests | `90a60ce` |
| Remaster-Toolkit | `02bfe4b` |

Upstream pins (SSTRE-Engine `upstream.lock.json`): tx00100xt/SeriousSamClassic-VK `510d36f9…`, sultim-t/Serious-Engine-RT `0e7f223c…`, sultim-t/RayTracedGL1 `b1eb3d8c…` (tag `v1.1.0`). Local read-only clones of these repositories were used. No upstream code was built or executed.

Methods:

1. **REUSE.** `reuse lint` and `reuse spdx` (REUSE tool 5.0.2) on each repository.
2. **Header census.** `git grep` at the pinned upstream commits for the operative GPL grant strings (`terms of version 2 of the GNU General Public License`, `any later version`).
3. **Patch line-origin analysis.** For every patch, each added line with at least 12 significant characters was normalised (whitespace collapsed) and looked up in three line sets: the primary upstream tree at its pin (base), the secondary upstream that code was ported from (Serious-Engine-RT, or RTGL1 for the `rtgl1` series), and neither (unmatched). The method is a heuristic. A match shows identical text, not copying, and "unmatched" does not mean "original": generated output and reformatted upstream data are also unmatched. The results are in the [patch provenance register](patch-provenance-register.md).
4. **Notices.** Added copyright and SPDX lines per patch and per touched file.
5. **Dependencies.** Declared Python dependency licences from PyPI metadata (queried 2026-11-30). The packages were not installed or scanned.
6. **Release artefacts.** A top-level listing of the local preview build folder (licence and notice files only; no asset content was inspected or is listed here).

Not done: ScanCode on the upstream trees, inspection of RTGL1 test submodules, legal assessment of any question in §6.

## 2. Summary of findings

| # | Finding | Severity | Action |
|---|---|---|---|
| F1 | All five repositories pass `reuse lint` (REUSE 3.3). Each uses one blanket `REUSE.toml` annotation | info | none |
| F2 | The SSTRE-Engine REUSE metadata attributes every patch file only to the SSTRE copyright holder under `GPL-2.0-only`. The generated SBOM therefore omits third-party holders and licences that are present in the patch files: Sultim Tsyrendashiev (code ported from Serious-Engine-RT, 42 classic-vk patches carry it as content or context), Meta Platforms (zstd, `BSD-3-Clause OR GPL-2.0-only`), the Free Software Foundation (Bison 3.8.2 skeleton, `GPL-3.0-or-later WITH Bison-exception-2.2`) and RTGL1 (MIT) | medium (attribution accuracy) | compliance branch in SSTRE-Engine: per-patch annotations (§7) |
| F3 | SSTRE-Engine CI has no REUSE job. Its workflow comment says the repository holds a preserved upstream import that is not REUSE-compliant. Since ADR-0008 the repository holds only SSTRE patches and is compliant (98/98 files) | low | compliance branch: add the REUSE job, correct the comment |
| F4 | SSTRE-Engine `THIRD_PARTY_NOTICES.md` says new SSTRE files in the `rtgl1` series are `GPL-2.0-only`. As published, the new files of `rtgl1` 0002 and 0005 are `GPL-2.0-only`, but the new shader files of `rtgl1` 0008 and 0010 carry an **MIT** licence header. The licence of SSTRE hunks inside existing MIT RTGL1 files is not stated anywhere (Q-L3) | medium | compliance branch: describe the published state accurately; owner decision for the future rule (decision matrix §3.2) |
| F5 | `serious-engine-rt` 0004 adds Bison 3.8.2 output with the FSF header `GPL-3.0-or-later` plus the Bison 2.2 special exception. The notices file records it as "GPL-2.0-only (as part of the engine)". Under the exception the output may be distributed as part of the GPL-2.0-only engine, but the exact header licence should be recorded | low | compliance branch: notices row |
| F6 | 67 of 77 upstream code files modified by the `classic-vk` series and 22 of 22 modified RTGL1 code files carry no in-file modification notice. The patch headers record author, date and description of every change, which serves GPLv2 §2(a) for patch distribution. A distributed **source tree or binary** built from the series would need the notices inside the files or a shipped change log (hypothesis; Q-L7) | medium (only on tree or binary distribution) | backlog: generate a change notice at apply time (decision matrix §6) |
| F7 | New file `RenderingOptionsRT.cfg` (classic-vk 0015, 0024) carries only the SSTRE `SPDX-FileCopyrightText` although 63 % of its significant lines match Serious-Engine-RT. The comment credits Sultim Tsyrendashiev as the source but no copyright line names him. Upstream notices are otherwise preserved in all ported files | low | covered at repository level by F2 annotations; add the holder line when the patch is next re-exported |
| F8 | All 81 published patches and all commits on `main` in all five repositories are authored by the owner's account; 73 + 8 patch commits carry `Co-Authored-By` trailers for AI models. No commit carries `Signed-off-by` (agents are forbidden to add it). CONTRIBUTING states that every commit must carry a sign-off. No third-party contributions exist on `main` | high (governance) | owner decision: how DCO applies to owner and agent commits (decision matrix §4; Q-L1, Q-L2) |
| F9 | "Clean-room" claims (RTGL1 `Ktx2Reader`, AssetCompiler `classic_tex.py` and `texheader.py`) were produced with AI assistance. The written-specification inputs are documented, but an AI model's prior exposure to the reference implementations cannot be excluded, so a classic clean-room separation cannot be shown | medium | legal review (Q-L4) |
| F10 | `rtgl1` 0002 `Ktx2FormatTable.inl` is generated from the KTX specification's format data and Vulkan SDK headers but is labelled `GPL-2.0-only` with the SSTRE copyright. The notices policy §3.1 says generated files carry the licence of the generator's input. The table is largely factual; the input licences were not verified | low | Q-L5 |
| F11 | classic-vk 0029 `WorldTuning.txt` (TFE) is "generated by gen_tuning_tfe.py" from Serious-Engine-RT values; the generator is not published. The file is now maintained by hand, so it is probably its own preferred form for modification (hypothesis). The file also lists texture identifiers that were taken from upstream's public source code | low | record the generator or declare the file hand-maintained; lead to confirm the GATE-05 treatment of upstream-public identifiers |
| F12 | Local preview builds contain engine, RTGL1 and audio-library binaries and no `LICENSES/`, notices or corresponding-source information. They are owner-internal and not distributed, so no GPL obligation is triggered (hypothesis: delivery within the owner's own organisation is not distribution). They are not fit for any distribution as assembled | medium (latent) | backlog: release-bundle notices (decision matrix §6) |
| F13 | SSTRE-AssetCompiler and Remaster-Toolkit pin or declare third-party Python dependencies but have no `THIRD_PARTY_NOTICES.md`, which the notices policy §4 asks for. All declared dependency licences are GPLv3-compatible (§3.6). Nothing is vendored. The AssetCompiler README says notices are added with the first dependency | low | compliance branches: `THIRD_PARTY_NOTICES.md` in both repositories |
| F14 | SSTRE-Manifests `LICENSE.md` says a file may declare a different licence through an SPDX header or a `.license` sidecar. Its `REUSE.toml` uses `precedence = "aggregate"` (default) and `"override"` (CC0 paths), under which an in-file declaration is combined with or ignored in favour of the `REUSE.toml` value | low | compliance branch: `precedence = "closest"` (no change for any current file) |
| F15 | The umbrella `schemas/` are `GPL-3.0-only`. The GPL-2.0-only engine tooling reads data that conforms to `engine-upstream-lock.schema.json` but contains no schema text, so no licence conflict exists today. Copying a schema file into SSTRE-Engine would create one | info | keep; CC0 option in decision matrix §2 |

## 3. Compatibility and provenance matrix

Legend: **OK** = compatible with the combined work it is part of (FSF view, used as the conservative baseline); **sep** = separate program (aggregate); **✗** = incompatible; **?** = open question.

### 3.1 SSTRE repositories

| Component | Licence (observed) | Evidence | Provenance | Combined with | Compat. | Notes |
|---|---|---|---|---|---|---|
| SSTRE (umbrella): docs, schemas, scripts, CI | `GPL-3.0-only` | `REUSE.toml` (blanket), `LICENSE`, `reuse lint` 191/191 | owner account, AI-assisted | none (scripts run standalone) | OK | docs quote short excerpts of third-party texts (EULA clauses, FSF FAQ, licence texts) under quotation; these excerpts are not SSTRE's |
| SSTRE-Engine: patch files, tools, docs | `GPL-2.0-only` (blanket) | `REUSE.toml`, `reuse lint` 98/98 | patches: see [register](patch-provenance-register.md); `tools/sstre_patches.py`: owner account, AI-assisted | upstream engine (GPL-2.0-only) | OK | F2, F4–F7 |
| SSTRE-AssetCompiler | `GPL-3.0-only` | `REUSE.toml`, `pyproject.toml`, `reuse lint` 45/45 | owner account, AI-assisted; codec modules declare a clean-room procedure (`docs/classic-tex-codec.md`) | Python deps (§3.6); engine only through files | OK / sep | F9, F13 |
| SSTRE-Manifests | `CC-BY-SA-4.0` default; `CC0-1.0` for factual paths | `REUSE.toml`, `LICENSE.md`, `reuse lint` 5/5 | owner account | read by GPL-3.0 tools | OK (CC-BY-SA-4.0 → GPLv3 one-way) | F14. No data files yet; GATE-05 keeps asset identifiers local |
| Remaster-Toolkit | `GPL-3.0-only` | `REUSE.toml`, `pyproject.toml`, `reuse lint` 37/37 | owner account, AI-assisted | Python deps (§3.6); user-downloaded model weights | OK | F13; weights are never bundled (README) |

### 3.2 Engine upstreams (pinned)

| Component | Licence (observed) | Evidence | Compat. with GPL-2.0-only engine | Notes |
|---|---|---|---|---|
| Croteam engine code (in CVK and SE-RT) | `GPL-2.0-only` | per-file grant "terms of version 2 of the GNU General Public License", no "or later": 6,330 files at the CVK pin, 2,987 at the SE-RT pin (`git grep -l`); `LICENSE` = unmodified GPLv2 text | — | RD-007 §3.1. The "or later" wording in `LICENSE` is the How-to-Apply template, not a grant |
| Fork additions (tx00100xt, Sultim Tsyrendashiev, others) | `GPL-2.0-only` | Croteam header text reused verbatim (RD-007 §3.2) | OK | — |
| Bison skeletons and Bison 1.24 output | `GPL-2.0-or-later` with the Bison 1.24 output exception | `bison.simple`, `Parser.hpp`, `smcPars.hpp` (CVK pin: the only C/C++ files containing "any later version") | OK | SPDX identifier for the 1.24 exception to be verified (notices policy §3.2) |
| `MSLegacy.h` (SE-RT pin) | `GPL-2.0-or-later` | header (Luigi Auriemma) | OK | not present at the CVK pin |
| amp11lib | headers `GPL-2.0-only`; `COPYING` = LGPL-2.0 text | RD-007 §3.3 | OK either way | discrepancy recorded, not resolved |
| zlib 1.1.3, libogg, libvorbis, SDL2 headers, VMA | `Zlib`, `BSD-3-Clause`, `Zlib`, `MIT` | EXP-003 R6c | OK | attribution required in binary distributions |
| LightWave SDK headers, `DSOUND.H` | no licence (NewTek / Microsoft "All Rights Reserved") | RD-007 §3.3 | ? (Q9) | not touched by any SSTRE patch; exclude from builds and source releases |
| TFE `Entities` (headerless in SE-RT; Croteam header added downstream in CVK) | undetermined | RD-007 §3.4, EXP-004 H6 | ? (Q4) | classic-vk 0013 and 0043 touch flagged files (lead-reviewed per `REVIEWED-FLAGGED.json`; 0043 review recorded as pending in the series README) |
| Retail-identical scripts and controls in CVK history | no licence | EXP-004 G4 | ? (Q15) | classic-vk 0015, 0024, 0027 touch such files with 1 line of context |

### 3.3 RayTracedGL1 at the pin (`v1.1.0`) and the SSTRE `rtgl1` series

| Component | Licence (observed) | Evidence | Compat. | Notes |
|---|---|---|---|---|
| RTGL1 own code | `MIT` © 2020 Sultim Tsyrendashiev | `LICENSE`; per-file MIT headers (EXP-003 R6a) | OK | — |
| RTGL1 shaders (`Source/Shaders`, 64 GLSL files) | `MIT` | every file has a header: 60 "Copyright (c) 2021/2021-2022/2022 Sultim Tsyrendashiev", 4 AMD (FidelityFX CAS/LPM, © 2017-2019 and 2021 AMD) | OK | compiled to SPIR-V at build time; a binary release must ship or offer the GLSL sources |
| Generated shader-interface files (`Source/Generated`) | `MIT` | generated by the MIT generator `GenerateShaderCommon.py`; modified by `rtgl1` 0008 and 0010 | OK | SSTRE hunks: licence not stated (Q-L3) |
| KTX-Software subset (`Source/KTX`) | `Apache-2.0` | EXP-003 R6a | ✗ with GPLv2 | **removed** by `rtgl1` 0004 and 0006 (deletion exported without content); replaced by the SSTRE reader. Resolves RD-007 Q1 for builds from the series (engineering mitigation; legal confirmation still open) |
| SSTRE `Ktx2Reader` and tests (`rtgl1` 0002, 0005) | `GPL-2.0-only` (SPDX in file) | patch content | OK | written from the KTX 2.0 specification (commit `ac39917e`), AI-assisted (F9); the format table is generated (F10) |
| zstd 1.5.7 single-file decompressor (`rtgl1` 0003) | `BSD-3-Clause OR GPL-2.0-only` | upstream headers © Meta Platforms, Inc. and affiliates; `LICENSE` and `COPYING` vendored; source digest recorded | OK | ADR-0008 amendment A1 (b) |
| Backport of upstream `a2ad71e` (`rtgl1` 0001) | `MIT` | commit message credits the upstream commit and author | OK | ADR-0008 amendment A1 (a) |
| SSTRE shaders `CmRasterGamma.comp`, `Fog.h`, `RsRasterizerFog.frag` (`rtgl1` 0008, 0010) | **`MIT`** © 2026 Handelsonderneming S.D. Broekhoven, trading as ITEagle Europe | MIT header in file (0009 corrected the holder line from "SSTRE contributors") | OK | contradicts the notices file (F4); the MIT grant is published and cannot be withdrawn |
| VMA, robin_hood hash map, FidelityFX FSR1/CAS | `MIT` | EXP-003 R6a | OK | — |
| Blue-noise data file (`Tools/`) | covered by RTGL1 MIT; original source not credited | EXP-003 R6a, RD-007 Q21 | ? | data loaded at runtime |
| DLSS / NGX | NVIDIA RTX SDK licence | EXP-003 R5 | ✗ | `RG_WITH_NVIDIA_DLSS` default OFF; ADR-0006 rule 5 |
| FSR2 prebuilt libraries | `MIT`, no source in tree | EXP-003 R6b | OK by licence, corresponding-source issue | present only on the `hl1` branch, **not** at the `v1.1.0` pin |
| Test submodules (glfw, glm) | `Zlib`, `MIT` | `.gitmodules`, GitHub metadata | OK | only with `RG_WITH_EXAMPLES` (default OFF); trees not inspected |

When built from the series, the RTGL1 library contains `GPL-2.0-only` SSTRE files and is therefore distributable only under `GPL-2.0-only` as a whole. Its MIT parts keep their notices.

### 3.4 Generated code

| Item | Where | Licence of the output | Evidence | Notes |
|---|---|---|---|---|
| Bison 3.8.2 parsers | `serious-engine-rt` 0004 (`Parser.cpp`, `parser.h`, `smcpars.h`) | `GPL-3.0-or-later WITH Bison-exception-2.2` (skeleton), plus the grammar's licence (`GPL-2.0-only`) | FSF header and special exception in the patch | the exception allows distribution of the larger work under the engine's terms; F5. ADR-0008 A1 (c): make the build regenerate them so the patches can drop them |
| Flex 2.6.4 scanners | `serious-engine-rt` 0004 | flex skeleton licence (BSD-style, flex `COPYING`), plus the scanner grammar's licence | no licence header in the generated files | the flex licence terms for generated scanners were not re-read for this audit (Q-L6) |
| RTGL1 `Ktx2FormatTable.inl` | `rtgl1` 0002 | labelled `GPL-2.0-only` | file header | F10, Q-L5 |
| TFE world tuning data | classic-vk 0029 | labelled `GPL-2.0-only`, credits Serious-Engine-RT values | file header | F11 |
| SPIR-V (engine and RTGL1) | build output only | licence of the GLSL sources | — | not committed by SSTRE |

### 3.5 CI and tooling (used, not distributed)

| Component | Licence | Used by | Notes |
|---|---|---|---|
| `actions/checkout`, `actions/setup-python` (pinned by SHA) | `MIT` | all repositories | executed by GitHub; not vendored |
| REUSE tool 5.0.2 | `Apache-2.0 AND CC0-1.0 AND CC-BY-SA-4.0 AND GPL-3.0-or-later` (package metadata) | REUSE jobs | installed per run |
| jsonschema 4.26.0 | `MIT` | umbrella validator | installed per run |
| WinFlexBison, Vulkan SDK (glslc), Ninja, MSVC | various | local builds | build tools; not shipped |

### 3.6 Python dependencies (declared; PyPI metadata 2026-11-30)

| Package | Repo, extra | Declared licence | GPLv3 compat. |
|---|---|---|---|
| numpy 2.2.6 | AssetCompiler `image`, Toolkit core | BSD-3-Clause | OK |
| Pillow 12.3.0 | AssetCompiler `image`, Toolkit core | MIT-CMU (HPND) | OK |
| torch (latest 2.15.0) | Toolkit `sr` | `Apache-2.0 AND Apache-2.0 WITH LLVM-exception AND BSD-2-Clause AND BSD-3-Clause AND BSL-1.0 AND ISC AND MIT AND Zlib` | OK. CUDA runtime wheels pulled in by GPU builds are under NVIDIA terms: never bundle them into an SSTRE distribution |
| spandrel 0.4.2 | Toolkit `sr` | MIT | OK (the separate `spandrel_extra_arches` package is not used) |
| safetensors, diffusers, transformers, accelerate | Toolkit `sr`/`diffusion` | Apache-2.0 | OK with GPLv3 (✗ with GPLv2, irrelevant here) |
| lpips 0.1.4 | Toolkit `metrics` | BSD (classifier) | OK; downloads torchvision backbone weights at runtime (weight terms: RD-007 Q29 class) |
| DISTS_pytorch 0.1 | Toolkit `metrics` | MIT | OK |
| pytest, jsonschema | tests | MIT | OK |

### 3.7 Docs, data, branding and assets

| Item | Rule today | Notes |
|---|---|---|
| Original documentation | umbrella `GPL-3.0-only`; Manifests docs `CC-BY-SA-4.0`; engine docs `GPL-2.0-only` | alternative docs licence: decision matrix §3.5 |
| Game assets and derivatives | never committed or distributed (ADR-0002, ADR-0006 rule 4) | user-side processing is a project policy, not a clearance (RD-007 Q6) |
| Asset identifiers, paths, hashes | local only until reviewed (GATE-05) | identifiers copied verbatim from public upstream source are permitted when functionally necessary (owner decision DEC-20261130-03); F11 |
| Project name and marks | "SSTRE"; disclaimer required; no Croteam/Devolver logos | trademark review pending (RD-007 Q12). Project branding (own logo, name) is owned by the owner and is **not** licensed by the code licences; decision matrix §5 |
| AI model weights | user-downloaded, pinned by hash, never redistributed | RD-007 §8, Q29 |

### 3.8 Release artefacts

| Artefact | State | Obligations if distributed |
|---|---|---|
| Local preview builds (`0.1.0-preview` … `preview4`) | owner-internal; contain game data from the owner's own install, engine and RTGL1 binaries, Ogg/Vorbis and amp11lib DLLs; no licence texts, notices, source offer or SBOM | not distributable as assembled. A distributable bundle would need: GPLv2 §3 complete corresponding source (upstream pins plus the series, build scripts, shader sources), all licence texts (GPL-2.0, MIT, BSD-3-Clause, Zlib, Bison exception), attribution notices, the disclaimer, no game data, and resolution of the blockers in ADR-0006 rule 6 |
| Engine binaries | not distributed (ADR-0006 rule 6) | unchanged |
| Tool packages (AssetCompiler, Toolkit) | not published | GPLv3 §6 source availability; dependency notices |

## 4. GPL-2.0-only versus GPL-2.0-or-later, per file class

| File class | Version terms | Basis |
|---|---|---|
| Croteam and fork code at both pins | GPL-2.0-only | header grant names version 2 without "or later" |
| Bison 1.24 skeletons and outputs, `MSLegacy.h` | GPL-2.0-or-later | header text |
| SSTRE hunks in upstream engine files | GPL-2.0-only | ADR-0008 item 4; part of a GPL-2.0-only file |
| Code ported from Serious-Engine-RT | GPL-2.0-only | upstream notices kept |
| New SSTRE engine files (e.g. `RTGL1Loader`, `CustomInfoTuning`, world tuning data) | GPL-2.0-only (SPDX in file) | could additionally be offered as GPL-2.0-or-later (decision matrix §3.1) |
| New SSTRE RTGL1 files | `GPL-2.0-only` (0002, 0005) or `MIT` (0008, 0010) | F4 |
| SSTRE-Engine `tools/` and docs | GPL-2.0-only (blanket) | standalone Python and prose; no engine code (decision matrix §3.1) |

GPL-2.0-or-later material combines with the GPL-2.0-only engine under version 2. Nothing in the engine can be combined with GPLv3-only or AGPLv3 code.

## 5. Evidence notes

- **REUSE SBOM (F2).** `reuse spdx` on SSTRE-Engine lists, for example, the zstd vendoring patch with `LicenseInfoInFile: GPL-2.0-only` and the copyright texts "Handelsonderneming S.D. Broekhoven, trading as ITEagle Europe" and "Free Software Foundation" (the latter from the vendored GPL text), but not the zstd holder. The 0010 import patch lists only one Sultim line out of several.
- **Line origin (register).** In the two RT-layer import patches (classic-vk 0010, 0020) 81 % of significant added lines match Serious-Engine-RT and 17 % the Classic-VK base; 0 % are unmatched. In the hook patches (0011, 0021) 87 % match Serious-Engine-RT. From 0031 onward, patches are 77–100 % unmatched, i.e. new text, but most of them change files that were ported from Serious-Engine-RT.
- **Notices (F6).** Files with an in-file SSTRE notice: those changed by classic-vk 0007, 0008, 0009 and those created by SSTRE. Later patches add no modification notice to existing files.
- **Authorship (F8).** `git log` on each `origin/main`: every commit author is the owner's account (two display names, one e-mail). AI co-author trailers: 100 Opus, 9 Sonnet and 1 Haiku in SSTRE; 22, 11, 6 and 12 Opus in Engine, AssetCompiler, Manifests and Toolkit. `Signed-off-by`: none.

## 6. Unresolved questions

Questions needing a legal judgment are also entered in the RD-007 §16 register (Q30–Q37), as the notices policy requires.

| # | Question | Needs | RD-007 |
|---|---|---|---|
| Q-L1 | Can the owner rely on the DCO for commits that an AI agent prepared and the owner did not personally sign off? Should the owner sign off agent commits himself (a human act), or should the CONTRIBUTING rule be scoped to third-party contributors? | owner decision, legal review | Q30 |
| Q-L2 | To what extent are AI-assisted contributions protected by copyright (EU "author's own intellectual creation"; US human-authorship requirement), and what follows for copyright notices, enforcement of copyleft, and any relicensing grant over such material? What do the AI providers' terms say about output ownership? | legal review | Q31 |
| Q-L3 | Under which licence are SSTRE's changes to existing MIT files of RTGL1 (`rtgl1` 0004, 0008, 0010) published? Should future new SSTRE RTGL1 files be MIT (upstream-compatible) or GPL? | owner decision | Q32 |
| Q-L4 | Is the documented specification-only procedure, carried out with AI assistance, sufficient to treat `Ktx2Reader` and the AssetCompiler codec modules as independent of the reference implementations (libktx, Apache-2.0; engine code, GPL-2.0-only)? | legal review | Q33 |
| Q-L5 | Licence of the generator inputs for `Ktx2FormatTable.inl` (KTX specification format data; Vulkan headers `Apache-2.0 OR MIT`) and whether the factual table needs any notice beyond the current header | research, then owner | Q34 |
| Q-L6 | Terms for distributing flex-generated scanners (flex skeleton licence) inside the GPL-2.0-only engine | research | Q34 |
| Q-L7 | Is a patch header (author, date, description) a sufficient "prominent notice" under GPLv2 §2(a) for SSTRE's distribution of patches, and what form is needed for a distributed tree or binary? | legal review (low) | Q35 |
| Q-L8 | Can SSTRE offer its original engine-side additions under GPL-2.0-or-later, or its RTGL1 additions additionally under MIT, while they are developed inside GPL-2.0-only derivative files? Where is the line between a separable original addition and a modification of the upstream work? | legal review | Q36 |
| Q-L9 | CLA: enforceability and form under Dutch law of a non-exclusive licence with a relicensing right (no assignment); interplay with the DCO; handling of contributions made before adoption | legal review | Q37 |
| Q-L10 | Does delivering local preview builds to the owner, or to testers outside the owner's organisation, count as distribution (GPLv2 §1–3, GPLv3 "convey")? | legal review (before any tester outside the owner's organisation receives a build) | Q35 |

Earlier open questions that remain relevant: RD-007 Q1 (now mitigated by the KTX removal), Q3, Q4, Q5, Q9, Q12, Q15, Q21, Q22, Q29.

## 7. Compliance branches prepared with this audit

Only changes that make published information accurate, without changing any licence decision:

| Repository | Branch | Change |
|---|---|---|
| SSTRE-Engine | `lic/reuse-attribution` | REUSE annotations for third-party holders and licences in patch files (F2); `LICENSES/` texts for the identifiers used; REUSE CI job and corrected comment (F3); notices rows for the Bison output and the published licences of the `rtgl1` files (F4, F5) |
| SSTRE-Manifests | `lic/reuse-precedence` | `precedence = "closest"` so that `REUSE.toml` matches `LICENSE.md` (F14) |
| SSTRE-AssetCompiler, Remaster-Toolkit | `lic/third-party-notices` | `THIRD_PARTY_NOTICES.md` listing the declared dependencies, CI tools and their licences (F13) |
| SSTRE (this branch) | `lic/governance` | this audit, the provenance register, the decision matrix, backlog POC-132 and GATE-06, RD-007 Q30–Q37 |
